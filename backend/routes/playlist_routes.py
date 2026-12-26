from flask import Blueprint, jsonify, request

from auth import get_current_user, login_required
from db import (
    create_notification,
    execute,
    log_playlist_activity,
    query_all,
    query_one,
    serialize_movie,
    serialize_user,
)
from recommender import compute_shared_taste_compatibility

playlist_bp = Blueprint("playlists", __name__, url_prefix="/api/playlists")

VALID_STATUSES = ("suggested", "approved_by_both", "watching", "watched")


def _get_membership(playlist_id: int, user_id: int):
    return query_one(
        "SELECT * FROM playlist_members WHERE playlist_id = ? AND user_id = ?",
        (playlist_id, user_id),
    )


def _are_friends(user_a_id: int, user_b_id: int) -> bool:
    return query_one(
        "SELECT id FROM friends WHERE user_id = ? AND friend_id = ?",
        (user_a_id, user_b_id),
    ) is not None


def _other_member_ids(playlist_id: int, current_user_id: int) -> list[int]:
    rows = query_all(
        "SELECT user_id FROM playlist_members WHERE playlist_id = ? AND user_id <> ?",
        (playlist_id, current_user_id),
    )
    return [int(r["user_id"]) for r in rows]


def _serialize_playlist_summary(playlist_row: dict, current_user_id: int) -> dict:
    pid = playlist_row["id"]
    members_raw = query_all(
        """
        SELECT pm.role, pm.status AS invite_status, pm.joined_at, u.*
        FROM playlist_members pm
        JOIN users u ON u.id = pm.user_id
        WHERE pm.playlist_id = ?
        ORDER BY pm.role DESC, pm.joined_at ASC
        """,
        (pid,),
    )
    members = [
        {**serialize_user(m), "role": m["role"], "invite_status": m["invite_status"], "joined_at": m["joined_at"]}
        for m in members_raw
    ]
    my_membership = next((m for m in members_raw if int(m["id"]) == current_user_id), None)

    movie_rows = query_all(
        """
        SELECT pm.status, m.poster_url, m.accent_color, m.title
        FROM playlist_movies pm
        JOIN movies m ON m.id = pm.movie_id
        WHERE pm.playlist_id = ?
        ORDER BY pm.added_at DESC
        """,
        (pid,),
    )
    status_counts = {"suggested": 0, "approved_by_both": 0, "watching": 0, "watched": 0}
    for mr in movie_rows:
        st = mr["status"]
        if st in status_counts:
            status_counts[st] += 1

    taste = None
    if len(members_raw) >= 2:
        taste = compute_shared_taste_compatibility(members_raw[0], members_raw[1])

    return {
        "id": pid,
        "name": playlist_row["name"],
        "description": playlist_row.get("description", ""),
        "cover_url": playlist_row.get("cover_url", ""),
        "created_by": playlist_row["created_by"],
        "created_at": playlist_row["created_at"],
        "my_role": my_membership["role"] if my_membership else None,
        "my_status": my_membership["invite_status"] if my_membership else None,
        "members": members,
        "movie_count": len(movie_rows),
        "status_counts": status_counts,
        "preview_posters": [
            {"poster_url": m["poster_url"], "accent_color": m["accent_color"], "title": m["title"]}
            for m in movie_rows[:4]
        ],
        "taste": taste,
    }


def _serialize_playlist_detail(playlist_row: dict, current_user_id: int) -> dict:
    summary = _serialize_playlist_summary(playlist_row, current_user_id)
    pid = playlist_row["id"]

    pm_rows = query_all(
        """
        SELECT pm.*, u.id AS adder_id, u.username AS adder_username, u.display_name AS adder_display_name, u.avatar_url AS adder_avatar_url
        FROM playlist_movies pm
        JOIN users u ON u.id = pm.added_by
        WHERE pm.playlist_id = ?
        ORDER BY pm.added_at DESC
        """,
        (pid,),
    )

    # Batch-load movies, likes, approvals & comments to avoid N+1 queries.
    pm_ids = [int(pm["id"]) for pm in pm_rows]
    movie_ids = sorted({int(pm["movie_id"]) for pm in pm_rows})

    movies_by_id: dict[int, dict] = {}
    likes_by_pm: dict[int, list[dict]] = {}
    approvals_by_pm: dict[int, list[dict]] = {}
    comments_by_pm: dict[int, list[dict]] = {}

    if movie_ids:
        m_ph = ",".join("?" for _ in movie_ids)
        for m in query_all(f"SELECT * FROM movies WHERE id IN ({m_ph})", tuple(movie_ids)):
            movies_by_id[int(m["id"])] = serialize_movie(m)

    if pm_ids:
        p_ph = ",".join("?" for _ in pm_ids)
        for l in query_all(
            f"""
            SELECT l.playlist_movie_id, l.user_id, u.display_name, u.username
            FROM likes l
            JOIN users u ON u.id = l.user_id
            WHERE l.playlist_movie_id IN ({p_ph})
            """,
            tuple(pm_ids),
        ):
            likes_by_pm.setdefault(int(l["playlist_movie_id"]), []).append({
                "user_id": l["user_id"],
                "display_name": l["display_name"],
                "username": l["username"],
            })

        for a in query_all(
            f"""
            SELECT a.playlist_movie_id, a.user_id, u.display_name, u.username
            FROM playlist_movie_approvals a
            JOIN users u ON u.id = a.user_id
            WHERE a.playlist_movie_id IN ({p_ph})
            """,
            tuple(pm_ids),
        ):
            approvals_by_pm.setdefault(int(a["playlist_movie_id"]), []).append({
                "user_id": a["user_id"],
                "display_name": a["display_name"],
                "username": a["username"],
            })

        for c in query_all(
            f"""
            SELECT c.playlist_movie_id, c.id, c.content, c.created_at, c.user_id, u.username, u.display_name, u.avatar_url
            FROM comments c
            JOIN users u ON u.id = c.user_id
            WHERE c.playlist_movie_id IN ({p_ph})
            ORDER BY c.created_at ASC
            """,
            tuple(pm_ids),
        ):
            comments_by_pm.setdefault(int(c["playlist_movie_id"]), []).append({
                "id": c["id"],
                "content": c["content"],
                "created_at": c["created_at"],
                "can_delete": (
                    int(c["user_id"]) == current_user_id
                    or int(playlist_row["created_by"]) == current_user_id
                ),
                "user": {
                    "id": c["user_id"],
                    "username": c["username"],
                    "display_name": c["display_name"],
                    "avatar_url": c["avatar_url"],
                },
            })

    items = []
    for pm in pm_rows:
        pmid = int(pm["id"])
        like_rows = likes_by_pm.get(pmid, [])
        approval_rows = approvals_by_pm.get(pmid, [])
        comment_rows = comments_by_pm.get(pmid, [])
        items.append({
            "id": pmid,
            "movie": movies_by_id.get(int(pm["movie_id"])),
            "added_by": {
                "id": pm["adder_id"],
                "username": pm["adder_username"],
                "display_name": pm["adder_display_name"],
                "avatar_url": pm["adder_avatar_url"],
            },
            "status": pm["status"],
            "added_at": pm["added_at"],
            "like_count": len(like_rows),
            "liked_by_me": any(int(l["user_id"]) == current_user_id for l in like_rows),
            "likes": like_rows,
            "approvals": approval_rows,
            "approved_by_me": any(int(a["user_id"]) == current_user_id for a in approval_rows),
            "comments": comment_rows,
            "can_remove": (
                int(pm["added_by"]) == current_user_id
                or int(playlist_row["created_by"]) == current_user_id
            ),
        })

    activity_rows = query_all(
        """
        SELECT a.id, a.action_type, a.summary, a.created_at, u.id AS user_id, u.display_name, u.username, u.avatar_url
        FROM playlist_activity a
        LEFT JOIN users u ON u.id = a.user_id
        WHERE a.playlist_id = ?
        ORDER BY a.created_at DESC, a.id DESC
        LIMIT 40
        """,
        (pid,),
    )
    summary["movies"] = items
    summary["activity"] = [
        {
            "id": a["id"],
            "action_type": a["action_type"],
            "summary": a["summary"],
            "created_at": a["created_at"],
            "user": {
                "id": a["user_id"],
                "display_name": a["display_name"],
                "username": a["username"],
                "avatar_url": a["avatar_url"],
            } if a["user_id"] else None,
        }
        for a in activity_rows
    ]
    return summary


@playlist_bp.get("")
@login_required
def list_playlists():
    user = get_current_user()
    rows = query_all(
        """
        SELECT tp.*
        FROM twin_playlists tp
        JOIN playlist_members pm ON pm.playlist_id = tp.id
        WHERE pm.user_id = ?
        ORDER BY tp.created_at DESC
        """,
        (user["id"],),
    )
    return jsonify({
        "playlists": [_serialize_playlist_summary(r, user["id"]) for r in rows]
    })


@playlist_bp.post("")
@login_required
def create_playlist():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()[:120]
    description = (data.get("description") or "").strip()[:400]
    cover_url = (data.get("cover_url") or "gradient:crimson").strip()
    friend_id = data.get("friend_id")

    if not name:
        return jsonify({"error": "Please give your Twin Playlist a name."}), 400
    if not friend_id:
        return jsonify({"error": "Please select an accepted friend to invite."}), 400
    try:
        friend_id = int(friend_id)
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid friend selected."}), 400

    if friend_id == user["id"] or not _are_friends(user["id"], friend_id):
        return jsonify({"error": "You can only create a Twin Playlist with an accepted friend."}), 403

    friend = query_one("SELECT * FROM users WHERE id = ?", (friend_id,))
    if not friend:
        return jsonify({"error": "Friend not found."}), 404

    pid = execute(
        "INSERT INTO twin_playlists (name, description, cover_url, created_by) VALUES (?, ?, ?, ?)",
        (name, description, cover_url, user["id"]),
        return_id=True,
    )
    execute(
        "INSERT INTO playlist_members (playlist_id, user_id, role, status) VALUES (?, ?, 'owner', 'accepted')",
        (pid, user["id"]),
    )
    execute(
        "INSERT INTO playlist_members (playlist_id, user_id, role, status) VALUES (?, ?, 'member', 'invited')",
        (pid, friend_id),
    )
    log_playlist_activity(
        pid,
        user["id"],
        "created",
        f"{user['display_name']} created \"{name}\" and invited {friend['display_name']}.",
    )
    create_notification(
        friend_id,
        "playlist_invite",
        "New Twin Playlist invitation",
        f"{user['display_name']} invited you to collaborate on \"{name}\".",
        actor_id=user["id"],
        link_path=f"/twin-playlists/{pid}",
    )

    row = query_one("SELECT * FROM twin_playlists WHERE id = ?", (pid,))
    return jsonify({
        "message": f"Twin Playlist \"{name}\" created!",
        "playlist": _serialize_playlist_summary(row, user["id"]),
    }), 201


@playlist_bp.get("/<int:playlist_id>")
@login_required
def get_playlist(playlist_id: int):
    user = get_current_user()
    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))
    if not playlist:
        return jsonify({"error": "Twin Playlist not found."}), 404
    if not _get_membership(playlist_id, user["id"]):
        return jsonify({"error": "You do not have access to this Twin Playlist."}), 403
    return jsonify({"playlist": _serialize_playlist_detail(playlist, user["id"])})


@playlist_bp.post("/<int:playlist_id>/respond")
@login_required
def respond_invite(playlist_id: int):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    action = (data.get("action") or "").strip().lower()
    if action not in ("accept", "decline"):
        return jsonify({"error": "Action must be 'accept' or 'decline'."}), 400

    membership = _get_membership(playlist_id, user["id"])
    if not membership:
        return jsonify({"error": "Playlist invitation not found."}), 404
    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))

    if action == "accept":
        execute(
            "UPDATE playlist_members SET status = 'accepted', joined_at = CURRENT_TIMESTAMP WHERE id = ?",
            (membership["id"],),
        )
        log_playlist_activity(
            playlist_id,
            user["id"],
            "joined",
            f"{user['display_name']} accepted the invitation to \"{playlist['name']}\".",
        )
        for other_id in _other_member_ids(playlist_id, user["id"]):
            create_notification(
                other_id,
                "playlist_accepted",
                f"{user['display_name']} joined {playlist['name']}",
                f"Your Twin Playlist \"{playlist['name']}\" is now active for both of you!",
                actor_id=user["id"],
                link_path=f"/twin-playlists/{playlist_id}",
            )
        return jsonify({"message": "Invitation accepted!", "playlist": _serialize_playlist_detail(playlist, user["id"])})
    else:
        execute("DELETE FROM playlist_members WHERE id = ?", (membership["id"],))
        log_playlist_activity(
            playlist_id,
            user["id"],
            "declined",
            f"{user['display_name']} declined the invitation.",
        )
        return jsonify({"message": "Invitation declined."})


@playlist_bp.delete("/<int:playlist_id>")
@login_required
def delete_playlist(playlist_id: int):
    user = get_current_user()
    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))
    if not playlist:
        return jsonify({"error": "Twin Playlist not found."}), 404
    if int(playlist["created_by"]) != user["id"]:
        return jsonify({"error": "Only the playlist creator can delete this Twin Playlist."}), 403
    execute("DELETE FROM twin_playlists WHERE id = ?", (playlist_id,))
    return jsonify({"message": "Twin Playlist deleted."})


@playlist_bp.post("/<int:playlist_id>/movies")
@login_required
def add_movie_to_playlist(playlist_id: int):
    user = get_current_user()
    membership = _get_membership(playlist_id, user["id"])
    if not membership:
        return jsonify({"error": "You are not a member of this Twin Playlist."}), 403
    if membership["status"] != "accepted":
        return jsonify({"error": "Please accept the playlist invitation first."}), 403

    data = request.get_json(silent=True) or {}
    try:
        movie_id = int(data.get("movie_id"))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid movie selected."}), 400

    movie = query_one("SELECT id, title FROM movies WHERE id = ?", (movie_id,))
    if not movie:
        return jsonify({"error": "Movie not found."}), 404

    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))
    dup = query_one(
        "SELECT id FROM playlist_movies WHERE playlist_id = ? AND movie_id = ?",
        (playlist_id, movie_id),
    )
    if dup:
        return jsonify({"error": f"\"{movie['title']}\" is already in this Twin Playlist."}), 409

    pmid = execute(
        """
        INSERT INTO playlist_movies (playlist_id, movie_id, added_by, status)
        VALUES (?, ?, ?, 'suggested')
        """,
        (playlist_id, movie_id, user["id"]),
        return_id=True,
    )
    # Automatically record the adder's approval so when the partner approves, status becomes 'approved_by_both'.
    execute(
        "INSERT INTO playlist_movie_approvals (playlist_movie_id, user_id) VALUES (?, ?)",
        (pmid, user["id"]),
    )
    log_playlist_activity(
        playlist_id,
        user["id"],
        "movie_added",
        f"{user['display_name']} added \"{movie['title']}\" as Suggested.",
    )
    for other_id in _other_member_ids(playlist_id, user["id"]):
        create_notification(
            other_id,
            "playlist_movie_added",
            f"New movie in {playlist['name']}",
            f"{user['display_name']} suggested \"{movie['title']}\" in \"{playlist['name']}\".",
            actor_id=user["id"],
            link_path=f"/twin-playlists/{playlist_id}",
        )

    return jsonify({
        "message": f"Added \"{movie['title']}\" to {playlist['name']}!",
        "playlist": _serialize_playlist_detail(playlist, user["id"]),
    }), 201


def _dual_approval_count(playlist_id: int, pmid: int) -> tuple[int, int]:
    """Return (accepted_member_count, accepted_member_approval_count)."""
    accepted_row = query_one(
        "SELECT COUNT(*) AS c FROM playlist_members WHERE playlist_id = ? AND status = 'accepted'",
        (playlist_id,),
    ) or {"c": 0}
    approval_row = query_one(
        """
        SELECT COUNT(DISTINCT a.user_id) AS c
        FROM playlist_movie_approvals a
        JOIN playlist_members pm
          ON pm.playlist_id = ? AND pm.user_id = a.user_id AND pm.status = 'accepted'
        WHERE a.playlist_movie_id = ?
        """,
        (playlist_id, pmid),
    ) or {"c": 0}
    return int(accepted_row["c"]), int(approval_row["c"])


@playlist_bp.post("/<int:playlist_id>/invite")
@login_required
def invite_replacement_friend(playlist_id: int):
    """Allow playlist creator to invite a friend when fewer than 2 members remain."""
    user = get_current_user()
    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))
    if not playlist:
        return jsonify({"error": "Twin Playlist not found."}), 404
    if int(playlist["created_by"]) != user["id"]:
        return jsonify({"error": "Only the playlist creator can invite a friend."}), 403

    member_count_row = query_one(
        "SELECT COUNT(*) AS c FROM playlist_members WHERE playlist_id = ?",
        (playlist_id,),
    ) or {"c": 0}
    if int(member_count_row["c"]) >= 2:
        return jsonify({"error": "This Twin Playlist already has two members."}), 409

    data = request.get_json(silent=True) or {}
    try:
        friend_id = int(data.get("friend_id"))
    except (ValueError, TypeError):
        return jsonify({"error": "Please select an accepted friend to invite."}), 400

    if friend_id == user["id"] or not _are_friends(user["id"], friend_id):
        return jsonify({"error": "You can only invite an accepted friend."}), 403

    friend = query_one("SELECT id, display_name FROM users WHERE id = ?", (friend_id,))
    if not friend:
        return jsonify({"error": "Friend not found."}), 404

    execute(
        "INSERT INTO playlist_members (playlist_id, user_id, role, status) VALUES (?, ?, 'member', 'invited')",
        (playlist_id, friend_id),
    )
    log_playlist_activity(
        playlist_id,
        user["id"],
        "invited",
        f"{user['display_name']} invited {friend['display_name']} to collaborate.",
    )
    create_notification(
        friend_id,
        "playlist_invite",
        "New Twin Playlist invitation",
        f"{user['display_name']} invited you to collaborate on \"{playlist['name']}\".",
        actor_id=user["id"],
        link_path=f"/twin-playlists/{playlist_id}",
    )
    return jsonify({
        "message": f"Invited {friend['display_name']} to {playlist['name']}!",
        "playlist": _serialize_playlist_detail(playlist, user["id"]),
    }), 201


@playlist_bp.post("/<int:playlist_id>/movies/<int:pmid>/approve")
@login_required
def approve_playlist_movie(playlist_id: int, pmid: int):
    user = get_current_user()
    membership = _get_membership(playlist_id, user["id"])
    if not membership or membership["status"] != "accepted":
        return jsonify({"error": "Only accepted playlist members can approve movies."}), 403

    pm = query_one("SELECT * FROM playlist_movies WHERE id = ? AND playlist_id = ?", (pmid, playlist_id))
    if not pm:
        return jsonify({"error": "Movie entry not found."}), 404

    existing = query_one(
        "SELECT id FROM playlist_movie_approvals WHERE playlist_movie_id = ? AND user_id = ?",
        (pmid, user["id"]),
    )
    if not existing:
        execute(
            "INSERT INTO playlist_movie_approvals (playlist_movie_id, user_id) VALUES (?, ?)",
            (pmid, user["id"]),
        )

    accepted_members, approval_count = _dual_approval_count(playlist_id, pmid)
    movie = query_one("SELECT title FROM movies WHERE id = ?", (pm["movie_id"],))
    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))

    # Strictly require >= 2 accepted members AND >= 2 approvals before promoting.
    if accepted_members >= 2 and approval_count >= 2 and pm["status"] == "suggested":
        execute("UPDATE playlist_movies SET status = 'approved_by_both' WHERE id = ?", (pmid,))
        log_playlist_activity(
            playlist_id,
            user["id"],
            "approved_by_both",
            f"Both members approved \"{movie['title']}\" — ready to watch!",
        )
        for other_id in _other_member_ids(playlist_id, user["id"]):
            create_notification(
                other_id,
                "playlist_approved",
                f"Matched pick in {playlist['name']}!",
                f"{user['display_name']} approved \"{movie['title']}\" — now Approved by Both!",
                actor_id=user["id"],
                link_path=f"/twin-playlists/{playlist_id}",
            )
    else:
        log_playlist_activity(
            playlist_id,
            user["id"],
            "approved",
            f"{user['display_name']} approved \"{movie['title']}\".",
        )

    return jsonify({
        "message": (
            "Matched pick — Approved by both!"
            if (accepted_members >= 2 and approval_count >= 2)
            else "Approval recorded! Waiting for your Twin to approve."
        ),
        "playlist": _serialize_playlist_detail(playlist, user["id"]),
    })


@playlist_bp.patch("/<int:playlist_id>/movies/<int:pmid>/status")
@login_required
def update_playlist_movie_status(playlist_id: int, pmid: int):
    user = get_current_user()
    membership = _get_membership(playlist_id, user["id"])
    if not membership or membership["status"] != "accepted":
        return jsonify({"error": "Only accepted playlist members can update movie status."}), 403

    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip().lower()
    if new_status not in VALID_STATUSES:
        return jsonify({"error": f"Status must be one of: {', '.join(VALID_STATUSES)}."}), 400

    pm = query_one("SELECT * FROM playlist_movies WHERE id = ? AND playlist_id = ?", (pmid, playlist_id))
    if not pm:
        return jsonify({"error": "Movie entry not found."}), 404

    if new_status == "approved_by_both":
        accepted_members, approval_count = _dual_approval_count(playlist_id, pmid)
        if accepted_members < 2:
            return jsonify({
                "error": "Both members must accept the playlist before marking a movie as Approved by both.",
            }), 400
        if approval_count < 2:
            return jsonify({
                "error": "Both members must approve this movie first using the Approve Together button.",
            }), 400

    execute("UPDATE playlist_movies SET status = ? WHERE id = ?", (new_status, pmid))
    movie = query_one("SELECT title FROM movies WHERE id = ?", (pm["movie_id"],))
    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))

    nice_label = {
        "suggested": "Suggested",
        "approved_by_both": "Approved by both",
        "watching": "Watching",
        "watched": "Watched",
    }[new_status]

    log_playlist_activity(
        playlist_id,
        user["id"],
        "status_changed",
        f"{user['display_name']} moved \"{movie['title']}\" to {nice_label}.",
    )
    if new_status == "watched":
        if not query_one("SELECT id FROM watch_history WHERE user_id = ? AND movie_id = ?", (user["id"], pm["movie_id"])):
            execute("INSERT INTO watch_history (user_id, movie_id) VALUES (?, ?)", (user["id"], pm["movie_id"]))

    for other_id in _other_member_ids(playlist_id, user["id"]):
        create_notification(
            other_id,
            "playlist_status",
            f"Status updated in {playlist['name']}",
            f"{user['display_name']} marked \"{movie['title']}\" as {nice_label}.",
            actor_id=user["id"],
            link_path=f"/twin-playlists/{playlist_id}",
        )

    return jsonify({
        "message": f"Updated status to {nice_label}.",
        "playlist": _serialize_playlist_detail(playlist, user["id"]),
    })


@playlist_bp.delete("/<int:playlist_id>/movies/<int:pmid>")
@login_required
def remove_movie_from_playlist(playlist_id: int, pmid: int):
    user = get_current_user()
    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))
    if not playlist:
        return jsonify({"error": "Twin Playlist not found."}), 404
    pm = query_one("SELECT * FROM playlist_movies WHERE id = ? AND playlist_id = ?", (pmid, playlist_id))
    if not pm:
        return jsonify({"error": "Movie entry not found."}), 404

    if int(pm["added_by"]) != user["id"] and int(playlist["created_by"]) != user["id"]:
        return jsonify({"error": "Only the member who added this movie or the playlist creator can remove it."}), 403

    movie = query_one("SELECT title FROM movies WHERE id = ?", (pm["movie_id"],))
    execute("DELETE FROM playlist_movies WHERE id = ?", (pmid,))
    log_playlist_activity(
        playlist_id,
        user["id"],
        "movie_removed",
        f"{user['display_name']} removed \"{movie['title'] if movie else 'a movie'}\" from the playlist.",
    )
    return jsonify({
        "message": "Movie removed from playlist.",
        "playlist": _serialize_playlist_detail(playlist, user["id"]),
    })


@playlist_bp.post("/<int:playlist_id>/movies/<int:pmid>/like")
@login_required
def toggle_like(playlist_id: int, pmid: int):
    user = get_current_user()
    membership = _get_membership(playlist_id, user["id"])
    if not membership or membership["status"] != "accepted":
        return jsonify({"error": "Only accepted playlist members can like suggestions."}), 403

    pm = query_one("SELECT * FROM playlist_movies WHERE id = ? AND playlist_id = ?", (pmid, playlist_id))
    if not pm:
        return jsonify({"error": "Movie entry not found."}), 404

    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))
    movie = query_one("SELECT title FROM movies WHERE id = ?", (pm["movie_id"],))

    existing = query_one(
        "SELECT id FROM likes WHERE playlist_movie_id = ? AND user_id = ?",
        (pmid, user["id"]),
    )
    if existing:
        execute("DELETE FROM likes WHERE id = ?", (existing["id"],))
        liked = False
    else:
        execute("INSERT INTO likes (playlist_movie_id, user_id) VALUES (?, ?)", (pmid, user["id"]))
        liked = True
        log_playlist_activity(
            playlist_id,
            user["id"],
            "liked",
            f"{user['display_name']} liked \"{movie['title']}\".",
        )
        for other_id in _other_member_ids(playlist_id, user["id"]):
            create_notification(
                other_id,
                "playlist_like",
                f"New like in {playlist['name']}",
                f"{user['display_name']} liked \"{movie['title']}\".",
                actor_id=user["id"],
                link_path=f"/twin-playlists/{playlist_id}",
            )

    return jsonify({
        "liked": liked,
        "playlist": _serialize_playlist_detail(playlist, user["id"]),
    })


@playlist_bp.post("/<int:playlist_id>/movies/<int:pmid>/comments")
@login_required
def add_comment(playlist_id: int, pmid: int):
    user = get_current_user()
    membership = _get_membership(playlist_id, user["id"])
    if not membership or membership["status"] != "accepted":
        return jsonify({"error": "Only accepted playlist members can comment."}), 403

    data = request.get_json(silent=True) or {}
    content = (data.get("content") or "").strip()[:500]
    if not content:
        return jsonify({"error": "Comment cannot be empty."}), 400

    pm = query_one("SELECT * FROM playlist_movies WHERE id = ? AND playlist_id = ?", (pmid, playlist_id))
    if not pm:
        return jsonify({"error": "Movie entry not found."}), 404

    execute(
        "INSERT INTO comments (playlist_movie_id, user_id, content) VALUES (?, ?, ?)",
        (pmid, user["id"], content),
    )
    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))
    movie = query_one("SELECT title FROM movies WHERE id = ?", (pm["movie_id"],))

    log_playlist_activity(
        playlist_id,
        user["id"],
        "commented",
        f"{user['display_name']} commented on \"{movie['title']}\": \"{content[:70]}\"",
    )
    for other_id in _other_member_ids(playlist_id, user["id"]):
        create_notification(
            other_id,
            "playlist_comment",
            f"New comment in {playlist['name']}",
            f"{user['display_name']} on \"{movie['title']}\": {content[:100]}",
            actor_id=user["id"],
            link_path=f"/twin-playlists/{playlist_id}",
        )

    return jsonify({
        "message": "Comment posted!",
        "playlist": _serialize_playlist_detail(playlist, user["id"]),
    }), 201


@playlist_bp.delete("/<int:playlist_id>/movies/<int:pmid>/comments/<int:comment_id>")
@login_required
def delete_comment(playlist_id: int, pmid: int, comment_id: int):
    user = get_current_user()
    playlist = query_one("SELECT * FROM twin_playlists WHERE id = ?", (playlist_id,))
    if not playlist:
        return jsonify({"error": "Twin Playlist not found."}), 404

    pm = query_one("SELECT id FROM playlist_movies WHERE id = ? AND playlist_id = ?", (pmid, playlist_id))
    if not pm:
        return jsonify({"error": "Movie entry not found."}), 404

    comment = query_one(
        "SELECT * FROM comments WHERE id = ? AND playlist_movie_id = ?",
        (comment_id, pmid),
    )
    if not comment:
        return jsonify({"error": "Comment not found."}), 404

    if int(comment["user_id"]) != user["id"] and int(playlist["created_by"]) != user["id"]:
        return jsonify({"error": "Only the comment author or playlist creator can delete this comment."}), 403

    execute("DELETE FROM comments WHERE id = ?", (comment_id,))
    return jsonify({
        "message": "Comment deleted.",
        "playlist": _serialize_playlist_detail(playlist, user["id"]),
    })
