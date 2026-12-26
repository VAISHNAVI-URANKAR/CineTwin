from flask import Blueprint, jsonify

from auth import get_current_user, login_required
from db import execute, query_all, query_one, serialize_user

notif_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notif_bp.get("")
@login_required
def list_notifications():
    user = get_current_user()
    rows = query_all(
        """
        SELECT * FROM notifications
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 60
        """,
        (user["id"],),
    )
    unread_row = query_one(
        "SELECT COUNT(*) AS c FROM notifications WHERE user_id = ? AND is_read = 0",
        (user["id"],),
    ) or {"c": 0}

    items = []
    for r in rows:
        actor = None
        if r.get("actor_id"):
            actor_row = query_one("SELECT * FROM users WHERE id = ?", (r["actor_id"],))
            if actor_row:
                actor = serialize_user(actor_row)
        items.append({
            "id": r["id"],
            "type": r["type"],
            "title": r["title"],
            "message": r["message"],
            "link_path": r.get("link_path", ""),
            "is_read": bool(r["is_read"]),
            "created_at": r["created_at"],
            "actor": actor,
        })

    return jsonify({
        "unread_count": int(unread_row["c"]),
        "notifications": items,
    })


@notif_bp.get("/unread-count")
@login_required
def unread_count():
    user = get_current_user()
    row = query_one(
        "SELECT COUNT(*) AS c FROM notifications WHERE user_id = ? AND is_read = 0",
        (user["id"],),
    ) or {"c": 0}
    return jsonify({"unread_count": int(row["c"])})


@notif_bp.patch("/<int:notif_id>/read")
@login_required
def mark_read(notif_id: int):
    user = get_current_user()
    execute(
        "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
        (notif_id, user["id"]),
    )
    return jsonify({"message": "Notification marked as read."})


@notif_bp.post("/read-all")
@login_required
def mark_all_read():
    user = get_current_user()
    execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user["id"],))
    return jsonify({"message": "All notifications marked as read."})
