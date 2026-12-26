import React from "react";
import { Bookmark, Check, Info, Play, Sparkles, Star } from "lucide-react";
import PosterArt from "./PosterArt";

export default function HeroBanner({ movie, onOpenMovie, onToggleWatchlist }) {
  if (!movie) return null;

  return (
    <section className="hero-banner">
      <div className="hero-bg">
        <PosterArt movie={movie} variant="backdrop" />
      </div>
      <div className="hero-scrim" />

      <div className="hero-content">
        <div className="hero-kicker">
          <Sparkles size={13} /> Featured on CineTwin
        </div>
        <h1 className="hero-title">{movie.title}</h1>

        <div className="hero-meta">
          <span className="rating-pill">
            <Star size={13} fill="currentColor" /> {movie.rating.toFixed(1)}
          </span>
          <span>{movie.release_year}</span>
          {movie.runtime_minutes > 0 && <span>{movie.runtime_minutes} min</span>}
          <span>{movie.language}</span>
          {movie.genres?.slice(0, 3).map((g) => (
            <span key={g} className="chip" style={{ padding: "2px 9px", fontSize: "0.74rem" }}>
              {g}
            </span>
          ))}
        </div>

        <p className="hero-overview">{movie.overview}</p>

        <div className="hero-actions">
          <button
            type="button"
            className="btn btn-light btn-lg"
            onClick={() => onOpenMovie(movie, { autoplayTrailer: true })}
          >
            <Play size={18} fill="currentColor" /> Watch Trailer
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-lg"
            onClick={() => onOpenMovie(movie)}
          >
            <Info size={18} /> More Details
          </button>
          <button
            type="button"
            className={`btn btn-lg ${movie.in_watchlist ? "btn-success" : "btn-secondary"}`}
            onClick={() => onToggleWatchlist(movie)}
          >
            {movie.in_watchlist ? <Check size={18} /> : <Bookmark size={18} />}
            {movie.in_watchlist ? "In Watchlist" : "Watchlist"}
          </button>
        </div>
      </div>
    </section>
  );
}
