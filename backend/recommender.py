"""
CineTwin Content-Based Recommendation Engine.

IMPORTANT TRANSPARENCY NOTE:
This is a deterministic, rule-based / content-based scoring algorithm — NOT a
trained deep-learning model. It explains every recommendation clearly using:
  1. Favorite genres chosen by the user (40% weight)
  2. Genre/director/cast similarity to watched & rated movies (30% weight)
  3. Genre similarity to movies saved in the user's watchlist (15% weight)
  4. Preferred language match (10% weight)
  5. Community rating quality bonus (5% weight)
"""

from collections import Counter
from typing import Optional

from db import parse_json_list, serialize_movie


def _normalize_genres(genres: list) -> set[str]:
    return {str(g).strip().lower() for g in genres if str(g).strip()}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def compute_recommendations(
    user_row: dict,
    all_movies: list[dict],
    watchlist_ids: set[int],
    watched_map: dict[int, dict],
    limit: int = 12,
    exclude_watched: bool = True,
) -> list[dict]:
    fav_genres = _normalize_genres(parse_json_list(user_row.get("favorite_genres")))
    pref_langs = {str(l).strip().lower() for l in parse_json_list(user_row.get("preferred_languages")) if str(l).strip()}

    movie_by_id = {m["id"]: m for m in all_movies}

    # Build genre & director affinity from watched history (weighted by user rating 1–10)
    watched_genre_weights: Counter[str] = Counter()
    watched_directors: Counter[str] = Counter()
    watched_actors: Counter[str] = Counter()
    loved_movie_titles: dict[str, set[str]] = {}

    for movie_id, info in watched_map.items():
        m = movie_by_id.get(movie_id)
        if not m:
            continue
        raw_rating = info.get("user_rating")
        # Positive weight for movies rated >= 6 (or neutral 0.7 if watched without a rating)
        if raw_rating is None:
            weight = 0.7
        elif raw_rating >= 8:
            weight = 1.4
        elif raw_rating >= 6:
            weight = 0.9
        elif raw_rating >= 4:
            weight = 0.2
        else:
            weight = -0.5

        m_genres = _normalize_genres(parse_json_list(m.get("genres")))
        for g in m_genres:
            watched_genre_weights[g] += weight
        if weight > 0.5:
            loved_movie_titles[m["title"]] = m_genres
            director = (m.get("director") or "").strip().lower()
            if director:
                watched_directors[director] += weight
            for actor in parse_json_list(m.get("cast_members"))[:4]:
                watched_actors[str(actor).strip().lower()] += weight * 0.5

    # Build genre signal from watchlist
    watchlist_genre_weights: Counter[str] = Counter()
    for movie_id in watchlist_ids:
        m = movie_by_id.get(movie_id)
        if not m:
            continue
        for g in _normalize_genres(parse_json_list(m.get("genres"))):
            watchlist_genre_weights[g] += 1.0

    max_watched_w = max([v for v in watched_genre_weights.values() if v > 0], default=1.0)
    max_watch_list_w = max(watchlist_genre_weights.values(), default=1.0)

    scored: list[tuple[float, dict]] = []

    for m in all_movies:
        mid = m["id"]
        if exclude_watched and mid in watched_map:
            continue

        m_genres = _normalize_genres(parse_json_list(m.get("genres")))
        m_lang = (m.get("language") or "English").strip().lower()
        m_director = (m.get("director") or "").strip().lower()
        m_cast = [str(c).strip().lower() for c in parse_json_list(m.get("cast_members"))]
        m_rating = float(m.get("rating") or 0.0)

        reasons: list[str] = []

        # 1. Favorite genre overlap (40 pts)
        genre_score = 0.0
        if fav_genres:
            overlap = fav_genres & m_genres
            genre_score = (len(overlap) / max(1, min(len(fav_genres), len(m_genres)))) * 40.0
            if overlap:
                nice_names = [g.title() if g != "sci-fi" else "Sci-Fi" for g in sorted(overlap)[:2]]
                reasons.append(f"Matches {' & '.join(nice_names)}")
        else:
            # Neutral baseline when user hasn't picked favorite genres yet
            genre_score = 18.0

        # 2. Similarity to watched & rated movies (30 pts)
        history_score = 0.0
        if watched_map:
            if m_genres:
                avg_w = sum(watched_genre_weights.get(g, 0.0) for g in m_genres) / len(m_genres)
                history_score = max(0.0, min(1.0, avg_w / max_watched_w)) * 22.0
            if m_director and watched_directors.get(m_director, 0) > 0:
                history_score += 5.0
                reasons.append(f"Director: {m.get('director')}")
            if any(watched_actors.get(a, 0) > 0 for a in m_cast):
                history_score += 3.0
            history_score = min(30.0, history_score)

            # Find closest loved movie for clear explanation
            best_title: Optional[str] = None
            best_sim = 0.0
            for title, l_genres in loved_movie_titles.items():
                sim = _jaccard(m_genres, l_genres)
                if sim > best_sim:
                    best_sim = sim
                    best_title = title
            if best_title and best_sim >= 0.4:
                reasons.append(f"Similar to {best_title}")
        else:
            history_score = 12.0

        # 3. Similarity to saved watchlist (15 pts)
        wl_score = 0.0
        if watchlist_ids and mid not in watchlist_ids:
            if m_genres:
                avg_wl = sum(watchlist_genre_weights.get(g, 0.0) for g in m_genres) / len(m_genres)
                wl_score = min(1.0, avg_wl / max_watch_list_w) * 15.0
                if wl_score >= 9.0 and len(reasons) < 2:
                    reasons.append("Fits your Watchlist vibe")
        elif mid in watchlist_ids:
            wl_score = 11.0
            reasons.append("In your Watchlist")
        else:
            wl_score = 7.0

        # 4. Language preference (10 pts)
        lang_score = 0.0
        if pref_langs:
            if m_lang in pref_langs:
                lang_score = 10.0
                reasons.append(f"{m.get('language')} pick")
        else:
            lang_score = 6.0

        # 5. Community rating quality (5 pts)
        rating_score = min(1.0, m_rating / 10.0) * 5.0
        if not reasons:
            reasons.append(f"Highly rated ({m_rating:.1f}/10)")

        total = genre_score + history_score + wl_score + lang_score + rating_score
        match_percent = max(55, min(99, round(total)))

        serialized = serialize_movie(m, watchlist_ids=watchlist_ids, watched_map=watched_map)
        serialized["match_score"] = match_percent
        serialized["match_reasons"] = reasons[:3]
        serialized["score_breakdown"] = {
            "favorite_genres": round(genre_score, 1),
            "watch_history": round(history_score, 1),
            "watchlist": round(wl_score, 1),
            "language": round(lang_score, 1),
            "rating_quality": round(rating_score, 1),
        }
        scored.append((total + (m_rating * 0.05), serialized))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:limit]]


def compute_shared_taste_compatibility(user_a: dict, user_b: dict) -> dict:
    """Compute a simple genre & language overlap score for Twin Playlists."""
    ga = _normalize_genres(parse_json_list(user_a.get("favorite_genres")))
    gb = _normalize_genres(parse_json_list(user_b.get("favorite_genres")))
    la = {str(l).strip().lower() for l in parse_json_list(user_a.get("preferred_languages"))}
    lb = {str(l).strip().lower() for l in parse_json_list(user_b.get("preferred_languages"))}

    shared_genres = sorted(g.title() if g != "sci-fi" else "Sci-Fi" for g in (ga & gb))
    genre_sim = _jaccard(ga, gb)
    lang_sim = _jaccard(la, lb) if (la and lb) else 0.5
    score = round(min(99, max(45, (genre_sim * 0.75 + lang_sim * 0.25) * 100)))
    return {
        "compatibility_score": score,
        "shared_genres": shared_genres,
    }
