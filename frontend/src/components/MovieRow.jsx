import React, { useRef } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import MovieCard from "./MovieCard";

export default function MovieRow({
  title,
  subtitle,
  movies,
  onSelectMovie,
  onToggleWatchlist,
  showMatch = false,
}) {
  const scrollerRef = useRef(null);

  if (!movies || movies.length === 0) return null;

  const scrollByDir = (dir) => {
    const el = scrollerRef.current;
    if (!el) return;
    el.scrollBy({ left: dir * Math.max(420, el.clientWidth * 0.8), behavior: "smooth" });
  };

  return (
    <section className="movie-row">
      <div className="movie-row-header">
        <h2 className="movie-row-title">{title}</h2>
        {subtitle && <span className="movie-row-subtitle">{subtitle}</span>}
      </div>

      <div className="row-scroller-wrap">
        <button
          type="button"
          className="row-arrow left"
          aria-label={`Scroll ${title} left`}
          onClick={() => scrollByDir(-1)}
        >
          <ChevronLeft size={24} />
        </button>

        <div className="row-scroller" ref={scrollerRef}>
          {movies.map((m) => (
            <MovieCard
              key={m.id}
              movie={m}
              onSelect={onSelectMovie}
              onToggleWatchlist={onToggleWatchlist}
              showMatch={showMatch}
            />
          ))}
        </div>

        <button
          type="button"
          className="row-arrow right"
          aria-label={`Scroll ${title} right`}
          onClick={() => scrollByDir(1)}
        >
          <ChevronRight size={24} />
        </button>
      </div>
    </section>
  );
}
