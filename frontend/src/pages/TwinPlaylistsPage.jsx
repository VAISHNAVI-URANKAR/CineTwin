import React, { useCallback, useEffect, useState } from "react";
import { Check, HeartHandshake, Plus, Users, X } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";
import Avatar from "../components/Avatar";
import PosterArt from "../components/PosterArt";

const COVER_OPTIONS = [
  { key: "gradient:crimson", label: "Crimson Night", bg: "linear-gradient(135deg, #e50914 0%, #3b0764 100%)" },
  { key: "gradient:ocean", label: "Midnight Ocean", bg: "linear-gradient(135deg, #0ea5e9 0%, #1e1b4b 100%)" },
  { key: "gradient:gold", label: "Cinema Gold", bg: "linear-gradient(135deg, #f59e0b 0%, #451a03 100%)" },
  { key: "gradient:emerald", label: "Indie Emerald", bg: "linear-gradient(135deg, #10b981 0%, #052e16 100%)" },
];

export default function TwinPlaylistsPage() {
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [playlists, setPlaylists] = useState([]);
  const [friends, setFriends] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [friendId, setFriendId] = useState("");
  const [coverUrl, setCoverUrl] = useState("gradient:crimson");
  const [creating, setCreating] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const [plRes, frRes] = await Promise.all([
        apiRequest("/api/playlists"),
        apiRequest("/api/social/friends"),
      ]);
      setPlaylists(plRes.playlists || []);
      const fl = frRes.friends || [];
      setFriends(fl);
      if (fl.length > 0 && !friendId) setFriendId(String(fl[0].id));
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [friendId, showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setCreating(true);
    try {
      const data = await apiRequest("/api/playlists", {
        method: "POST",
        body: {
          name: name.trim(),
          description: description.trim(),
          friend_id: Number(friendId),
          cover_url: coverUrl,
        },
      });
      showToast(data.message);
      setShowCreate(false);
      setName("");
      setDescription("");
      navigate(`/twin-playlists/${data.playlist.id}`);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setCreating(false);
    }
  };

  const handleInviteRespond = async (playlistId, action) => {
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/respond`, {
        method: "POST",
        body: { action },
      });
      showToast(data.message, action === "accept" ? "success" : "info");
      loadData();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const invites = playlists.filter((p) => p.my_status === "invited");
  const active = playlists.filter((p) => p.my_status === "accepted");

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <div className="hero-kicker" style={{ marginBottom: 10 }}>
            <HeartHandshake size={13} /> Signature Feature
          </div>
          <h1 className="page-title">Twin Playlists</h1>
          <p className="page-subtitle">
            Shared collaborative movie playlists for two friends. Suggest films, vote with likes,
            comment, approve together, and track your movie nights.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => setShowCreate(true)}>
          <Plus size={16} /> New Twin Playlist
        </button>
      </div>

      {loading ? (
        <div className="spinner-center"><div className="spinner" /></div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 32 }}>
          {invites.length > 0 && (
            <section>
              <h2 style={{ fontFamily: "var(--font-display)", margin: "0 0 12px", fontSize: "1.2rem" }}>
                Pending Invitations ({invites.length})
              </h2>
              <div className="cards-grid-2">
                {invites.map((pl) => (
                  <div key={pl.id} className="surface-card" style={{ borderColor: "var(--accent)", display: "flex", flexDirection: "column", gap: 12 }}>
                    <div>
                      <span className="status-badge status-pending" style={{ marginBottom: 8 }}>Invited</span>
                      <h3 style={{ margin: 0, fontSize: "1.25rem" }}>{pl.name}</h3>
                      <p style={{ margin: "6px 0 0", color: "var(--text-secondary)", fontSize: "0.88rem" }}>
                        {pl.description || "You were invited to collaborate on this Twin Playlist."}
                      </p>
                    </div>
                    <div style={{ display: "flex", gap: 8 }}>
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => handleInviteRespond(pl.id, "accept")}>
                        <Check size={14} /> Accept Invitation
                      </button>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleInviteRespond(pl.id, "decline")}>
                        <X size={14} /> Decline
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

          {active.length === 0 ? (
            <div className="empty-state">
              <HeartHandshake size={42} color="var(--accent)" />
              <h3>Create your first Twin Playlist</h3>
              <p>Pick an accepted friend and start building a shared movie night lineup like "Our Weekend Movies".</p>
              <button type="button" className="btn btn-primary" onClick={() => setShowCreate(true)}>
                <Plus size={16} /> Create Twin Playlist
              </button>
            </div>
          ) : (
            <div className="cards-grid-2">
              {active.map((pl) => {
                const coverPreset = COVER_OPTIONS.find((c) => c.key === pl.cover_url) || COVER_OPTIONS[0];
                return (
                  <Link key={pl.id} to={`/twin-playlists/${pl.id}`} className="surface-card interactive" style={{ padding: 16, display: "block" }}>
                    <div className="playlist-card-cover" style={{ background: coverPreset.bg }}>
                      {pl.preview_posters?.length > 0 ? (
                        [0, 1, 2, 3].map((idx) => {
                          const p = pl.preview_posters[idx];
                          return p ? (
                            <PosterArt key={idx} movie={{ title: p.title, poster_url: p.poster_url, accent_color: p.accent_color, genres: [] }} />
                          ) : (
                            <div key={idx} style={{ background: "rgba(0,0,0,0.22)" }} />
                          );
                        })
                      ) : null}
                      <div className="playlist-card-cover-overlay">
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 10 }}>
                          <h2 style={{ fontFamily: "var(--font-display)", margin: 0, fontSize: "1.35rem" }}>{pl.name}</h2>
                          {pl.taste && <span className="match-pill">{pl.taste.compatibility_score}% Match</span>}
                        </div>
                      </div>
                    </div>

                    <p style={{ margin: "0 0 14px", color: "var(--text-secondary)", fontSize: "0.88rem" }}>
                      {pl.description || "Shared movie picks & weekend watchlist."}
                    </p>

                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                        <div className="avatar-stack">
                          {pl.members.map((m) => <Avatar key={m.id} user={m} size={30} />)}
                        </div>
                        <small style={{ color: "var(--text-secondary)", fontWeight: 600 }}>
                          {pl.members.map((m) => m.display_name.split(" ")[0]).join(" & ")}
                        </small>
                      </div>
                      <div className="chip-row">
                        <span className="chip">{pl.movie_count} movies</span>
                        {pl.status_counts?.approved_by_both > 0 && (
                          <span className="status-badge status-approved_by_both">
                            {pl.status_counts.approved_by_both} approved
                          </span>
                        )}
                      </div>
                    </div>
                  </Link>
                );
              })}
            </div>
          )}
        </div>
      )}

      {showCreate && (
        <div className="modal-backdrop" onClick={() => setShowCreate(false)}>
          <div className="modal-panel narrow" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <button type="button" className="modal-close-btn" onClick={() => setShowCreate(false)}><X size={18} /></button>
            <h2 style={{ fontFamily: "var(--font-display)", margin: "0 0 6px" }}>Create a Twin Playlist</h2>
            <p style={{ margin: "0 0 18px", color: "var(--text-secondary)", fontSize: "0.88rem" }}>
              Invite an accepted friend to collaborate on a shared movie collection.
            </p>

            {friends.length === 0 ? (
              <div className="empty-state" style={{ padding: 24 }}>
                <Users size={30} />
                <h3>Add a friend first</h3>
                <p>Twin Playlists require an accepted friend.</p>
                <Link to="/friends" className="btn btn-primary btn-sm" onClick={() => setShowCreate(false)}>Go to Friends</Link>
              </div>
            ) : (
              <form onSubmit={handleCreate} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <div className="field">
                  <label htmlFor="pl-name">Playlist Name</label>
                  <input
                    id="pl-name"
                    className="input"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Our Weekend Movies"
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="pl-desc">Description</label>
                  <textarea
                    id="pl-desc"
                    className="textarea"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Sci-fi marathons, cozy comedies, and plot-twist thrillers..."
                  />
                </div>
                <div className="field">
                  <label htmlFor="pl-friend">Invite Accepted Friend</label>
                  <select id="pl-friend" className="select" value={friendId} onChange={(e) => setFriendId(e.target.value)} required>
                    {friends.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.display_name} (@{f.username}) {f.taste ? `— ${f.taste.compatibility_score}% taste match` : ""}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Cover Theme</label>
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                    {COVER_OPTIONS.map((c) => (
                      <button
                        type="button"
                        key={c.key}
                        onClick={() => setCoverUrl(c.key)}
                        style={{
                          padding: "10px 12px",
                          borderRadius: 8,
                          background: c.bg,
                          border: `2px solid ${coverUrl === c.key ? "#fff" : "transparent"}`,
                          fontWeight: 700,
                          fontSize: "0.82rem",
                          textAlign: "left",
                        }}
                      >
                        {c.label}
                      </button>
                    ))}
                  </div>
                </div>
                <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 6 }}>
                  <button type="button" className="btn btn-secondary" onClick={() => setShowCreate(false)}>Cancel</button>
                  <button type="submit" className="btn btn-primary" disabled={creating || !name.trim()}>
                    {creating ? "Creating..." : "Create Twin Playlist"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
