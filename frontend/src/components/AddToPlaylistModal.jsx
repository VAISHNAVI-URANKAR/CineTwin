import React, { useEffect, useState } from "react";
import { ListPlus, Plus, X } from "lucide-react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";

export default function AddToPlaylistModal({ movie, onClose, onAdded }) {
  const { showToast } = useToast();
  const [playlists, setPlaylists] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  useEffect(() => {
    apiRequest("/api/playlists")
      .then((data) => setPlaylists((data.playlists || []).filter((p) => p.my_status === "accepted")))
      .catch((err) => showToast(err.message, "error"))
      .finally(() => setLoading(false));
  }, [showToast]);

  const handleAdd = async (playlist) => {
    setBusyId(playlist.id);
    try {
      const data = await apiRequest(`/api/playlists/${playlist.id}/movies`, {
        method: "POST",
        body: { movie_id: movie.id },
      });
      showToast(data.message || `Added to ${playlist.name}`);
      onAdded?.(playlist);
      onClose();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal-panel narrow"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-label={`Add ${movie.title} to Twin Playlist`}
      >
        <button type="button" className="modal-close-btn" onClick={onClose} aria-label="Close">
          <X size={18} />
        </button>

        <h2 style={{ margin: "0 0 6px", fontFamily: "var(--font-display)" }}>
          Add to Twin Playlist
        </h2>
        <p style={{ margin: "0 0 20px", color: "var(--text-secondary)", fontSize: "0.9rem" }}>
          Suggest <strong>{movie.title}</strong> to watch together with a friend.
        </p>

        {loading ? (
          <div className="spinner-center" style={{ minHeight: 120 }}>
            <div className="spinner" />
          </div>
        ) : playlists.length === 0 ? (
          <div className="empty-state" style={{ padding: 28 }}>
            <ListPlus size={32} />
            <h3>No active Twin Playlists yet</h3>
            <p style={{ fontSize: "0.88rem" }}>Create one with an accepted friend to start collaborating.</p>
            <Link to="/twin-playlists" className="btn btn-primary btn-sm" onClick={onClose}>
              Create Twin Playlist
            </Link>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {playlists.map((pl) => (
              <div
                key={pl.id}
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 12,
                  padding: "12px 14px",
                  borderRadius: 10,
                  background: "#111114",
                  border: "1px solid var(--border-subtle)",
                }}
              >
                <div>
                  <strong style={{ display: "block", fontSize: "0.95rem" }}>{pl.name}</strong>
                  <small style={{ color: "var(--text-muted)" }}>
                    {pl.movie_count} movie{pl.movie_count === 1 ? "" : "s"} •{" "}
                    {pl.members.map((m) => m.display_name.split(" ")[0]).join(" & ")}
                  </small>
                </div>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={busyId === pl.id}
                  onClick={() => handleAdd(pl)}
                >
                  <Plus size={14} /> {busyId === pl.id ? "Adding..." : "Add"}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
