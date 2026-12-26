from io import BytesIO
import json
import re
import uuid

from flask import Blueprint, jsonify, make_response, request, send_from_directory
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.utils import secure_filename

from auth import (
    attach_auth_cookie,
    check_rate_limit,
    clear_auth_cookie,
    create_auth_token,
    extract_token_from_request,
    get_current_user,
    hash_password,
    login_required,
    reset_rate_limit,
    revoke_auth_token,
    verify_password,
)
from config import Config, UPLOADS_DIR
from db import execute, query_one, serialize_user

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

SAFE_IMAGE_FORMATS = {
    "PNG": ("png", "PNG"),
    "JPEG": ("jpg", "JPEG"),
    "WEBP": ("webp", "WEBP"),
    "GIF": ("gif", "GIF"),
}


def _client_ip() -> str:
    return (request.remote_addr or "unknown").strip()


def _build_user_stats(user_id: int) -> dict:
    wl = query_one("SELECT COUNT(*) AS c FROM watchlists WHERE user_id = ?", (user_id,)) or {"c": 0}
    wh = query_one("SELECT COUNT(*) AS c FROM watch_history WHERE user_id = ?", (user_id,)) or {"c": 0}
    fr = query_one("SELECT COUNT(*) AS c FROM friends WHERE user_id = ?", (user_id,)) or {"c": 0}
    pl = query_one(
        "SELECT COUNT(*) AS c FROM playlist_members WHERE user_id = ? AND status = 'accepted'",
        (user_id,),
    ) or {"c": 0}
    rs = query_one("SELECT COUNT(*) AS c FROM recommendations WHERE sender_id = ?", (user_id,)) or {"c": 0}
    rr = query_one("SELECT COUNT(*) AS c FROM recommendations WHERE receiver_id = ?", (user_id,)) or {"c": 0}
    return {
        "watchlist_count": int(wl["c"]),
        "watched_count": int(wh["c"]),
        "friends_count": int(fr["c"]),
        "playlists_count": int(pl["c"]),
        "recommendations_sent": int(rs["c"]),
        "recommendations_received": int(rr["c"]),
    }


@auth_bp.post("/register")
def register():
    allowed, retry_after = check_rate_limit(f"register:{_client_ip()}", max_calls=10, window_seconds=600)
    if not allowed:
        resp = make_response(jsonify({"error": "Too many registration attempts. Please try again later."}), 429)
        resp.headers["Retry-After"] = str(retry_after)
        return resp

    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip().lower()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    display_name = (data.get("display_name") or "").strip() or username
    bio = (data.get("bio") or "").strip()[:300]
    favorite_genres = data.get("favorite_genres") or []
    preferred_languages = data.get("preferred_languages") or ["English"]

    if not USERNAME_RE.match(username):
        return jsonify({"error": "Username must be 3–30 characters (letters, numbers, _, ., -)."}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400

    if query_one("SELECT id FROM users WHERE username = ?", (username,)):
        return jsonify({"error": "That username is already taken."}), 409
    if query_one("SELECT id FROM users WHERE email = ?", (email,)):
        return jsonify({"error": "An account with that email already exists."}), 409

    pw_hash = hash_password(password)
    user_id = execute(
        """
        INSERT INTO users (username, email, password_hash, display_name, bio, avatar_url, favorite_genres, preferred_languages)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            username,
            email,
            pw_hash,
            display_name[:80],
            bio,
            "",
            json.dumps(favorite_genres if isinstance(favorite_genres, list) else []),
            json.dumps(preferred_languages if isinstance(preferred_languages, list) else ["English"]),
        ),
        return_id=True,
    )

    user_row = query_one("SELECT * FROM users WHERE id = ?", (user_id,))
    token = create_auth_token(user_id)
    payload = {
        "user": serialize_user(user_row, include_email=True),
        "stats": _build_user_stats(user_id),
    }
    resp = make_response(jsonify(payload), 201)
    return attach_auth_cookie(resp, token)


@auth_bp.post("/login")
def login():
    ip_key = f"login:{_client_ip()}"
    allowed, retry_after = check_rate_limit(ip_key, max_calls=12, window_seconds=300)
    if not allowed:
        resp = make_response(jsonify({"error": "Too many sign-in attempts. Please wait and try again."}), 429)
        resp.headers["Retry-After"] = str(retry_after)
        return resp

    data = request.get_json(silent=True) or {}
    identifier = (data.get("identifier") or data.get("email") or data.get("username") or "").strip().lower()
    password = data.get("password") or ""

    if not identifier or not password:
        return jsonify({"error": "Please enter your email/username and password."}), 400

    user_row = query_one(
        "SELECT * FROM users WHERE LOWER(email) = ? OR LOWER(username) = ?",
        (identifier, identifier),
    )
    if not user_row or not verify_password(password, user_row["password_hash"]):
        return jsonify({"error": "Invalid credentials. Please check and try again."}), 401

    reset_rate_limit(ip_key)
    token = create_auth_token(user_row["id"])
    payload = {
        "user": serialize_user(user_row, include_email=True),
        "stats": _build_user_stats(user_row["id"]),
    }
    resp = make_response(jsonify(payload), 200)
    return attach_auth_cookie(resp, token)


@auth_bp.post("/logout")
def logout():
    token = extract_token_from_request()
    if token:
        revoke_auth_token(token)
    resp = make_response(jsonify({"message": "Logged out successfully."}), 200)
    return clear_auth_cookie(resp)


@auth_bp.get("/me")
@login_required
def me():
    user = get_current_user()
    return jsonify({
        "user": serialize_user(user, include_email=True),
        "stats": _build_user_stats(user["id"]),
    })


@auth_bp.put("/profile")
@login_required
def update_profile():
    user = get_current_user()
    data = request.get_json(silent=True) or {}

    new_username = (data.get("username") if "username" in data else user["username"]).strip().lower()
    new_display = (data.get("display_name") if "display_name" in data else user["display_name"]).strip()[:80]
    new_bio = (data.get("bio") if "bio" in data else user.get("bio", "")).strip()[:300]
    new_avatar = (data.get("avatar_url") if "avatar_url" in data else user.get("avatar_url", "")).strip()

    if not USERNAME_RE.match(new_username):
        return jsonify({"error": "Username must be 3–30 characters (letters, numbers, _, ., -)."}), 400
    if not new_display:
        return jsonify({"error": "Display name cannot be empty."}), 400

    # Only allow relative upload URLs, preset tokens, or http(s) URLs.
    if new_avatar and not (
        new_avatar.startswith("/api/auth/avatars/")
        or new_avatar.startswith("preset:")
        or new_avatar.startswith(("http://", "https://"))
    ):
        return jsonify({"error": "Invalid avatar URL."}), 400

    if new_username != user["username"].lower():
        if query_one("SELECT id FROM users WHERE LOWER(username) = ? AND id <> ?", (new_username, user["id"])):
            return jsonify({"error": "That username is already taken."}), 409

    fav_genres = data.get("favorite_genres")
    if isinstance(fav_genres, list):
        fav_genres_json = json.dumps([str(g).strip() for g in fav_genres if str(g).strip()][:12])
    else:
        fav_genres_json = user.get("favorite_genres", "[]")

    pref_langs = data.get("preferred_languages")
    if isinstance(pref_langs, list):
        pref_langs_json = json.dumps([str(l).strip() for l in pref_langs if str(l).strip()][:8])
    else:
        pref_langs_json = user.get("preferred_languages", "[]")

    execute(
        """
        UPDATE users
        SET username = ?, display_name = ?, bio = ?, avatar_url = ?,
            favorite_genres = ?, preferred_languages = ?
        WHERE id = ?
        """,
        (new_username, new_display, new_bio, new_avatar, fav_genres_json, pref_langs_json, user["id"]),
    )

    updated = query_one("SELECT * FROM users WHERE id = ?", (user["id"],))
    return jsonify({
        "user": serialize_user(updated, include_email=True),
        "stats": _build_user_stats(user["id"]),
        "message": "Profile updated successfully.",
    })


@auth_bp.post("/avatar")
@login_required
def upload_avatar():
    user = get_current_user()
    if "file" not in request.files:
        return jsonify({"error": "No image file provided."}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Please select an image file."}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in Config.ALLOWED_AVATAR_EXTENSIONS:
        return jsonify({"error": "Allowed formats: PNG, JPG, JPEG, WEBP, GIF."}), 400

    raw_bytes = file.read(Config.MAX_CONTENT_LENGTH + 1)
    if len(raw_bytes) > Config.MAX_CONTENT_LENGTH:
        return jsonify({"error": "Image must be 5 MB or smaller."}), 413

    # Verify image integrity & real format with Pillow, then re-save to strip metadata/EXIF.
    try:
        with Image.open(BytesIO(raw_bytes)) as probe:
            img_format = (probe.format or "").upper()
            if img_format not in SAFE_IMAGE_FORMATS:
                return jsonify({"error": "Unsupported or invalid image content."}), 400
            probe.verify()

        with Image.open(BytesIO(raw_bytes)) as img:
            out_ext, save_fmt = SAFE_IMAGE_FORMATS[img_format]
            img = ImageOps.exif_transpose(img)
            img.thumbnail((1024, 1024))
            if save_fmt == "JPEG" and img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = secure_filename(f"user_{user['id']}_{uuid.uuid4().hex[:10]}.{out_ext}")
            save_kwargs = {"optimize": True}
            if save_fmt == "JPEG":
                save_kwargs["quality"] = 88
            img.save(str(UPLOADS_DIR / safe_name), format=save_fmt, **save_kwargs)
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        return jsonify({"error": "The uploaded file is not a valid image."}), 400

    avatar_url = f"/api/auth/avatars/{safe_name}"
    execute("UPDATE users SET avatar_url = ? WHERE id = ?", (avatar_url, user["id"]))
    updated = query_one("SELECT * FROM users WHERE id = ?", (user["id"],))
    return jsonify({
        "avatar_url": avatar_url,
        "user": serialize_user(updated, include_email=True),
    })


@auth_bp.get("/avatars/<path:filename>")
def serve_avatar(filename: str):
    return send_from_directory(str(UPLOADS_DIR), filename)
