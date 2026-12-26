import React, { useCallback, useEffect, useState } from "react";
import { RotateCcw, Search } from "lucide-react";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";
import MovieCard from "../components/MovieCard";
import MovieModal from "../components/MovieModal";

export default function SearchPage() {
  const { showToast } = useToast();
  const [filters, setFilters] = useState({ genres: [], languages: [], years: [] });
  const [q, setQ] = useState("");
  const [genre, setGenre] = useState("");
  const [language, setLanguage] = useState("");
  const [year, setYear] = useState("");
  const [minRating, setMinRating] = useState("");
  const [sort, setSort] = useState("rating");

  const [movies, setMovies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeMovie, setActiveMovie] = useState(null);

  useEffect(() => {
    apiRequest("/api/movies/filters")
      .then(setFilters)
      .catch(() => {});
  }, []);

  const runSearch = useCallback(async () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (genre) params.set("genre", genre);
    if (language) params.set("language", language);
    if (year) params.set("year", year);
    if (minRating) params.set("min_rating", minRating);
    if (sort) params.set("sort", sort);

    try {
      const data = await apiRequest(`/api/movies?${params.toString()}`);
      setMovies(data.movies || []);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [q, genre, language, year, minRating, sort, showToast]);

  useEffect(() => {
    const timer = setTimeout(runSearch, 220);
    return () => clearTimeout(timer);
  }, [runSearch]);

  const resetAll = () => {
    setQ("");
    setGenre("");
    setLanguage("");
    setYear("");
    setMinRating("");
    setSort("rating");
  };

  const handleToggleWatchlist = async (movie) => {
    try {
      if (movie.in_watchlist) {
        await apiRequest(`/api/movies/${movie.id}/watchlist`, { method: "DELETE" });
        setMovies((prev) => prev.map((m) => (m.id === movie.id ? { ...m, in_watchlist: false } : m)));
        showToast(`Removed "${movie.title}" from Watchlist.`, "info");
      } else {
        await apiRequest(`/api/movies/${movie.id}/watchlist`, { method: "POST" });
        setMovies((prev) => prev.map((m) => (m.id === movie.id ? { ...m, in_watchlist: true } : m)));
        showToast(`Added "${movie.title}" to Watchlist!`);
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">Explore & Search</h1>
          <p className="page-subtitle">
            Search by movie title, actor, or director — and filter by genre, language, year, or rating.
          </p>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={resetAll}>
          <RotateCcw size={14} /> Reset Filters
        </button>
      </div>

      <div className="filter-bar">
        <div className="field">
          <label htmlFor="search-q">Title, Actor, or Director</label>
          <div style={{ position: "relative" }}>
            <input
              id="search-q"
              className="input"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="e.g. Interstellar, DiCaprio, Nolan..."
              style={{ paddingLeft: 36 }}
            />
            <Search
              size={16}
              style={{ position: "absolute", left: 11, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }}
            />
          </div>
        </div>

        <div className="field">
          <label htmlFor="filter-genre">Genre</label>
          <select id="filter-genre" className="select" value={genre} onChange={(e) => setGenre(e.target.value)}>
            <option value="">All Genres</option>
            {filters.genres.map((g) => (
              <option key={g} value={g}>{g}</option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-lang">Language</label>
          <select id="filter-lang" className="select" value={language} onChange={(e) => setLanguage(e.target.value)}>
            <option value="">All Languages</option>
            {filters.languages.map((l) => (
              <option key={l} value={l}>{l}</option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-year">Release Year</label>
          <select id="filter-year" className="select" value={year} onChange={(e) => setYear(e.target.value)}>
            <option value="">Any Year</option>
            {filters.years.map((y) => (
              <option key={y} value={y}>{y}</option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-rating">Min Rating</label>
          <select id="filter-rating" className="select" value={minRating} onChange={(e) => setMinRating(e.target.value)}>
            <option value="">Any Rating</option>
            <option value="8.5">8.5+</option>
            <option value="8">8.0+</option>
            <option value="7.5">7.5+</option>
            <option value="7">7.0+</option>
          </select>
        </div>
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 18, flexWrap: "wrap", gap: 10 }}>
        <span style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
          Showing <strong style={{ color: "#fff" }}>{movies.length}</strong> movie{movies.length === 1 ? "" : "s"}
        </span>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <label htmlFor="sort-select" style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>Sort by:</label>
          <select
            id="sort-select"
            className="select"
            style={{ width: 170, padding: "6px 10px" }}
            value={sort}
            onChange={(e) => setSort(e.target.value)}
          >
            <option value="rating">Highest Rated</option>
            <option value="popular">Most Popular</option>
            <option value="year_desc">Newest First</option>
            <option value="year_asc">Oldest First</option>
            <option value="title">Title (A–Z)</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="spinner-center"><div className="spinner" /></div>
      ) : movies.length === 0 ? (
        <div className="empty-state">
          <Search size={36} />
          <h3>No matching movies found</h3>
          <p>Try widening your filters or searching by another title, actor, or director.</p>
          <button type="button" className="btn btn-primary btn-sm" onClick={resetAll}>
            Clear Filters
          </button>
        </div>
      ) : (
        <div className="movie-grid">
          {movies.map((m) => (
            <MovieCard
              key={m.id}
              movie={m}
              fluid
              onSelect={setActiveMovie}
              onToggleWatchlist={handleToggleWatchlist}
            />
          ))}
        </div>
      )}

      {activeMovie && (
        <MovieModal
          movie={activeMovie}
          onClose={() => setActiveMovie(null)}
          onMovieUpdated={(u) => setMovies((prev) => prev.map((m) => (m.id === u.id ? { ...m, ...u } : m)))}
          onSelectMovie={setActiveMovie}
        />
      )}
    </div>
  );
}
