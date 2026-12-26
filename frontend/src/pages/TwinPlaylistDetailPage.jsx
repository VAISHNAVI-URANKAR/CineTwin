import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  ArrowLeft,
  Check,
  CheckCircle2,
  Heart,
  MessageSquare,
  Plus,
  Send,
  Trash2,
  UserPlus,
  X,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { apiRequest, formatLocalTime } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import Avatar from "../components/Avatar";
import PosterArt from "../components/PosterArt";
import MovieModal from "../components/MovieModal";

const COVER_BG = {
  "gradient:crimson": "linear-gradient(135deg, rgba(229,9,20,0.42) 0%, rgba(28,28,34,0.95) 68%)",
  "gradient:ocean": "linear-gradient(135deg, rgba(14,165,233,0.42) 0%, rgba(28,28,34,0.95) 68%)",
  "gradient:gold": "linear-gradient(135deg, rgba(245,158,11,0.42) 0%, rgba(28,28,34,0.95) 68%)",
  "gradient:emerald": "linear-gradient(135deg, rgba(16,185,129,0.42) 0%, rgba(28,28,34,0.95) 68%)",
};

const STATUS_LABELS = {
  suggested: "Suggested",
  approved_by_both: "Approved by both",
  watching: "Watching",
  watched: "Watched",
};

export default function TwinPlaylistDetailPage() {
  const { playlistId } = useParams();
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [playlist, setPlaylist] = useState(null);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("all");
  const [commentDrafts, setCommentDrafts] = useState({});
  const [activeMovie, setActiveMovie] = useState(null);

  const [showAddMovie, setShowAddMovie] = useState(false);
  const [catalog, setCatalog] = useState([]);
  const [catalogSearch, setCatalogSearch] = useState("");
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [friends, setFriends] = useState([]);
  const [inviteFriendId, setInviteFriendId] = useState("");

  const loadPlaylist = useCallback(async () => {
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}`);
      setPlaylist(data.playlist);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [playlistId, showToast]);

  useEffect(() => {
    loadPlaylist();
  }, [loadPlaylist]);

  const openAddMovie = async () => {
    setShowAddMovie(true);
    try {
      const data = await apiRequest("/api/movies?sort=rating");
      setCatalog(data.movies || []);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleAddMovie = async (movieId) => {
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/movies`, {
        method: "POST",
        body: { movie_id: movieId },
      });
      setPlaylist(data.playlist);
      showToast(data.message);
      setShowAddMovie(false);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleApprove = async (pmid) => {
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/movies/${pmid}/approve`, {
        method: "POST",
      });
      setPlaylist(data.playlist);
      showToast(data.message);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleStatusChange = async (pmid, status) => {
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/movies/${pmid}/status`, {
        method: "PATCH",
        body: { status },
      });
      setPlaylist(data.playlist);
      showToast(data.message);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleToggleLike = async (pmid) => {
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/movies/${pmid}/like`, {
        method: "POST",
      });
      setPlaylist(data.playlist);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleComment = async (e, pmid) => {
    e.preventDefault();
    const content = (commentDrafts[pmid] || "").trim();
    if (!content) return;
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/movies/${pmid}/comments`, {
        method: "POST",
        body: { content },
      });
      setPlaylist(data.playlist);
      setCommentDrafts((prev) => ({ ...prev, [pmid]: "" }));
      showToast("Comment posted!");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleDeleteComment = async (pmid, commentId) => {
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/movies/${pmid}/comments/${commentId}`, {
        method: "DELETE",
      });
      setPlaylist(data.playlist);
      showToast("Comment deleted.", "info");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const openInviteModal = async () => {
    setShowInviteModal(true);
    try {
      const data = await apiRequest("/api/social/friends");
      const list = data.friends || [];
      setFriends(list);
      if (list.length > 0) setInviteFriendId(String(list[0].id));
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleInviteFriend = async (e) => {
    e.preventDefault();
    if (!inviteFriendId) return;
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/invite`, {
        method: "POST",
        body: { friend_id: Number(inviteFriendId) },
      });
      setPlaylist(data.playlist);
      setShowInviteModal(false);
      showToast(data.message);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleRemoveMovie = async (pmid, title) => {
    if (!window.confirm(`Remove "${title}" from this Twin Playlist?`)) return;
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/movies/${pmid}`, {
        method: "DELETE",
      });
      setPlaylist(data.playlist);
      showToast(data.message, "info");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleRespondInvite = async (action) => {
    try {
      const data = await apiRequest(`/api/playlists/${playlistId}/respond`, {
        method: "POST",
        body: { action },
      });
      if (action === "decline") {
        showToast("Invitation declined.", "info");
        navigate("/twin-playlists");
      } else {
        setPlaylist(data.playlist);
        showToast("Joined Twin Playlist!");
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleDeletePlaylist = async () => {
    if (!window.confirm(`Delete "${playlist.name}" permanently?`)) return;
    try {
      await apiRequest(`/api/playlists/${playlistId}`, { method: "DELETE" });
      showToast("Twin Playlist deleted.", "info");
      navigate("/twin-playlists");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (loading) return <div className="spinner-center" style={{ minHeight: "70vh" }}><div className="spinner" /></div>;
  if (!playlist) return <div className="page-container"><div className="empty-state"><h3>Twin Playlist not found</h3><Link to="/twin-playlists" className="btn btn-primary btn-sm">Back to Twin Playlists</Link></div></div>;

  const visibleMovies = (playlist.movies || []).filter((item) =>
    statusFilter === "all" ? true : item.status === statusFilter
  );
  const existingMovieIds = new Set((playlist.movies || []).map((i) => i.movie?.id));
  const filteredCatalog = catalog.filter(
    (m) =>
      !existingMovieIds.has(m.id) &&
      m.title.toLowerCase().includes(catalogSearch.trim().toLowerCase())
  );
  const isInvited = playlist.my_status === "invited";
  const isOwner = playlist.my_role === "owner";

  return (
    <div className="page-container">
      <Link to="/twin-playlists" className="btn btn-ghost btn-sm" style={{ marginBottom: 14 }}>
        <ArrowLeft size={15} /> All Twin Playlists
      </Link>

      {/* Hero Header */}
      <div className="playlist-hero" style={{ background: COVER_BG[playlist.cover_url] || COVER_BG["gradient:crimson"] }}>
        <div style={{ flex: 1, minWidth: 260 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10, flexWrap: "wrap" }}>
            <span className="hero-kicker" style={{ margin: 0 }}>Twin Playlist</span>
            {playlist.taste && (
              <span className="match-pill">
                {playlist.taste.compatibility_score}% Shared Taste
                {playlist.taste.shared_genres?.length > 0 ? ` • ${playlist.taste.shared_genres.join(", ")}` : ""}
              </span>
            )}
          </div>
          <h1 className="page-title" style={{ marginBottom: 8 }}>{playlist.name}</h1>
          <p style={{ margin: "0 0 18px", color: "#e0e0e8", maxWidth: 620 }}>
            {playlist.description || "Shared movie picks curated together."}
          </p>

          <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
            <div className="avatar-stack">
              {playlist.members.map((m) => <Avatar key={m.id} user={m} size={36} />)}
            </div>
            <div style={{ fontSize: "0.88rem" }}>
              <strong>{playlist.members.map((m) => m.display_name).join(" & ")}</strong>
              <div style={{ color: "var(--text-muted)", fontSize: "0.78rem" }}>
                Created {playlist.created_at?.slice(0, 10)} • {playlist.movie_count} movie{playlist.movie_count === 1 ? "" : "s"}
              </div>
            </div>
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          {isInvited ? (
            <>
              <button type="button" className="btn btn-primary" onClick={() => handleRespondInvite("accept")}>
                <Check size={16} /> Accept Invite
              </button>
              <button type="button" className="btn btn-secondary" onClick={() => handleRespondInvite("decline")}>
                Decline
              </button>
            </>
          ) : (
            <>
              {isOwner && playlist.members.length < 2 && (
                <button type="button" className="btn btn-secondary" onClick={openInviteModal}>
                  <UserPlus size={16} /> Invite Friend
                </button>
              )}
              <button type="button" className="btn btn-primary" onClick={openAddMovie}>
                <Plus size={16} /> Add Movie
              </button>
              {isOwner && (
                <button type="button" className="btn btn-danger" onClick={handleDeletePlaylist} title="Delete playlist">
                  <Trash2 size={16} />
                </button>
              )}
            </>
          )}
        </div>
      </div>

      {/* Status Filter Pills */}
      <div className="tabs-bar">
        {[
          { key: "all", label: "All Movies", count: playlist.movie_count },
          { key: "suggested", label: "Suggested", count: playlist.status_counts?.suggested || 0 },
          { key: "approved_by_both", label: "Approved by both", count: playlist.status_counts?.approved_by_both || 0 },
          { key: "watching", label: "Watching", count: playlist.status_counts?.watching || 0 },
          { key: "watched", label: "Watched", count: playlist.status_counts?.watched || 0 },
        ].map((t) => (
          <button
            key={t.key}
            type="button"
            className={`tab-btn ${statusFilter === t.key ? "active" : ""}`}
            onClick={() => setStatusFilter(t.key)}
          >
            {t.label} <span className="tab-count">{t.count}</span>
          </button>
        ))}
      </div>

      <div className="playlist-layout">
        {/* Movie Items */}
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          {visibleMovies.length === 0 ? (
            <div className="empty-state">
              <Plus size={34} />
              <h3>No movies in this view</h3>
              <p>Add a movie suggestion so both of you can vote, comment, and watch together!</p>
              {!isInvited && (
                <button type="button" className="btn btn-primary btn-sm" onClick={openAddMovie}>
                  Add Movie
                </button>
              )}
            </div>
          ) : (
            visibleMovies.map((item) => (
              <div key={item.id} className="playlist-movie-item">
                <button
                  type="button"
                  onClick={() => setActiveMovie(item.movie)}
                  style={{ padding: 0, border: "1px solid var(--border-subtle)", borderRadius: 10, overflow: "hidden", background: "#111", height: "fit-content" }}
                >
                  <div style={{ aspectRatio: "2/3" }}>
                    <PosterArt movie={item.movie} />
                  </div>
                </button>

                <div style={{ display: "flex", flexDirection: "column", gap: 10, minWidth: 0 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10, flexWrap: "wrap" }}>
                    <div>
                      <button
                        type="button"
                        onClick={() => setActiveMovie(item.movie)}
                        style={{ background: "none", border: "none", padding: 0, fontWeight: 800, fontSize: "1.18rem", textAlign: "left" }}
                      >
                        {item.movie?.title}
                      </button>
                      <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: 2 }}>
                        {item.movie?.release_year} • {item.movie?.genres?.slice(0, 2).join(", ")} • ★ {item.movie?.rating?.toFixed(1)}
                      </div>
                    </div>

                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <span className={`status-badge status-${item.status}`}>
                        {STATUS_LABELS[item.status] || item.status}
                      </span>
                      {item.can_remove && (
                        <button
                          type="button"
                          className="icon-btn"
                          style={{ width: 30, height: 30 }}
                          title="Remove movie"
                          onClick={() => handleRemoveMovie(item.id, item.movie?.title)}
                        >
                          <Trash2 size={14} />
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Who added & approvals */}
                  <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", fontSize: "0.82rem", color: "var(--text-secondary)" }}>
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                      <Avatar user={item.added_by} size={22} />
                      Added by <strong>{item.added_by.display_name}</strong>
                    </span>
                    <span style={{ color: "var(--text-muted)" }}>
                      • Approved by {item.approvals.length}/{Math.min(2, playlist.members.length)}
                    </span>
                  </div>

                  {/* Controls */}
                  {!isInvited && (
                    <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
                      <button
                        type="button"
                        className={`btn btn-sm ${item.liked_by_me ? "btn-primary" : "btn-secondary"}`}
                        onClick={() => handleToggleLike(item.id)}
                      >
                        <Heart size={14} fill={item.liked_by_me ? "currentColor" : "none"} />
                        {item.like_count}
                      </button>

                      {!item.approved_by_me && item.status === "suggested" && (
                        <button
                          type="button"
                          className="btn btn-success btn-sm"
                          onClick={() => handleApprove(item.id)}
                        >
                          <CheckCircle2 size={14} /> Approve Together
                        </button>
                      )}

                      <select
                        className="select"
                        aria-label="Change status"
                        style={{ width: 190, padding: "5px 10px", fontSize: "0.82rem" }}
                        value={item.status}
                        onChange={(e) => handleStatusChange(item.id, e.target.value)}
                      >
                        <option value="suggested">Suggested</option>
                        <option
                          value="approved_by_both"
                          disabled={item.status !== "approved_by_both" && item.approvals.length < 2}
                        >
                          Approved by both{item.approvals.length < 2 ? " (needs both)" : ""}
                        </option>
                        <option value="watching">Watching</option>
                        <option value="watched">Watched</option>
                      </select>
                    </div>
                  )}

                  {/* Comments Thread */}
                  <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 10, marginTop: 4 }}>
                    <div style={{ fontSize: "0.8rem", fontWeight: 600, color: "var(--text-muted)", display: "flex", alignItems: "center", gap: 6 }}>
                      <MessageSquare size={13} /> Comments ({item.comments.length})
                    </div>
                    {item.comments.length > 0 && (
                      <div className="comment-list">
                        {item.comments.map((c) => (
                          <div key={c.id} className="comment-bubble">
                            <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 3 }}>
                              <Avatar user={c.user} size={18} />
                              <strong style={{ fontSize: "0.8rem" }}>{c.user.display_name}</strong>
                              <small style={{ color: "var(--text-muted)", fontSize: "0.72rem" }}>
                                {formatLocalTime(c.created_at)}
                              </small>
                              {c.can_delete && (
                                <button
                                  type="button"
                                  className="icon-btn"
                                  style={{ marginLeft: "auto", width: 22, height: 22 }}
                                  title="Delete comment"
                                  aria-label="Delete comment"
                                  onClick={() => handleDeleteComment(item.id, c.id)}
                                >
                                  <Trash2 size={12} />
                                </button>
                              )}
                            </div>
                            <div style={{ color: "#e5e5ec" }}>{c.content}</div>
                          </div>
                        ))}
                      </div>
                    )}

                    {!isInvited && (
                      <form onSubmit={(e) => handleComment(e, item.id)} style={{ display: "flex", gap: 8, marginTop: 10 }}>
                        <input
                          className="input"
                          style={{ padding: "7px 11px", fontSize: "0.84rem" }}
                          placeholder={`Comment as ${user?.display_name?.split(" ")[0]}...`}
                          value={commentDrafts[item.id] || ""}
                          onChange={(e) => setCommentDrafts((prev) => ({ ...prev, [item.id]: e.target.value }))}
                        />
                        <button type="submit" className="btn btn-secondary btn-sm">
                          <Send size={13} />
                        </button>
                      </form>
                    )}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Activity Timeline Sidebar */}
        <aside className="surface-card">
          <h3 style={{ fontFamily: "var(--font-display)", margin: "0 0 12px", fontSize: "1.1rem", display: "flex", alignItems: "center", gap: 8 }}>
            <Activity size={17} color="var(--accent)" /> Playlist Activity
          </h3>
          {playlist.activity?.length === 0 ? (
            <p style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>No activity yet.</p>
          ) : (
            <div>
              {playlist.activity.map((act) => (
                <div key={act.id} className="activity-item">
                  {act.user && <Avatar user={act.user} size={26} />}
                  <div>
                    <div style={{ color: "#e2e2ea" }}>{act.summary}</div>
                    <small style={{ color: "var(--text-muted)", fontSize: "0.73rem" }}>
                      {formatLocalTime(act.created_at)}
                    </small>
                  </div>
                </div>
              ))}
            </div>
          )}
        </aside>
      </div>

      {/* Add Movie Modal */}
      {showAddMovie && (
        <div className="modal-backdrop" onClick={() => setShowAddMovie(false)}>
          <div className="modal-panel narrow" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <button type="button" className="modal-close-btn" onClick={() => setShowAddMovie(false)}><X size={18} /></button>
            <h2 style={{ fontFamily: "var(--font-display)", margin: "0 0 12px" }}>Add Movie to Playlist</h2>
            <input
              className="input"
              placeholder="Search catalog..."
              value={catalogSearch}
              onChange={(e) => setCatalogSearch(e.target.value)}
              style={{ marginBottom: 14 }}
            />
            <div style={{ display: "flex", flexDirection: "column", gap: 8, maxHeight: 360, overflowY: "auto" }}>
              {filteredCatalog.map((m) => (
                <div
                  key={m.id}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 12,
                    padding: "8px 10px",
                    background: "#121216",
                    border: "1px solid var(--border-subtle)",
                    borderRadius: 10,
                  }}
                >
                  <div style={{ width: 38, height: 56, borderRadius: 6, overflow: "hidden", flexShrink: 0 }}>
                    <PosterArt movie={m} />
                  </div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <strong style={{ display: "block", fontSize: "0.9rem", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{m.title}</strong>
                    <small style={{ color: "var(--text-muted)" }}>{m.release_year} • ★ {m.rating.toFixed(1)}</small>
                  </div>
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => handleAddMovie(m.id)}>
                    <Plus size={14} /> Add
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {showInviteModal && (
        <div className="modal-backdrop" onClick={() => setShowInviteModal(false)}>
          <div className="modal-panel narrow" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <button type="button" className="modal-close-btn" onClick={() => setShowInviteModal(false)}><X size={18} /></button>
            <h2 style={{ fontFamily: "var(--font-display)", margin: "0 0 8px" }}>Invite a Friend</h2>
            <p style={{ margin: "0 0 16px", color: "var(--text-secondary)", fontSize: "0.88rem" }}>
              Choose an accepted friend to collaborate on <strong>{playlist.name}</strong>.
            </p>
            {friends.length === 0 ? (
              <p style={{ color: "var(--text-muted)" }}>No accepted friends available to invite yet.</p>
            ) : (
              <form onSubmit={handleInviteFriend} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <div className="field">
                  <label htmlFor="invite-friend-sel">Friend</label>
                  <select
                    id="invite-friend-sel"
                    className="select"
                    value={inviteFriendId}
                    onChange={(e) => setInviteFriendId(e.target.value)}
                    required
                  >
                    {friends.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.display_name} (@{f.username})
                      </option>
                    ))}
                  </select>
                </div>
                <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
                  <button type="button" className="btn btn-secondary" onClick={() => setShowInviteModal(false)}>Cancel</button>
                  <button type="submit" className="btn btn-primary">Send Invite</button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {activeMovie && (
        <MovieModal
          movie={activeMovie}
          onClose={() => setActiveMovie(null)}
          onSelectMovie={setActiveMovie}
        />
      )}
    </div>
  );
}
