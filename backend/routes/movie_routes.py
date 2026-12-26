from flask import Blueprint, jsonify, make_response, request

from auth import check_rate_limit, get_current_user, login_required
from config import Config
from db import execute, parse_json_list, query_all, query_one, serialize_movie
from recommender import compute_recommendations
from tmdb_service import is_tmdb_configured, sync_trending_from_tmdb

movie_bp = Blueprint("movies", __name__, url_prefix="/api/movies")


def _user_movie_state(user_id: int) -> tuple[set[int], dict[int, dict]]:
    wl_rows = query_all("SELECT movie_id FROM watchlists WHERE user_id = ?", (user_id,))
    watchlist_ids = {int(r["movie_id"]) for r in wl_rows}
    wh_rows = query_all(
        "SELECT movie_id, user_rating, review_note, watched_at FROM watch_history WHERE user_id = ?",
        (user_id,),
    )
    watched_map = {int(r["movie_id"]): r for r in wh_rows}
    return watchlist_ids, watched_map


def _has_genre(movie_row: dict, genre_name: str) -> bool:
    target = genre_name.lower()
    return any(str(g).strip().lower() == target for g in parse_json_list(movie_row.get("genres")))


def _has_category(movie_row: dict, category_name: str) -> bool:
    target = category_name.lower()
    return any(str(c).strip().lower() == target for c in parse_json_list(movie_row.get("categories")))


@movie_bp.get("/home")
@login_required
def home_feed():
    user = get_current_user()
    all_movies = query_all("SELECT * FROM movies ORDER BY rating DESC, id DESC")
    watchlist_ids, watched_map = _user_movie_state(user["id"])

    def ser_list(rows):
        return [serialize_movie(r, watchlist_ids=watchlist_ids, watched_map=watched_map) for r in rows]

    trending = [m for m in all_movies if _has_category(m, "trending")] or all_movies[:12]
    popular = sorted(all_movies, key=lambda m: int(m.get("vote_count") or 0), reverse=True)[:12]
    top_rated = sorted(all_movies, key=lambda m: float(m.get("rating") or 0), reverse=True)[:12]
    recently_added = sorted(all_movies, key=lambda m: (m.get("added_at") or "", m["id"]), reverse=True)[:12]

    action = [m for m in all_movies if _has_genre(m, "Action")][:12]
    comedy = [m for m in all_movies if _has_genre(m, "Comedy")][:12]
    romance = [m for m in all_movies if _has_genre(m, "Romance")][:12]
    thriller = [m for m in all_movies if _has_genre(m, "Thriller")][:12]
    sci_fi = [m for m in all_movies if _has_genre(m, "Sci-Fi")][:12]

    recommended = compute_recommendations(
        user,
        all_movies,
        watchlist_ids=watchlist_ids,
        watched_map=watched_map,
        limit=12,
        exclude_watched=True,
    )

    # Pick a striking featured banner movie (preferring highest-rated trending sci-fi/action/drama)
    featured_row = trending[0] if trending else (all_movies[0] if all_movies else None)
    featured = serialize_movie(featured_row, watchlist_ids=watchlist_ids, watched_map=watched_map) if featured_row else None

    return jsonify({
        "featured": featured,
        "tmdb_configured": is_tmdb_configured(),
        "rows": [
            {"id": "recommended", "title": "Recommended For You", "subtitle": "Content-based picks tailored to your taste", "movies": recommended},
            {"id": "trending", "title": "Trending Now", "movies": ser_list(trending[:12])},
            {"id": "popular", "title": "Popular on CineTwin", "movies": ser_list(popular)},
            {"id": "top_rated", "title": "Top Rated", "movies": ser_list(top_rated)},
            {"id": "action", "title": "Action & Adrenaline", "movies": ser_list(action)},
            {"id": "sci_fi", "title": "Sci-Fi Worlds", "movies": ser_list(sci_fi)},
            {"id": "thriller", "title": "Edge-of-Your-Seat Thrillers", "movies": ser_list(thriller)},
            {"id": "comedy", "title": "Comedy Nights", "movies": ser_list(comedy)},
            {"id": "romance", "title": "Heartfelt Romance", "movies": ser_list(romance)},
            {"id": "recently_added", "title": "Recently Added", "movies": ser_list(recently_added)},
        ],
    })


@movie_bp.get("/filters")
@login_required
def filter_options():
    all_movies = query_all("SELECT genres, language, release_year FROM movies")
    genres = sorted({g for m in all_movies for g in parse_json_list(m.get("genres")) if g})
    languages = sorted({m.get("language") for m in all_movies if m.get("language")})
    years = sorted({int(m["release_year"]) for m in all_movies if m.get("release_year")}, reverse=True)
    return jsonify({"genres": genres, "languages": languages, "years": years})


@movie_bp.get("")
@login_required
def search_movies():
    user = get_current_user()
    q = (request.args.get("q") or "").strip().lower()
    genre = (request.args.get("genre") or "").strip().lower()
    language = (request.args.get("language") or "").strip().lower()
    year = request.args.get("year", "").strip()
    min_rating = request.args.get("min_rating", "").strip()
    sort = (request.args.get("sort") or "rating").strip().lower()

    clauses = []
    params = []

    if language:
        clauses.append("LOWER(language) = ?")
        params.append(language)

    if year:
        try:
            clauses.append("release_year = ?")
            params.append(int(year))
        except ValueError:
            pass

    if min_rating:
        try:
            clauses.append("rating >= ?")
            params.append(float(min_rating))
        except ValueError:
            pass

    if q:
        like_q = f"%{q}%"
        clauses.append(
            "(LOWER(title) LIKE ? OR LOWER(director) LIKE ? OR LOWER(overview) LIKE ? OR LOWER(cast_members) LIKE ?)"
        )
        params.extend([like_q, like_q, like_q, like_q])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    order_map = {
        "year_desc": "release_year DESC, rating DESC",
        "year_asc": "release_year ASC, rating DESC",
        "title": "LOWER(title) ASC",
        "popular": "vote_count DESC, rating DESC",
        "rating": "rating DESC, id DESC",
    }
    order_sql = order_map.get(sort, "rating DESC, id DESC")

    rows = query_all(f"SELECT * FROM movies {where_sql} ORDER BY {order_sql}", tuple(params))
    watchlist_ids, watched_map = _user_movie_state(user["id"])

    filtered = []
    for m in rows:
        if genre and not _has_genre(m, genre):
            continue
        filtered.append(m)

    return jsonify({
        "count": len(filtered),
        "movies": [serialize_movie(m, watchlist_ids=watchlist_ids, watched_map=watched_map) for m in filtered],
    })


@movie_bp.get("/<int:movie_id>")
@login_required
def get_movie(movie_id: int):
    user = get_current_user()
    movie = query_one("SELECT * FROM movies WHERE id = ?", (movie_id,))
    if not movie:
        return jsonify({"error": "Movie not found."}), 404
    watchlist_ids, watched_map = _user_movie_state(user["id"])
    data = serialize_movie(movie, watchlist_ids=watchlist_ids, watched_map=watched_map)

    # Also return similar movies based on shared genres
    all_movies = query_all("SELECT * FROM movies WHERE id <> ?", (movie_id,))
    target_genres = {g.lower() for g in data["genres"]}
    scored = []
    for other in all_movies:
        other_genres = {str(g).lower() for g in parse_json_list(other.get("genres"))}
        overlap = len(target_genres & other_genres)
        if overlap > 0:
            scored.append((overlap, float(other.get("rating") or 0), other))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    data["similar_movies"] = [serialize_movie(x[2], watchlist_ids=watchlist_ids, watched_map=watched_map) for x in scored[:6]]
    return jsonify({"movie": data})


@movie_bp.get("/watchlist")
@login_required
def list_watchlist():
    user = get_current_user()
    rows = query_all(
        """
        SELECT m.*, w.created_at AS watchlisted_at
        FROM watchlists w
        JOIN movies m ON m.id = w.movie_id
        WHERE w.user_id = ?
        ORDER BY w.created_at DESC
        """,
        (user["id"],),
    )
    watchlist_ids, watched_map = _user_movie_state(user["id"])
    movies = []
    for r in rows:
        item = serialize_movie(r, watchlist_ids=watchlist_ids, watched_map=watched_map)
        item["watchlisted_at"] = r.get("watchlisted_at")
        movies.append(item)
    return jsonify({"movies": movies})


@movie_bp.post("/<int:movie_id>/watchlist")
@login_required
def add_to_watchlist(movie_id: int):
    user = get_current_user()
    if not query_one("SELECT id FROM movies WHERE id = ?", (movie_id,)):
        return jsonify({"error": "Movie not found."}), 404
    existing = query_one(
        "SELECT id FROM watchlists WHERE user_id = ? AND movie_id = ?",
        (user["id"], movie_id),
    )
    if existing:
        return jsonify({"message": "Already in your watchlist.", "in_watchlist": True})
    execute(
        "INSERT INTO watchlists (user_id, movie_id) VALUES (?, ?)",
        (user["id"], movie_id),
    )
    return jsonify({"message": "Added to your watchlist.", "in_watchlist": True}), 201


@movie_bp.delete("/<int:movie_id>/watchlist")
@login_required
def remove_from_watchlist(movie_id: int):
    user = get_current_user()
    execute(
        "DELETE FROM watchlists WHERE user_id = ? AND movie_id = ?",
        (user["id"], movie_id),
    )
    return jsonify({"message": "Removed from your watchlist.", "in_watchlist": False})


@movie_bp.get("/history")
@login_required
def list_history():
    user = get_current_user()
    rows = query_all(
        """
        SELECT m.*, h.user_rating, h.review_note, h.watched_at
        FROM watch_history h
        JOIN movies m ON m.id = h.movie_id
        WHERE h.user_id = ?
        ORDER BY h.watched_at DESC
        """,
        (user["id"],),
    )
    watchlist_ids, watched_map = _user_movie_state(user["id"])
    movies = []
    for r in rows:
        item = serialize_movie(r, watchlist_ids=watchlist_ids, watched_map=watched_map)
        item["watched_at"] = r.get("watched_at")
        movies.append(item)
    return jsonify({"movies": movies})


@movie_bp.post("/<int:movie_id>/watched")
@login_required
def mark_watched(movie_id: int):
    user = get_current_user()
    if not query_one("SELECT id FROM movies WHERE id = ?", (movie_id,)):
        return jsonify({"error": "Movie not found."}), 404

    data = request.get_json(silent=True) or {}
    user_rating = data.get("user_rating")
    review_note = (data.get("review_note") or "").strip()[:500]

    if user_rating is not None and user_rating != "":
        try:
            user_rating = int(user_rating)
            if user_rating < 1 or user_rating > 10:
                return jsonify({"error": "Rating must be between 1 and 10."}), 400
        except (ValueError, TypeError):
            return jsonify({"error": "Rating must be a whole number between 1 and 10."}), 400
    else:
        user_rating = None

    existing = query_one(
        "SELECT id FROM watch_history WHERE user_id = ? AND movie_id = ?",
        (user["id"], movie_id),
    )
    if existing:
        execute(
            """
            UPDATE watch_history
            SET user_rating = ?, review_note = ?, watched_at = CURRENT_TIMESTAMP
            WHERE user_id = ? AND movie_id = ?
            """,
            (user_rating, review_note, user["id"], movie_id),
        )
    else:
        execute(
            """
            INSERT INTO watch_history (user_id, movie_id, user_rating, review_note)
            VALUES (?, ?, ?, ?)
            """,
            (user["id"], movie_id, user_rating, review_note),
        )

    # Also update any accepted/pending recommendations received for this movie to 'watched'
    execute(
        """
        UPDATE recommendations
        SET status = 'watched', updated_at = CURRENT_TIMESTAMP
        WHERE receiver_id = ? AND movie_id = ? AND status IN ('pending', 'accepted')
        """,
        (user["id"], movie_id),
    )

    return jsonify({
        "message": "Marked as watched.",
        "is_watched": True,
        "user_rating": user_rating,
        "review_note": review_note,
    })


@movie_bp.delete("/<int:movie_id>/watched")
@login_required
def unmark_watched(movie_id: int):
    user = get_current_user()
    execute(
        "DELETE FROM watch_history WHERE user_id = ? AND movie_id = ?",
        (user["id"], movie_id),
    )
    return jsonify({"message": "Removed from watch history.", "is_watched": False})


@movie_bp.post("/tmdb/sync")
@login_required
def sync_tmdb():
    allowed, retry_after = check_rate_limit(
        "tmdb_sync:global",
        max_calls=1,
        window_seconds=max(10, Config.TMDB_SYNC_COOLDOWN_SECONDS),
    )
    if not allowed:
        resp = make_response(
            jsonify({"error": f"TMDB sync is on cooldown. Try again in {retry_after}s."}),
            429,
        )
        resp.headers["Retry-After"] = str(retry_after)
        return resp
    result = sync_trending_from_tmdb(limit=12)
    return jsonify(result)
