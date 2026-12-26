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
from db import execute, query_all
from concurrent.futures import ThreadPoolExecutor, as_completed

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
    """Update poster and backdrop URLs for all existing CineTwin movies."""

    if not is_tmdb_configured():
        return {
            "synced": 0,
            "source": "local_fallback",
            "message": "TMDB_API_KEY is not configured.",
        }

    movies = query_all(
        "SELECT id, tmdb_id FROM movies WHERE tmdb_id IS NOT NULL"
    )

    if not movies:
        return {
            "synced": 0,
            "source": "local_fallback",
            "message": "No movies with TMDB IDs were found.",
        }

    def fetch_movie(movie):
        tmdb_id = movie.get("tmdb_id")

        if not tmdb_id:
            return movie, None

        detail = _tmdb_get(f"/movie/{tmdb_id}")
        return movie, detail

    synced = 0
    failed = 0

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [
            executor.submit(fetch_movie, movie)
            for movie in movies
        ]

        for future in as_completed(futures):
            try:
                movie, detail = future.result()

                if not detail:
                    failed += 1
                    continue

                poster_path = detail.get("poster_path")
                backdrop_path = detail.get("backdrop_path")

                poster_url = (
                    f"{TMDB_IMAGE_BASE}{poster_path}"
                    if poster_path else ""
                )

                backdrop_url = (
                    f"{TMDB_BACKDROP_BASE}{backdrop_path}"
                    if backdrop_path else ""
                )

                execute(
                    """
                    UPDATE movies
                    SET
                        poster_url = CASE
                            WHEN ? <> '' THEN ?
                            ELSE poster_url
                        END,
                        backdrop_url = CASE
                            WHEN ? <> '' THEN ?
                            ELSE backdrop_url
                        END
                    WHERE id = ?
                    """,
                    (
                        poster_url,
                        poster_url,
                        backdrop_url,
                        backdrop_url,
                        movie["id"],
                    ),
                )

                if poster_url:
                    synced += 1

            except Exception:
                failed += 1

    return {
        "synced": synced,
        "total": len(movies),
        "failed": failed,
        "source": "tmdb",
        "message": f"Updated posters for {synced} movies out of {len(movies)}.",
    }