import React, { useCallback, useEffect, useState } from "react";
import { Bookmark, Check, Eye, Send, Sparkles, X } from "lucide-react";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";
import Avatar from "../components/Avatar";
import PosterArt from "../components/PosterArt";
import MovieCard from "../components/MovieCard";
import MovieModal from "../components/MovieModal";

export default function RecommendationsPage() {
  const { showToast } = useToast();
  const [tab, setTab] = useState("received");
  const [recs, setRecs] = useState({ received: [], sent: [], accepted: [], watched: [] });
  const [aiData, setAiData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeMovie, setActiveMovie] = useState(null);

  // Quick-send recommendation modal state
  const [showSendModal, setShowSendModal] = useState(false);
  const [friends, setFriends] = useState([]);
  const [allMovies, setAllMovies] = useState([]);
  const [formFriend, setFormFriend] = useState("");
  const [formMovie, setFormMovie] = useState("");
  const [formMsg, setFormMsg] = useState("");
  const [sending, setSending] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const [recRes, aiRes] = await Promise.all([
        apiRequest("/api/recommendations"),
        apiRequest("/api/recommendations/ai?limit=12"),
      ]);
      setRecs(recRes);
      setAiData(aiRes);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openSendModal = async () => {
    setShowSendModal(true);
    try {
      const [fr, mv] = await Promise.all([
        apiRequest("/api/social/friends"),
        apiRequest("/api/movies?sort=rating"),
      ]);
      setFriends(fr.friends || []);
      setAllMovies(mv.movies || []);
      if (fr.friends?.length && !formFriend) setFormFriend(String(fr.friends[0].id));
      if (mv.movies?.length && !formMovie) setFormMovie(String(mv.movies[0].id));
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    setSending(true);
    try {
      const data = await apiRequest("/api/recommendations", {
        method: "POST",
        body: {
          receiver_id: Number(formFriend),
          movie_id: Number(formMovie),
          message: formMsg.trim(),
        },
      });
      showToast(data.message);
      setFormMsg("");
      setShowSendModal(false);
      setTab("sent");
      loadData();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSending(false);
    }
  };

  const handleAction = async (recId, action) => {
    try {
      const data = await apiRequest(`/api/recommendations/${recId}`, {
        method: "PATCH",
        body: { action },
      });
      showToast(data.message, action === "dismiss" ? "info" : "success");
      loadData();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const items = recs[tab] || [];

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">Movie Recommendations</h1>
          <p className="page-subtitle">
            Personal movie picks from your friends, plus transparent content-based suggestions tuned to your taste.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openSendModal}>
          <Send size={16} /> Recommend a Movie
        </button>
      </div>

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === "received" ? "active" : ""}`} onClick={() => setTab("received")}>
          Received <span className="tab-count">{recs.received.length}</span>
        </button>
        <button type="button" className={`tab-btn ${tab === "sent" ? "active" : ""}`} onClick={() => setTab("sent")}>
          Sent <span className="tab-count">{recs.sent.length}</span>
        </button>
        <button type="button" className={`tab-btn ${tab === "accepted" ? "active" : ""}`} onClick={() => setTab("accepted")}>
          Accepted <span className="tab-count">{recs.accepted.length}</span>
        </button>
        <button type="button" className={`tab-btn ${tab === "watched" ? "active" : ""}`} onClick={() => setTab("watched")}>
          Watched <span className="tab-count">{recs.watched.length}</span>
        </button>
        <button type="button" className={`tab-btn ${tab === "ai" ? "active" : ""}`} onClick={() => setTab("ai")}>
          <Sparkles size={14} /> AI Taste Picks
        </button>
      </div>

      {loading ? (
        <div className="spinner-center"><div className="spinner" /></div>
      ) : tab === "ai" ? (
        <div>
          <div className="surface-card" style={{ marginBottom: 22, borderLeft: "4px solid var(--accent)" }}>
            <strong style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
              <Sparkles size={16} color="var(--accent)" /> How these recommendations work
            </strong>
            <p style={{ margin: 0, fontSize: "0.88rem", color: "var(--text-secondary)" }}>
              {aiData?.description}
            </p>
          </div>
          <div className="movie-grid">
            {(aiData?.movies || []).map((m) => (
              <MovieCard key={m.id} movie={m} fluid showMatch onSelect={setActiveMovie} />
            ))}
          </div>
        </div>
      ) : items.length === 0 ? (
        <div className="empty-state">
          <Send size={34} />
          <h3>Nothing in {tab} yet</h3>
          <p>Recommend a great movie to a friend, or explore AI Taste Picks!</p>
        </div>
      ) : (
        <div className="cards-grid-2">
          {items.map((r) => (
            <div key={r.id} className="surface-card" style={{ display: "grid", gridTemplateColumns: "96px 1fr", gap: 16 }}>
              <button
                type="button"
                onClick={() => setActiveMovie(r.movie)}
                style={{ padding: 0, border: "1px solid var(--border-subtle)", borderRadius: 10, overflow: "hidden", background: "#111" }}
              >
                <div style={{ aspectRatio: "2/3" }}>
                  <PosterArt movie={r.movie} />
                </div>
              </button>

              <div style={{ display: "flex", flexDirection: "column", gap: 8, minWidth: 0 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "start", gap: 8 }}>
                  <div>
                    <button
                      type="button"
                      onClick={() => setActiveMovie(r.movie)}
                      style={{ background: "none", border: "none", padding: 0, fontWeight: 800, fontSize: "1.08rem", textAlign: "left" }}
                    >
                      {r.movie?.title}
                    </button>
                    <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                      {r.movie?.release_year} • {r.movie?.genres?.slice(0, 2).join(", ")}
                    </div>
                  </div>
                  <span className={`status-badge status-${r.status}`}>{r.status}</span>
                </div>

                <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: "0.82rem", color: "var(--text-secondary)" }}>
                  <Avatar user={tab === "sent" ? r.receiver : r.sender} size={24} />
                  {tab === "sent" ? (
                    <span>Sent to <strong>{r.receiver?.display_name}</strong></span>
                  ) : (
                    <span>From <strong>{r.sender?.display_name}</strong></span>
                  )}
                </div>

                {r.message && (
                  <blockquote
                    style={{
                      margin: "4px 0",
                      padding: "8px 12px",
                      background: "#121216",
                      borderLeft: "3px solid var(--accent)",
                      borderRadius: "0 8px 8px 0",
                      fontSize: "0.86rem",
                      color: "#e6e6ed",
                    }}
                  >
                    "{r.message}"
                  </blockquote>
                )}

                {tab === "received" && (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: "auto" }}>
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => handleAction(r.id, "save")}>
                      <Bookmark size={13} /> Save & Accept
                    </button>
                    <button type="button" className="btn btn-success btn-sm" onClick={() => handleAction(r.id, "accept")}>
                      <Check size={13} /> Accept
                    </button>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleAction(r.id, "dismiss")}>
                      <X size={13} /> Dismiss
                    </button>
                  </div>
                )}

                {tab === "accepted" && (
                  <div style={{ display: "flex", gap: 8, marginTop: "auto" }}>
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => handleAction(r.id, "watched")}>
                      <Eye size={13} /> Mark Watched
                    </button>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => setActiveMovie(r.movie)}>
                      View Details
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {showSendModal && (
        <div className="modal-backdrop" onClick={() => setShowSendModal(false)}>
          <div className="modal-panel narrow" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <button type="button" className="modal-close-btn" onClick={() => setShowSendModal(false)}><X size={18} /></button>
            <h2 style={{ fontFamily: "var(--font-display)", margin: "0 0 6px" }}>Send a Recommendation</h2>
            <p style={{ color: "var(--text-secondary)", fontSize: "0.88rem", margin: "0 0 18px" }}>
              Pick a friend, select a movie, and write a personal message.
            </p>
            <form onSubmit={handleSend} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div className="field">
                <label>Friend</label>
                <select className="select" value={formFriend} onChange={(e) => setFormFriend(e.target.value)} required>
                  {friends.map((f) => (
                    <option key={f.id} value={f.id}>{f.display_name} (@{f.username})</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Movie</label>
                <select className="select" value={formMovie} onChange={(e) => setFormMovie(e.target.value)} required>
                  {allMovies.map((m) => (
                    <option key={m.id} value={m.id}>{m.title} ({m.release_year}) — {m.rating}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Personal Message</label>
                <textarea
                  className="textarea"
                  value={formMsg}
                  onChange={(e) => setFormMsg(e.target.value)}
                  placeholder="Hey! I think you'll love this movie. The storyline is amazing!"
                />
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowSendModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={sending || !friends.length}>
                  <Send size={14} /> {sending ? "Sending..." : "Send"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {activeMovie && (
        <MovieModal
          movie={activeMovie}
          onClose={() => setActiveMovie(null)}
          onMovieUpdated={() => loadData()}
          onSelectMovie={setActiveMovie}
        />
      )}
    </div>
  );
}
