import React, { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";
import HeroBanner from "../components/HeroBanner";
import MovieRow from "../components/MovieRow";
import MovieModal from "../components/MovieModal";

export default function HomePage() {
  const { showToast } = useToast();
  const [feed, setFeed] = useState(null);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [activeMovie, setActiveMovie] = useState(null);
  const [autoplay, setAutoplay] = useState(false);

  const loadFeed = useCallback(async () => {
    try {
      const data = await apiRequest("/api/movies/home");
      setFeed(data);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  const patchMovieInFeed = (movieId, updates) => {
    setFeed((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        featured:
          prev.featured?.id === movieId ? { ...prev.featured, ...updates } : prev.featured,
        rows: prev.rows.map((row) => ({
          ...row,
          movies: row.movies.map((m) => (m.id === movieId ? { ...m, ...updates } : m)),
        })),
      };
    });
  };

  const handleToggleWatchlist = async (movie) => {
    try {
      if (movie.in_watchlist) {
        await apiRequest(`/api/movies/${movie.id}/watchlist`, { method: "DELETE" });
        patchMovieInFeed(movie.id, { in_watchlist: false });
        showToast(`Removed "${movie.title}" from Watchlist.`, "info");
      } else {
        await apiRequest(`/api/movies/${movie.id}/watchlist`, { method: "POST" });
        patchMovieInFeed(movie.id, { in_watchlist: true });
        showToast(`Added "${movie.title}" to Watchlist!`);
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleSyncTmdb = async () => {
    setSyncing(true);
    try {
      const res = await apiRequest("/api/movies/tmdb/sync", { method: "POST" });
      showToast(res.message, res.source === "tmdb" ? "success" : "info");
      if (res.synced > 0) await loadFeed();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSyncing(false);
    }
  };

  if (loading) {
    return (
      <div className="spinner-center" style={{ minHeight: "80vh" }}>
        <div className="spinner" aria-label="Loading movies" />
      </div>
    );
  }

  return (
    <div>
      <HeroBanner
        movie={feed?.featured}
        onOpenMovie={(m, opts) => {
          setAutoplay(Boolean(opts?.autoplayTrailer));
          setActiveMovie(m);
        }}
        onToggleWatchlist={handleToggleWatchlist}
      />

      <div className="rows-stack">
        {feed?.rows?.map((row) => (
          <MovieRow
            key={row.id}
            title={row.title}
            subtitle={row.subtitle}
            movies={row.movies}
            showMatch={row.id === "recommended"}
            onSelectMovie={(m) => {
              setAutoplay(false);
              setActiveMovie(m);
            }}
            onToggleWatchlist={handleToggleWatchlist}
          />
        ))}

        <div style={{ padding: "8px clamp(18px, 4vw, 48px) 0", display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
          <small style={{ color: "var(--text-muted)" }}>
            Catalog source:{" "}
            {feed?.tmdb_configured
              ? "TMDB API connected (backend proxy)"
              : "Curated local catalog (set TMDB_API_KEY in .env to sync live TMDB posters & trending picks)"}
          </small>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={syncing}
            onClick={handleSyncTmdb}
          >
            <RefreshCw size={14} /> {syncing ? "Syncing..." : "Sync Trending (TMDB)"}
          </button>
        </div>
      </div>

      {activeMovie && (
        <MovieModal
          movie={activeMovie}
          autoplayTrailer={autoplay}
          onClose={() => setActiveMovie(null)}
          onMovieUpdated={(updated) => patchMovieInFeed(updated.id, updated)}
          onSelectMovie={(m) => {
            setAutoplay(false);
            setActiveMovie(m);
          }}
        />
      )}
    </div>
  );
}
