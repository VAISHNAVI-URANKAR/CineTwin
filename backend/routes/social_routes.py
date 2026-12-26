from flask import Blueprint, jsonify, request

from auth import get_current_user, login_required
from db import create_notification, execute, query_all, query_one, serialize_movie, serialize_user
from recommender import compute_shared_taste_compatibility

social_bp = Blueprint("social", __name__, url_prefix="/api/social")


def _are_friends(user_a_id: int, user_b_id: int) -> bool:
    row = query_one(
        "SELECT id FROM friends WHERE user_id = ? AND friend_id = ?",
        (user_a_id, user_b_id),
    )
    return row is not None


@social_bp.get("/users")
@login_required
def search_users():
    user = get_current_user()
    q = (request.args.get("q") or "").strip().lower()

    if q:
        rows = query_all(
            """
            SELECT * FROM users
            WHERE id <> ? AND (LOWER(username) LIKE ? OR LOWER(display_name) LIKE ?)
            ORDER BY display_name ASC
            LIMIT 30
            """,
            (user["id"], f"%{q}%", f"%{q}%"),
        )
    else:
        rows = query_all(
            "SELECT * FROM users WHERE id <> ? ORDER BY display_name ASC LIMIT 30",
            (user["id"],),
        )

    friend_ids = {int(r["friend_id"]) for r in query_all("SELECT friend_id FROM friends WHERE user_id = ?", (user["id"],))}
    outgoing = {
        int(r["receiver_id"]): r
        for r in query_all(
            "SELECT id, receiver_id, status FROM friend_requests WHERE sender_id = ? AND status = 'pending'",
            (user["id"],),
        )
    }
    incoming = {
        int(r["sender_id"]): r
        for r in query_all(
            "SELECT id, sender_id, status FROM friend_requests WHERE receiver_id = ? AND status = 'pending'",
            (user["id"],),
        )
    }

    users = []
    for r in rows:
        uid = int(r["id"])
        data = serialize_user(r)
        if uid in friend_ids:
            data["relationship"] = "friend"
        elif uid in outgoing:
            data["relationship"] = "request_sent"
            data["request_id"] = outgoing[uid]["id"]
        elif uid in incoming:
            data["relationship"] = "request_received"
            data["request_id"] = incoming[uid]["id"]
        else:
            data["relationship"] = "none"
        data["taste"] = compute_shared_taste_compatibility(user, r)
        users.append(data)

    return jsonify({"users": users})


@social_bp.get("/friends")
@login_required
def list_friends():
    user = get_current_user()
    rows = query_all(
        """
        SELECT u.*, f.created_at AS friends_since
        FROM friends f
        JOIN users u ON u.id = f.friend_id
        WHERE f.user_id = ?
        ORDER BY u.display_name ASC
        """,
        (user["id"],),
    )
    friends = []
    for r in rows:
        item = serialize_user(r)
        item["friends_since"] = r.get("friends_since")
        item["taste"] = compute_shared_taste_compatibility(user, r)
        friends.append(item)
    return jsonify({"friends": friends})


@social_bp.get("/requests")
@login_required
def list_requests():
    user = get_current_user()
    incoming_rows = query_all(
        """
        SELECT fr.id, fr.status, fr.created_at, u.id AS user_id, u.username, u.display_name, u.bio, u.avatar_url, u.favorite_genres, u.preferred_languages
        FROM friend_requests fr
        JOIN users u ON u.id = fr.sender_id
        WHERE fr.receiver_id = ? AND fr.status = 'pending'
        ORDER BY fr.created_at DESC
        """,
        (user["id"],),
    )
    outgoing_rows = query_all(
        """
        SELECT fr.id, fr.status, fr.created_at, u.id AS user_id, u.username, u.display_name, u.bio, u.avatar_url, u.favorite_genres, u.preferred_languages
        FROM friend_requests fr
        JOIN users u ON u.id = fr.receiver_id
        WHERE fr.sender_id = ? AND fr.status = 'pending'
        ORDER BY fr.created_at DESC
        """,
        (user["id"],),
    )

    def fmt(r):
        u_obj = {
            "id": r["user_id"],
            "username": r["username"],
            "display_name": r["display_name"],
            "bio": r["bio"],
            "avatar_url": r["avatar_url"],
            "favorite_genres": r["favorite_genres"],
            "preferred_languages": r["preferred_languages"],
        }
        return {
            "id": r["id"],
            "status": r["status"],
            "created_at": r["created_at"],
            "user": serialize_user(u_obj),
            "taste": compute_shared_taste_compatibility(user, u_obj),
        }

    return jsonify({
        "incoming": [fmt(r) for r in incoming_rows],
        "outgoing": [fmt(r) for r in outgoing_rows],
    })


@social_bp.post("/requests")
@login_required
def send_friend_request():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    receiver_id = data.get("receiver_id")
    if not receiver_id:
        return jsonify({"error": "Please specify a user to add."}), 400
    try:
        receiver_id = int(receiver_id)
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid user ID."}), 400

    if receiver_id == user["id"]:
        return jsonify({"error": "You cannot send a friend request to yourself."}), 400

    receiver = query_one("SELECT * FROM users WHERE id = ?", (receiver_id,))
    if not receiver:
        return jsonify({"error": "User not found."}), 404

    if _are_friends(user["id"], receiver_id):
        return jsonify({"error": "You are already friends with this user."}), 409

    # If the other person already sent a pending request, accept it cleanly.
    reverse_req = query_one(
        "SELECT * FROM friend_requests WHERE sender_id = ? AND receiver_id = ? AND status = 'pending'",
        (receiver_id, user["id"]),
    )
    if reverse_req:
        execute(
            "UPDATE friend_requests SET status = 'accepted', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (reverse_req["id"],),
        )
        execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", (user["id"], receiver_id))
        execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", (receiver_id, user["id"]))
        create_notification(
            receiver_id,
            "friend_accepted",
            "Friend request accepted",
            f"{user['display_name']} accepted your friend request.",
            actor_id=user["id"],
            link_path=f"/friends/{user['id']}",
        )
        return jsonify({"message": f"You and {receiver['display_name']} are now friends!", "relationship": "friend"}), 200

    existing = query_one(
        "SELECT * FROM friend_requests WHERE sender_id = ? AND receiver_id = ?",
        (user["id"], receiver_id),
    )
    if existing:
        if existing["status"] == "pending":
            return jsonify({"error": "Friend request already sent."}), 409
        # Allow re-sending if previously rejected
        execute(
            "UPDATE friend_requests SET status = 'pending', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (existing["id"],),
        )
        req_id = existing["id"]
    else:
        req_id = execute(
            "INSERT INTO friend_requests (sender_id, receiver_id, status) VALUES (?, ?, 'pending')",
            (user["id"], receiver_id),
            return_id=True,
        )

    create_notification(
        receiver_id,
        "friend_request",
        "New friend request",
        f"{user['display_name']} (@{user['username']}) sent you a friend request.",
        actor_id=user["id"],
        link_path="/friends",
    )
    return jsonify({"message": "Friend request sent!", "request_id": req_id, "relationship": "request_sent"}), 201


@social_bp.post("/requests/<int:req_id>/respond")
@login_required
def respond_friend_request(req_id: int):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    action = (data.get("action") or "").strip().lower()
    if action not in ("accept", "reject"):
        return jsonify({"error": "Action must be 'accept' or 'reject'."}), 400

    fr = query_one("SELECT * FROM friend_requests WHERE id = ?", (req_id,))
    if not fr or fr["receiver_id"] != user["id"]:
        return jsonify({"error": "Friend request not found."}), 404
    if fr["status"] != "pending":
        return jsonify({"error": "This friend request has already been handled."}), 400

    sender_id = int(fr["sender_id"])
    new_status = "accepted" if action == "accept" else "rejected"
    execute(
        "UPDATE friend_requests SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (new_status, req_id),
    )

    if action == "accept":
        if not _are_friends(user["id"], sender_id):
            execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", (user["id"], sender_id))
        if not _are_friends(sender_id, user["id"]):
            execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", (sender_id, user["id"]))
        create_notification(
            sender_id,
            "friend_accepted",
            "Friend request accepted",
            f"{user['display_name']} accepted your friend request! You can now share recommendations and Twin Playlists.",
            actor_id=user["id"],
            link_path=f"/friends/{user['id']}",
        )
        return jsonify({"message": "Friend request accepted!", "status": "accepted"})
    else:
        return jsonify({"message": "Friend request declined.", "status": "rejected"})


@social_bp.delete("/requests/<int:req_id>")
@login_required
def cancel_request(req_id: int):
    user = get_current_user()
    fr = query_one("SELECT * FROM friend_requests WHERE id = ?", (req_id,))
    if not fr or fr["sender_id"] != user["id"] or fr["status"] != "pending":
        return jsonify({"error": "Pending outgoing request not found."}), 404
    execute("DELETE FROM friend_requests WHERE id = ?", (req_id,))
    return jsonify({"message": "Friend request cancelled."})


@social_bp.delete("/friends/<int:friend_id>")
@login_required
def remove_friend(friend_id: int):
    user = get_current_user()
    if not _are_friends(user["id"], friend_id):
        return jsonify({"error": "User is not in your friends list."}), 404
    execute(
        "DELETE FROM friends WHERE (user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?)",
        (user["id"], friend_id, friend_id, user["id"]),
    )
    execute(
        "DELETE FROM friend_requests WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?)",
        (user["id"], friend_id, friend_id, user["id"]),
    )
    return jsonify({"message": "Friend removed."})


@social_bp.get("/profile/<int:target_id>")
@login_required
def view_public_profile(target_id: int):
    user = get_current_user()
    target = query_one("SELECT * FROM users WHERE id = ?", (target_id,))
    if not target:
        return jsonify({"error": "User not found."}), 404

    is_self = target_id == user["id"]
    is_friend = _are_friends(user["id"], target_id)

    relationship = "self" if is_self else ("friend" if is_friend else "none")
    if not is_self and not is_friend:
        if query_one("SELECT id FROM friend_requests WHERE sender_id = ? AND receiver_id = ? AND status = 'pending'", (user["id"], target_id)):
            relationship = "request_sent"
        elif query_one("SELECT id FROM friend_requests WHERE sender_id = ? AND receiver_id = ? AND status = 'pending'", (target_id, user["id"])):
            relationship = "request_received"

    profile_data = {
        "user": serialize_user(target),
        "relationship": relationship,
        "taste": compute_shared_taste_compatibility(user, target) if not is_self else None,
        "private_access": bool(is_self or is_friend),
    }

    # Privacy gate: only accepted friends (or self) see watch history, recommendations & shared Twin Playlists.
    if is_self or is_friend:
        watched_rows = query_all(
            """
            SELECT m.*, h.user_rating, h.watched_at
            FROM watch_history h
            JOIN movies m ON m.id = h.movie_id
            WHERE h.user_id = ?
            ORDER BY h.watched_at DESC
            LIMIT 8
            """,
            (target_id,),
        )
        profile_data["recent_watched"] = [
            {**serialize_movie(r), "user_rating": r.get("user_rating"), "watched_at": r.get("watched_at")}
            for r in watched_rows
        ]
        shared_playlists = query_all(
            """
            SELECT tp.id, tp.name, tp.description, tp.cover_url, tp.created_at
            FROM twin_playlists tp
            JOIN playlist_members pm1 ON pm1.playlist_id = tp.id AND pm1.user_id = ?
            JOIN playlist_members pm2 ON pm2.playlist_id = tp.id AND pm2.user_id = ?
            ORDER BY tp.created_at DESC
            """,
            (user["id"], target_id),
        )
        profile_data["shared_playlists"] = shared_playlists

        if is_friend:
            rec_count = query_one(
                """
                SELECT COUNT(*) AS c FROM recommendations
                WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?)
                """,
                (user["id"], target_id, target_id, user["id"]),
            ) or {"c": 0}
            profile_data["shared_recommendations_count"] = int(rec_count["c"])

    return jsonify(profile_data)
