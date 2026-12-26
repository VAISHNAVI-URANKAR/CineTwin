import React, { useCallback, useEffect, useState } from "react";
import { Bookmark, Eye, Star } from "lucide-react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";
import MovieCard from "../components/MovieCard";
import MovieModal from "../components/MovieModal";

export default function WatchlistPage() {
  const { showToast } = useToast();
  const [tab, setTab] = useState("watchlist");
  const [watchlist, setWatchlist] = useState([]);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeMovie, setActiveMovie] = useState(null);

  const loadData = useCallback(async () => {
    try {
      const [wl, wh] = await Promise.all([
        apiRequest("/api/movies/watchlist"),
        apiRequest("/api/movies/history"),
      ]);
      setWatchlist(wl.movies || []);
      setHistory(wh.movies || []);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleToggleWatchlist = async (movie) => {
    try {
      if (movie.in_watchlist) {
        await apiRequest(`/api/movies/${movie.id}/watchlist`, { method: "DELETE" });
        showToast(`Removed "${movie.title}" from Watchlist.`, "info");
      } else {
        await apiRequest(`/api/movies/${movie.id}/watchlist`, { method: "POST" });
        showToast(`Added "${movie.title}" to Watchlist!`);
      }
      loadData();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">My Watchlist & History</h1>
          <p className="page-subtitle">
            Movies you plan to watch next and films you've already watched & rated (used to sharpen your recommendations).
          </p>
        </div>
      </div>

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === "watchlist" ? "active" : ""}`} onClick={() => setTab("watchlist")}>
          <Bookmark size={15} /> Watchlist <span className="tab-count">{watchlist.length}</span>
        </button>
        <button type="button" className={`tab-btn ${tab === "history" ? "active" : ""}`} onClick={() => setTab("history")}>
          <Eye size={15} /> Watch History <span className="tab-count">{history.length}</span>
        </button>
      </div>

      {loading ? (
        <div className="spinner-center"><div className="spinner" /></div>
      ) : tab === "watchlist" ? (
        watchlist.length === 0 ? (
          <div className="empty-state">
            <Bookmark size={36} />
            <h3>Your Watchlist is empty</h3>
            <p>Browse movies and click the bookmark icon to save picks for later.</p>
            <Link to="/search" className="btn btn-primary btn-sm">Explore Movies</Link>
          </div>
        ) : (
          <div className="movie-grid">
            {watchlist.map((m) => (
              <MovieCard key={m.id} movie={m} fluid onSelect={setActiveMovie} onToggleWatchlist={handleToggleWatchlist} />
            ))}
          </div>
        )
      ) : history.length === 0 ? (
        <div className="empty-state">
          <Eye size={36} />
          <h3>No watched movies yet</h3>
          <p>Mark movies as watched and give them a 1–10 rating to personalize your recommendations.</p>
          <Link to="/search" className="btn btn-primary btn-sm">Find a Movie</Link>
        </div>
      ) : (
        <div className="movie-grid">
          {history.map((m) => (
            <div key={m.id} style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <MovieCard movie={m} fluid onSelect={setActiveMovie} onToggleWatchlist={handleToggleWatchlist} />
              {m.user_rating && (
                <div style={{ fontSize: "0.78rem", color: "#fbbf24", display: "flex", alignItems: "center", gap: 4, paddingLeft: 4 }}>
                  <Star size={12} fill="currentColor" /> Your rating: <strong>{m.user_rating}/10</strong>
                </div>
              )}
            </div>
          ))}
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
