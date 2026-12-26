import React, { useEffect, useState } from "react";
import { Send, Users, X } from "lucide-react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";
import Avatar from "./Avatar";

export default function RecommendModal({ movie, onClose, onSent }) {
  const { showToast } = useToast();
  const [friends, setFriends] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedFriendId, setSelectedFriendId] = useState("");
  const [message, setMessage] = useState(
    `Hey! I think you'll love ${movie.title}. Let me know what you think after watching!`
  );
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    apiRequest("/api/social/friends")
      .then((data) => {
        const list = data.friends || [];
        setFriends(list);
        if (list.length > 0) setSelectedFriendId(String(list[0].id));
      })
      .catch((err) => showToast(err.message, "error"))
      .finally(() => setLoading(false));
  }, [showToast]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFriendId) return;
    setSubmitting(true);
    try {
      const data = await apiRequest("/api/recommendations", {
        method: "POST",
        body: {
          receiver_id: Number(selectedFriendId),
          movie_id: movie.id,
          message: message.trim(),
        },
      });
      showToast(data.message || "Recommendation sent!");
      onSent?.();
      onClose();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal-panel narrow"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-label={`Recommend ${movie.title}`}
      >
        <button type="button" className="modal-close-btn" onClick={onClose} aria-label="Close">
          <X size={18} />
        </button>

        <h2 style={{ margin: "0 0 6px", fontFamily: "var(--font-display)" }}>
          Recommend to a Friend
        </h2>
        <p style={{ margin: "0 0 20px", color: "var(--text-secondary)", fontSize: "0.9rem" }}>
          Share <strong>{movie.title}</strong> ({movie.release_year}) with an accepted friend.
        </p>

        {loading ? (
          <div className="spinner-center" style={{ minHeight: 120 }}>
            <div className="spinner" />
          </div>
        ) : friends.length === 0 ? (
          <div className="empty-state" style={{ padding: 28 }}>
            <Users size={32} />
            <h3>No friends added yet</h3>
            <p style={{ fontSize: "0.88rem" }}>
              Add and accept friends first so you can send private recommendations.
            </p>
            <Link to="/friends" className="btn btn-primary btn-sm" onClick={onClose}>
              Find Friends
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div className="field">
              <label>Choose a friend</label>
              <div style={{ display: "flex", flexDirection: "column", gap: 8, maxHeight: 190, overflowY: "auto" }}>
                {friends.map((f) => {
                  const active = String(f.id) === selectedFriendId;
                  return (
                    <button
                      type="button"
                      key={f.id}
                      onClick={() => setSelectedFriendId(String(f.id))}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 10,
                        padding: "9px 12px",
                        borderRadius: 10,
                        background: active ? "var(--accent-soft)" : "#111114",
                        border: `1px solid ${active ? "var(--accent)" : "var(--border-subtle)"}`,
                        textAlign: "left",
                      }}
                    >
                      <Avatar user={f} size={32} />
                      <div style={{ flex: 1 }}>
                        <strong style={{ fontSize: "0.9rem", display: "block" }}>{f.display_name}</strong>
                        <small style={{ color: "var(--text-muted)" }}>@{f.username}</small>
                      </div>
                      {f.taste && (
                        <span className="match-pill">{f.taste.compatibility_score}% taste match</span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="field">
              <label htmlFor="rec-message">Personal note</label>
              <textarea
                id="rec-message"
                className="textarea"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                maxLength={500}
                placeholder="Tell your friend why they'll love this movie..."
              />
            </div>

            <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
              <button type="button" className="btn btn-secondary" onClick={onClose}>
                Cancel
              </button>
              <button type="submit" className="btn btn-primary" disabled={submitting || !selectedFriendId}>
                <Send size={15} /> {submitting ? "Sending..." : "Send Recommendation"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
