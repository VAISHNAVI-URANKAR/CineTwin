import React, { useEffect, useState } from "react";
import { ArrowLeft, ListMusic, Lock, UserPlus } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";
import Avatar from "../components/Avatar";
import PosterArt from "../components/PosterArt";

export default function FriendProfilePage() {
  const { userId } = useParams();
  const { showToast } = useToast();
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    apiRequest(`/api/social/profile/${userId}`)
      .then(setProfile)
      .catch((err) => showToast(err.message, "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [userId]);

  const sendRequest = async () => {
    try {
      const data = await apiRequest("/api/social/requests", {
        method: "POST",
        body: { receiver_id: Number(userId) },
      });
      showToast(data.message);
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (loading) return <div className="spinner-center" style={{ minHeight: "70vh" }}><div className="spinner" /></div>;
  if (!profile) return <div className="page-container"><div className="empty-state"><h3>User not found</h3></div></div>;

  const u = profile.user;

  return (
    <div className="page-container">
      <Link to="/friends" className="btn btn-ghost btn-sm" style={{ marginBottom: 16 }}>
        <ArrowLeft size={15} /> Back to Friends
      </Link>

      <div className="surface-card" style={{ display: "flex", flexWrap: "wrap", gap: 24, alignItems: "center", marginBottom: 24 }}>
        <Avatar user={u} size={86} />
        <div style={{ flex: 1, minWidth: 220 }}>
          <h1 style={{ fontFamily: "var(--font-display)", margin: "0 0 4px", fontSize: "1.9rem" }}>
            {u.display_name}
          </h1>
          <div style={{ color: "var(--text-muted)", marginBottom: 10 }}>@{u.username}</div>
          <p style={{ margin: "0 0 12px", color: "var(--text-secondary)" }}>
            {u.bio || "Movie lover on CineTwin."}
          </p>
          <div className="chip-row">
            {u.favorite_genres?.map((g) => <span key={g} className="chip">{g}</span>)}
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 10, alignItems: "flex-end" }}>
          {profile.taste && (
            <span className="match-pill" style={{ fontSize: "0.88rem", padding: "5px 12px" }}>
              {profile.taste.compatibility_score}% Taste Match
            </span>
          )}
          {profile.relationship === "none" && (
            <button type="button" className="btn btn-primary btn-sm" onClick={sendRequest}>
              <UserPlus size={14} /> Add Friend
            </button>
          )}
          {profile.relationship === "request_sent" && (
            <span className="status-badge status-pending">Friend Request Sent</span>
          )}
        </div>
      </div>

      {!profile.private_access ? (
        <div className="empty-state">
          <Lock size={34} />
          <h3>Friends-only activity</h3>
          <p>Accept or send a friend request to view {u.display_name}'s recent watches and shared Twin Playlists.</p>
        </div>
      ) : (
        <div style={{ display: "grid", gap: 26 }}>
          <section>
            <h2 style={{ fontFamily: "var(--font-display)", margin: "0 0 12px", display: "flex", alignItems: "center", gap: 8 }}>
              <ListMusic size={18} color="var(--accent)" /> Shared Twin Playlists ({profile.shared_playlists?.length || 0})
            </h2>
            {profile.shared_playlists?.length > 0 ? (
              <div className="cards-grid-3">
                {profile.shared_playlists.map((pl) => (
                  <Link key={pl.id} to={`/twin-playlists/${pl.id}`} className="surface-card interactive">
                    <strong style={{ display: "block", fontSize: "1.05rem", marginBottom: 6 }}>{pl.name}</strong>
                    <small style={{ color: "var(--text-secondary)" }}>{pl.description}</small>
                  </Link>
                ))}
              </div>
            ) : (
              <p style={{ color: "var(--text-muted)" }}>No shared Twin Playlists yet.</p>
            )}
          </section>

          <section>
            <h2 style={{ fontFamily: "var(--font-display)", margin: "0 0 12px" }}>
              Recently Watched
            </h2>
            {profile.recent_watched?.length > 0 ? (
              <div className="movie-grid">
                {profile.recent_watched.map((m) => (
                  <div key={m.id} className="surface-card" style={{ padding: 8 }}>
                    <div style={{ aspectRatio: "2/3", borderRadius: 8, overflow: "hidden", marginBottom: 8 }}>
                      <PosterArt movie={m} />
                    </div>
                    <strong style={{ fontSize: "0.84rem", display: "block", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                      {m.title}
                    </strong>
                    {m.user_rating && (
                      <small style={{ color: "#fbbf24" }}>Rated {m.user_rating}/10</small>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: "var(--text-muted)" }}>No watched movies recorded yet.</p>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
