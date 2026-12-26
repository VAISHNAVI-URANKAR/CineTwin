from flask import Blueprint, jsonify, request

from auth import get_current_user, login_required
from db import create_notification, execute, query_all, query_one, serialize_movie, serialize_user
from recommender import compute_recommendations

rec_bp = Blueprint("recommendations", __name__, url_prefix="/api/recommendations")


def _are_friends(user_a_id: int, user_b_id: int) -> bool:
    return query_one(
        "SELECT id FROM friends WHERE user_id = ? AND friend_id = ?",
        (user_a_id, user_b_id),
    ) is not None


def _serialize_recs_batch(rows: list[dict]) -> list[dict]:
    """Batch-load movies & users to avoid N+1 queries."""
    if not rows:
        return []
    movie_ids = sorted({int(r["movie_id"]) for r in rows})
    user_ids = sorted({int(r["sender_id"]) for r in rows} | {int(r["receiver_id"]) for r in rows})

    m_ph = ",".join("?" for _ in movie_ids)
    u_ph = ",".join("?" for _ in user_ids)

    movies_by_id = {
        int(m["id"]): serialize_movie(m)
        for m in query_all(f"SELECT * FROM movies WHERE id IN ({m_ph})", tuple(movie_ids))
    }
    users_by_id = {
        int(u["id"]): serialize_user(u)
        for u in query_all(f"SELECT * FROM users WHERE id IN ({u_ph})", tuple(user_ids))
    }

    return [
        {
            "id": row["id"],
            "message": row.get("message", ""),
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "movie": movies_by_id.get(int(row["movie_id"])),
            "sender": users_by_id.get(int(row["sender_id"])),
            "receiver": users_by_id.get(int(row["receiver_id"])),
        }
        for row in rows
    ]


def _serialize_rec(row: dict) -> dict:
    return _serialize_recs_batch([row])[0] if row else {}


@rec_bp.get("/ai")
@login_required
def ai_recommendations():
    """Content-based recommendation feed with transparent score breakdown."""
    user = get_current_user()
    limit = min(24, max(4, int(request.args.get("limit", 12))))
    all_movies = query_all("SELECT * FROM movies ORDER BY rating DESC, id DESC")
    watchlist_ids = {int(r["movie_id"]) for r in query_all("SELECT movie_id FROM watchlists WHERE user_id = ?", (user["id"],))}
    wh_rows = query_all("SELECT movie_id, user_rating, review_note FROM watch_history WHERE user_id = ?", (user["id"],))
    watched_map = {int(r["movie_id"]): r for r in wh_rows}

    recs = compute_recommendations(
        user,
        all_movies,
        watchlist_ids=watchlist_ids,
        watched_map=watched_map,
        limit=limit,
        exclude_watched=True,
    )
    return jsonify({
        "algorithm": "content_based_weighted_scoring",
        "description": (
            "Transparent content-based scoring (not machine learning): combines your favorite "
            "genres (40%), similarity to watched & rated movies (30%), watchlist similarity (15%), "
            "preferred languages (10%), and community rating (5%)."
        ),
        "movies": recs,
    })


@rec_bp.get("")
@login_required
def list_recommendations():
    user = get_current_user()
    uid = user["id"]

    received_rows = query_all(
        "SELECT * FROM recommendations WHERE receiver_id = ? AND status = 'pending' ORDER BY created_at DESC",
        (uid,),
    )
    sent_rows = query_all(
        "SELECT * FROM recommendations WHERE sender_id = ? ORDER BY created_at DESC",
        (uid,),
    )
    accepted_rows = query_all(
        "SELECT * FROM recommendations WHERE receiver_id = ? AND status = 'accepted' ORDER BY updated_at DESC",
        (uid,),
    )
    watched_rows = query_all(
        "SELECT * FROM recommendations WHERE (receiver_id = ? OR sender_id = ?) AND status = 'watched' ORDER BY updated_at DESC",
        (uid, uid),
    )

    return jsonify({
        "received": _serialize_recs_batch(received_rows),
        "sent": _serialize_recs_batch(sent_rows),
        "accepted": _serialize_recs_batch(accepted_rows),
        "watched": _serialize_recs_batch(watched_rows),
    })


@rec_bp.post("")
@login_required
def send_recommendation():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    receiver_id = data.get("receiver_id")
    movie_id = data.get("movie_id")
    message = (data.get("message") or "").strip()[:500]

    try:
        receiver_id = int(receiver_id)
        movie_id = int(movie_id)
    except (ValueError, TypeError):
        return jsonify({"error": "Please select both a friend and a movie."}), 400

    if receiver_id == user["id"]:
        return jsonify({"error": "You cannot recommend a movie to yourself."}), 400

    if not _are_friends(user["id"], receiver_id):
        return jsonify({"error": "You can only recommend movies to accepted friends."}), 403

    movie = query_one("SELECT id, title FROM movies WHERE id = ?", (movie_id,))
    if not movie:
        return jsonify({"error": "Movie not found."}), 404

    receiver = query_one("SELECT id, display_name FROM users WHERE id = ?", (receiver_id,))
    if not receiver:
        return jsonify({"error": "Friend not found."}), 404

    duplicate = query_one(
        "SELECT id FROM recommendations WHERE sender_id = ? AND receiver_id = ? AND movie_id = ?",
        (user["id"], receiver_id, movie_id),
    )
    if duplicate:
        return jsonify({"error": f"You already recommended {movie['title']} to {receiver['display_name']}."}), 409

    rec_id = execute(
        """
        INSERT INTO recommendations (sender_id, receiver_id, movie_id, message, status)
        VALUES (?, ?, ?, ?, 'pending')
        """,
        (user["id"], receiver_id, movie_id, message),
        return_id=True,
    )

    preview = f' "{message[:80]}"' if message else ""
    create_notification(
        receiver_id,
        "recommendation",
        f"{user['display_name']} recommended {movie['title']}",
        f"Watch {movie['title']}!{preview}",
        actor_id=user["id"],
        link_path="/recommendations",
    )

    row = query_one("SELECT * FROM recommendations WHERE id = ?", (rec_id,))
    return jsonify({"message": f"Recommended {movie['title']} to {receiver['display_name']}!", "recommendation": _serialize_rec(row)}), 201


@rec_bp.patch("/<int:rec_id>")
@login_required
def update_recommendation_status(rec_id: int):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    action = (data.get("action") or "").strip().lower()
    if action not in ("accept", "dismiss", "save", "watched"):
        return jsonify({"error": "Action must be 'accept', 'dismiss', 'save', or 'watched'."}), 400

    rec = query_one("SELECT * FROM recommendations WHERE id = ?", (rec_id,))
    if not rec or rec["receiver_id"] != user["id"]:
        return jsonify({"error": "Recommendation not found."}), 404

    movie_id = int(rec["movie_id"])
    movie = query_one("SELECT id, title FROM movies WHERE id = ?", (movie_id,))

    if action == "save":
        if not query_one("SELECT id FROM watchlists WHERE user_id = ? AND movie_id = ?", (user["id"], movie_id)):
            execute("INSERT INTO watchlists (user_id, movie_id) VALUES (?, ?)", (user["id"], movie_id))
        execute(
            "UPDATE recommendations SET status = 'accepted', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (rec_id,),
        )
        msg = "Saved to your watchlist and accepted!"
    elif action == "accept":
        execute(
            "UPDATE recommendations SET status = 'accepted', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (rec_id,),
        )
        msg = "Recommendation accepted!"
    elif action == "dismiss":
        execute(
            "UPDATE recommendations SET status = 'dismissed', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (rec_id,),
        )
        msg = "Recommendation dismissed."
    else:  # watched
        execute(
            "UPDATE recommendations SET status = 'watched', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (rec_id,),
        )
        if not query_one("SELECT id FROM watch_history WHERE user_id = ? AND movie_id = ?", (user["id"], movie_id)):
            execute("INSERT INTO watch_history (user_id, movie_id) VALUES (?, ?)", (user["id"], movie_id))
        create_notification(
            rec["sender_id"],
            "recommendation_watched",
            f"{user['display_name']} watched your pick!",
            f"{user['display_name']} finished watching {movie['title'] if movie else 'your recommendation'}.",
            actor_id=user["id"],
            link_path="/recommendations",
        )
        msg = "Marked recommendation as watched!"

    updated = query_one("SELECT * FROM recommendations WHERE id = ?", (rec_id,))
    return jsonify({"message": msg, "recommendation": _serialize_rec(updated)})
