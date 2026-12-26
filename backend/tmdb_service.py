"""
Backend-only TMDB API integration.

- Uses TMDB_API_KEY exclusively from server environment variables.
- Never exposes API keys to the frontend.
- Gracefully falls back to the local curated database catalog when no key
  is configured or if the external API is unreachable.
"""

import json
from typing import Optional
import requests

from config import Config
from db import execute, query_one

TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"
TMDB_BACKDROP_BASE = "https://image.tmdb.org/t/p/w1280"

GENRE_MAP = {
    28: "Action",
    12: "Adventure",
    16: "Animation",
    35: "Comedy",
    80: "Crime",
    18: "Drama",
    14: "Fantasy",
    27: "Horror",
    9648: "Mystery",
    10749: "Romance",
    878: "Sci-Fi",
    53: "Thriller",
}

LANGUAGE_MAP = {
    "en": "English",
    "hi": "Hindi",
    "ko": "Korean",
    "ja": "Japanese",
    "fr": "French",
    "es": "Spanish",
    "de": "German",
    "it": "Italian",
    "ta": "Tamil",
    "te": "Telugu",
}

ACCENT_BY_GENRE = {
    "Action": "#e50914",
    "Sci-Fi": "#0ea5e9",
    "Thriller": "#f59e0b",
    "Romance": "#ec4899",
    "Comedy": "#22c55e",
    "Drama": "#a855f7",
    "Horror": "#dc2626",
    "Animation": "#14b8a6",
}


def is_tmdb_configured() -> bool:
    return bool(Config.TMDB_API_KEY)


def _tmdb_get(endpoint: str, params: Optional[dict] = None) -> Optional[dict]:
    if not Config.TMDB_API_KEY:
        return None
    query = dict(params or {})
    query["api_key"] = Config.TMDB_API_KEY
    try:
        resp = requests.get(f"{TMDB_BASE_URL}{endpoint}", params=query, timeout=8)
        if resp.status_code != 200:
            return None
        return resp.json()
    except requests.RequestException:
        return None


def sync_trending_from_tmdb(limit: int = 12) -> dict:
    """Fetch trending movies from TMDB and upsert into our relational DB."""
    if not is_tmdb_configured():
        return {
            "synced": 0,
            "source": "local_fallback",
            "message": "TMDB_API_KEY is not configured; using the curated local CineTwin catalog.",
        }

    data = _tmdb_get("/trending/movie/week", {"language": "en-US"})
    if not data or not data.get("results"):
        return {
            "synced": 0,
            "source": "local_fallback",
            "message": "Could not reach TMDB right now; continuing with local catalog.",
        }

    synced = 0
    for item in data["results"][:limit]:
        tmdb_id = item.get("id")
        title = (item.get("title") or "").strip()
        if not tmdb_id or not title:
            continue

        detail = _tmdb_get(f"/movie/{tmdb_id}", {"append_to_response": "credits,videos"}) or {}
        release_date = item.get("release_date") or detail.get("release_date") or "2024-01-01"
        try:
            release_year = int(release_date[:4])
        except ValueError:
            release_year = 2024

        genres = [
            GENRE_MAP.get(gid)
            for gid in item.get("genre_ids", [])
            if GENRE_MAP.get(gid)
        ] or [g["name"] for g in detail.get("genres", []) if g.get("name")] or ["Drama"]

        lang_code = item.get("original_language", "en")
        language = LANGUAGE_MAP.get(lang_code, lang_code.upper())

        cast = [c["name"] for c in (detail.get("credits", {}).get("cast") or [])[:6] if c.get("name")]
        director = ""
        for crew in (detail.get("credits", {}).get("crew") or []):
            if crew.get("job") == "Director":
                director = crew.get("name", "")
                break

        trailer_key = ""
        for vid in (detail.get("videos", {}).get("results") or []):
            if vid.get("site") == "YouTube" and vid.get("type") in ("Trailer", "Teaser"):
                trailer_key = vid.get("key", "")
                break

        poster_url = f"{TMDB_IMAGE_BASE}{item['poster_path']}" if item.get("poster_path") else ""
        backdrop_url = f"{TMDB_BACKDROP_BASE}{item['backdrop_path']}" if item.get("backdrop_path") else ""
        accent = ACCENT_BY_GENRE.get(genres[0], "#e50914")
        categories = ["trending", "popular", "recently_added"]
        if float(item.get("vote_average") or 0) >= 7.8:
            categories.append("top_rated")

        existing = query_one("SELECT id FROM movies WHERE tmdb_id = ?", (tmdb_id,))
        if existing:
            execute(
                """
                UPDATE movies
                SET title = ?, overview = ?, release_year = ?, genres = ?, language = ?,
                    rating = ?, vote_count = ?, runtime_minutes = ?, cast_members = ?,
                    director = ?, poster_url = ?, backdrop_url = ?, trailer_key = ?,
                    categories = ?, accent_color = ?
                WHERE tmdb_id = ?
                """,
                (
                    title,
                    item.get("overview", ""),
                    release_year,
                    json.dumps(genres),
                    language,
                    round(float(item.get("vote_average") or 0.0), 1),
                    int(item.get("vote_count") or 0),
                    int(detail.get("runtime") or 110),
                    json.dumps(cast),
                    director,
                    poster_url,
                    backdrop_url,
                    trailer_key,
                    json.dumps(categories),
                    accent,
                    tmdb_id,
                ),
            )
        else:
            execute(
                """
                INSERT INTO movies (
                    tmdb_id, title, overview, release_year, genres, language, rating,
                    vote_count, runtime_minutes, cast_members, director, poster_url,
                    backdrop_url, trailer_key, categories, accent_color
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tmdb_id,
                    title,
                    item.get("overview", ""),
                    release_year,
                    json.dumps(genres),
                    language,
                    round(float(item.get("vote_average") or 0.0), 1),
                    int(item.get("vote_count") or 0),
                    int(detail.get("runtime") or 110),
                    json.dumps(cast),
                    director,
                    poster_url,
                    backdrop_url,
                    trailer_key,
                    json.dumps(categories),
                    accent,
                ),
            )
        synced += 1

    return {
        "synced": synced,
        "source": "tmdb",
        "message": f"Synced {synced} trending movies from TMDB.",
    }
