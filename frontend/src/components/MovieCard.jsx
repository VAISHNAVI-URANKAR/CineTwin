import React from "react";
import { Bookmark, Check, Star } from "lucide-react";
import PosterArt from "./PosterArt";

export default function MovieCard({
  movie,
  onSelect,
  onToggleWatchlist,
  fluid = false,
  showMatch = false,
}) {
  if (!movie) return null;

  return (
    <article
      className={`movie-card ${fluid ? "fluid" : ""}`}
      onClick={() => onSelect?.(movie)}
      tabIndex={0}
      role="button"
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onSelect?.(movie);
        }
      }}
      aria-label={`View details for ${movie.title}`}
    >
      <div className="movie-poster-wrap">
        <PosterArt movie={movie} />
        <div className="poster-overlay-top">
          <span className="poster-rating">
            <Star size={11} fill="currentColor" /> {movie.rating?.toFixed(1)}
          </span>
          {onToggleWatchlist && (
            <button
              type="button"
              className={`poster-quick-wl ${movie.in_watchlist ? "active" : ""}`}
              title={movie.in_watchlist ? "Remove from Watchlist" : "Add to Watchlist"}
              aria-label={movie.in_watchlist ? "Remove from Watchlist" : "Add to Watchlist"}
              onClick={(e) => {
                e.stopPropagation();
                onToggleWatchlist(movie);
              }}
            >
              {movie.in_watchlist ? <Check size={14} /> : <Bookmark size={14} />}
            </button>
          )}
        </div>
      </div>

      <div className="movie-card-body">
        <h3 className="movie-card-title" title={movie.title}>
          {movie.title}
        </h3>
        <div className="movie-card-meta">
          <span>
            {movie.release_year} • {movie.genres?.[0] || "Movie"}
          </span>
          {showMatch && movie.match_score ? (
            <span className="match-pill" style={{ padding: "1px 6px", fontSize: "0.7rem" }}>
              {movie.match_score}%
            </span>
          ) : (
            <span>{movie.language}</span>
          )}
        </div>
        {showMatch && movie.match_reasons?.[0] && (
          <div className="movie-card-reason" title={movie.match_reasons.join(" • ")}>
            {movie.match_reasons[0]}
          </div>
        )}
      </div>
    </article>
  );
}
