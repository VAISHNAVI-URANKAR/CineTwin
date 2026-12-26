import React, { useEffect, useState } from "react";
import {
  Bookmark,
  Check,
  Clock,
  Eye,
  Film,
  Globe,
  ListPlus,
  Play,
  Send,
  Star,
  X,
} from "lucide-react";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";
import PosterArt from "./PosterArt";
import RecommendModal from "./RecommendModal";
import AddToPlaylistModal from "./AddToPlaylistModal";

export default function MovieModal({
  movie: initialMovie,
  autoplayTrailer = false,
  onClose,
  onMovieUpdated,
  onSelectMovie,
}) {
  const { showToast } = useToast();
  const [movie, setMovie] = useState(initialMovie);
  const [showTrailer, setShowTrailer] = useState(autoplayTrailer);
  const [showRecModal, setShowRecModal] = useState(false);
  const [showPlaylistModal, setShowPlaylistModal] = useState(false);
  const [ratingInput, setRatingInput] = useState(initialMovie?.user_rating || "");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setMovie(initialMovie);
    setShowTrailer(autoplayTrailer);
    setRatingInput(initialMovie?.user_rating || "");
    if (!initialMovie?.id) return;
    apiRequest(`/api/movies/${initialMovie.id}`)
      .then((data) => {
        setMovie(data.movie);
        setRatingInput(data.movie?.user_rating || "");
      })
      .catch(() => {});
  }, [initialMovie, autoplayTrailer]);

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape" && !showRecModal && !showPlaylistModal) onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose, showRecModal, showPlaylistModal]);

  if (!movie) return null;

  const toggleWatchlist = async () => {
    setBusy(true);
    try {
      if (movie.in_watchlist) {
        await apiRequest(`/api/movies/${movie.id}/watchlist`, { method: "DELETE" });
        const updated = { ...movie, in_watchlist: false };
        setMovie(updated);
        onMovieUpdated?.(updated);
        showToast("Removed from your Watchlist.", "info");
      } else {
        await apiRequest(`/api/movies/${movie.id}/watchlist`, { method: "POST" });
        const updated = { ...movie, in_watchlist: true };
        setMovie(updated);
        onMovieUpdated?.(updated);
        showToast("Added to your Watchlist!");
      }
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleMarkWatched = async (customRating = ratingInput) => {
    setBusy(true);
    try {
      const payload =
        customRating !== "" && customRating !== null ? { user_rating: Number(customRating) } : {};
      const data = await apiRequest(`/api/movies/${movie.id}/watched`, {
        method: "POST",
        body: payload,
      });
      const updated = {
        ...movie,
        is_watched: true,
        user_rating: data.user_rating,
      };
      setMovie(updated);
      onMovieUpdated?.(updated);
      showToast(
        data.user_rating ? `Marked watched & rated ${data.user_rating}/10!` : "Marked as watched!"
      );
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleUnmarkWatched = async () => {
    setBusy(true);
    try {
      await apiRequest(`/api/movies/${movie.id}/watched`, { method: "DELETE" });
      const updated = { ...movie, is_watched: false, user_rating: null };
      setMovie(updated);
      setRatingInput("");
      onMovieUpdated?.(updated);
      showToast("Removed from Watch History.", "info");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="modal-backdrop" onClick={onClose}>
        <div
          className="modal-panel"
          onClick={(e) => e.stopPropagation()}
          role="dialog"
          aria-modal="true"
          aria-label={movie.title}
        >
          <button type="button" className="modal-close-btn" onClick={onClose} aria-label="Close">
            <X size={18} />
          </button>

          <div className="movie-modal-hero">
            <div className="hero-bg">
              <PosterArt movie={movie} variant="backdrop" />
            </div>
            <div
              className="hero-scrim"
              style={{
                background:
                  "linear-gradient(0deg, #18181b 0%, rgba(24,24,27,0.55) 55%, rgba(24,24,27,0.3) 100%)",
              }}
            />
            <div className="hero-content" style={{ maxWidth: "100%" }}>
              <h2
                style={{
                  fontFamily: "var(--font-display)",
                  fontSize: "clamp(1.7rem, 3.6vw, 2.7rem)",
                  margin: "0 0 10px",
                  lineHeight: 1.08,
                }}
              >
                {movie.title}
              </h2>
              <div className="hero-meta" style={{ marginBottom: 0 }}>
                <span className="rating-pill">
                  <Star size={13} fill="currentColor" /> {movie.rating?.toFixed(1)} / 10
                </span>
                <span>{movie.release_year}</span>
                {movie.runtime_minutes > 0 && (
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                    <Clock size={14} /> {movie.runtime_minutes} min
                  </span>
                )}
                <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                  <Globe size={14} /> {movie.language}
                </span>
                {movie.match_score && (
                  <span className="match-pill">{movie.match_score}% Taste Match</span>
                )}
              </div>
            </div>
          </div>

          <div className="movie-modal-body">
            {/* Action Buttons */}
            <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
              <button
                type="button"
                className={`btn ${movie.in_watchlist ? "btn-success" : "btn-primary"}`}
                disabled={busy}
                onClick={toggleWatchlist}
              >
                {movie.in_watchlist ? <Check size={16} /> : <Bookmark size={16} />}
                {movie.in_watchlist ? "In Watchlist" : "Add to Watchlist"}
              </button>

              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setShowRecModal(true)}
              >
                <Send size={16} /> Recommend to Friend
              </button>

              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setShowPlaylistModal(true)}
              >
                <ListPlus size={16} /> Add to Twin Playlist
              </button>

              {movie.is_watched ? (
                <button
                  type="button"
                  className="btn btn-success"
                  disabled={busy}
                  onClick={handleUnmarkWatched}
                  title="Click to remove from watch history"
                >
                  <Eye size={16} /> Watched
                </button>
              ) : (
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={busy}
                  onClick={() => handleMarkWatched()}
                >
                  <Eye size={16} /> Mark as Watched
                </button>
              )}

              {movie.trailer_key && (
                <button
                  type="button"
                  className="btn btn-light"
                  onClick={() => setShowTrailer((v) => !v)}
                >
                  <Play size={16} fill="currentColor" /> {showTrailer ? "Hide Trailer" : "Watch Trailer"}
                </button>
              )}
            </div>

            {/* Trailer Embed */}
            {showTrailer && movie.trailer_key && (
              <div>
                <iframe
                  className="trailer-frame"
                  src={`https://www.youtube-nocookie.com/embed/${movie.trailer_key}?rel=0`}
                  title={`${movie.title} Official Trailer`}
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                  allowFullScreen
                />
                <small style={{ color: "var(--text-muted)", display: "block", marginTop: 6 }}>
                  Official trailer embedded from YouTube (no unauthorized streaming).
                </small>
              </div>
            )}

            {/* Poster + Description + Metadata */}
            <div className="movie-modal-grid">
              <div style={{ borderRadius: 12, overflow: "hidden", border: "1px solid var(--border-subtle)" }}>
                <PosterArt movie={movie} />
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <p style={{ margin: 0, color: "#e5e5ec", fontSize: "0.98rem", lineHeight: 1.65 }}>
                  {movie.overview}
                </p>

                <div className="chip-row">
                  {movie.genres?.map((g) => (
                    <span key={g} className="chip">
                      {g}
                    </span>
                  ))}
                </div>

                <div style={{ fontSize: "0.88rem", color: "var(--text-secondary)", display: "grid", gap: 6 }}>
                  {movie.director && (
                    <div>
                      <strong style={{ color: "#fff" }}>Director:</strong> {movie.director}
                    </div>
                  )}
                  {movie.cast_members?.length > 0 && (
                    <div>
                      <strong style={{ color: "#fff" }}>Cast:</strong> {movie.cast_members.join(", ")}
                    </div>
                  )}
                  <div>
                    <strong style={{ color: "#fff" }}>Source:</strong>{" "}
                    {movie.tmdb_id ? `TMDB ID #${movie.tmdb_id}` : "CineTwin Catalog"} ({movie.vote_count?.toLocaleString() || 0} votes)
                  </div>
                </div>

                {/* Personal Rating (improves content-based AI picks!) */}
                <div
                  style={{
                    marginTop: 4,
                    padding: "12px 14px",
                    background: "#121216",
                    borderRadius: 10,
                    border: "1px solid var(--border-subtle)",
                    display: "flex",
                    flexWrap: "wrap",
                    alignItems: "center",
                    gap: 12,
                  }}
                >
                  <span style={{ fontSize: "0.85rem", fontWeight: 600 }}>
                    Your rating (tunes recommendations):
                  </span>
                  <select
                    className="select"
                    style={{ width: 110, padding: "6px 10px" }}
                    value={ratingInput}
                    onChange={(e) => setRatingInput(e.target.value)}
                  >
                    <option value="">No rating</option>
                    {[10, 9, 8, 7, 6, 5, 4, 3, 2, 1].map((n) => (
                      <option key={n} value={n}>
                        {n} / 10
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={busy}
                    onClick={() => handleMarkWatched(ratingInput)}
                  >
                    Save Rating
                  </button>
                </div>
              </div>
            </div>

            {/* Similar Movies */}
            {movie.similar_movies?.length > 0 && (
              <div>
                <h3 style={{ margin: "0 0 12px", fontFamily: "var(--font-display)", fontSize: "1.12rem", display: "flex", alignItems: "center", gap: 8 }}>
                  <Film size={16} color="var(--accent)" /> More Like This
                </h3>
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fill, minmax(120px, 1fr))",
                    gap: 12,
                  }}
                >
                  {movie.similar_movies.map((sim) => (
                    <button
                      type="button"
                      key={sim.id}
                      onClick={() => onSelectMovie?.(sim)}
                      style={{
                        border: "1px solid var(--border-subtle)",
                        background: "#121216",
                        borderRadius: 10,
                        overflow: "hidden",
                        padding: 0,
                        textAlign: "left",
                      }}
                    >
                      <div style={{ aspectRatio: "2/3" }}>
                        <PosterArt movie={sim} />
                      </div>
                      <div style={{ padding: "6px 8px", fontSize: "0.76rem", fontWeight: 600, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {sim.title}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {showRecModal && (
        <RecommendModal movie={movie} onClose={() => setShowRecModal(false)} />
      )}
      {showPlaylistModal && (
        <AddToPlaylistModal movie={movie} onClose={() => setShowPlaylistModal(false)} />
      )}
    </>
  );
}
