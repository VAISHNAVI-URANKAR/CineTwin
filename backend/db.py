"""
Dual-engine relational database helper for CineTwin.

- Uses PostgreSQL (psycopg2) automatically when DATABASE_URL is configured.
- Falls back cleanly to SQLite (backend/cinetwin.db) with foreign keys enabled
  for zero-setup local development.
- Reuses one database connection per Flask request via `flask.g` to avoid
  per-query connection churn (while supporting standalone scripts outside
  a request context).
"""

from contextlib import contextmanager
import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable, Optional

from config import Config

try:
    from flask import g, has_app_context
except ImportError:  # pragma: no cover
    g = None

    def has_app_context() -> bool:
        return False

try:
    import psycopg2
    import psycopg2.extras
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False


BASE_DIR = Path(__file__).resolve().parent


def is_postgres() -> bool:
    return bool(Config.DATABASE_URL and Config.DATABASE_URL.startswith(("postgres://", "postgresql://")))


def get_engine_name() -> str:
    return "postgresql" if is_postgres() else "sqlite"


def _adapt_sql(sql: str) -> str:
    """
    Convert '?' placeholders to '%s' when targeting PostgreSQL while leaving
    question marks inside single-quoted SQL string literals untouched.
    """
    if not is_postgres():
        return sql
    out: list[str] = []
    in_single = False
    i = 0
    length = len(sql)
    while i < length:
        ch = sql[i]
        if ch == "'":
            out.append(ch)
            # Escaped single quote ('') inside string literal
            if in_single and i + 1 < length and sql[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            in_single = not in_single
        elif ch == "?" and not in_single:
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _normalize_row(row: Any) -> Optional[dict]:
    if row is None:
        return None
    result = dict(row)
    for key, val in result.items():
        if hasattr(val, "isoformat"):
            result[key] = val.isoformat()
    return result


def _open_raw_conn():
    if is_postgres():
        if not HAS_PSYCOPG2:
            raise RuntimeError("DATABASE_URL is set to PostgreSQL, but psycopg2 is not installed.")
        return psycopg2.connect(Config.DATABASE_URL)
    conn = sqlite3.connect(Config.SQLITE_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def close_db_connection(_exc=None) -> None:
    """Teardown hook to close any per-request DB connection cleanly."""
    if not has_app_context():
        return
    conn = g.pop("_cinetwin_db_conn", None)
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass


@contextmanager
def get_conn():
    if has_app_context():
        conn = getattr(g, "_cinetwin_db_conn", None)
        if conn is None:
            conn = _open_raw_conn()
            g._cinetwin_db_conn = conn
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    else:
        conn = _open_raw_conn()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def init_db() -> None:
    schema_file = BASE_DIR / ("schema_postgres.sql" if is_postgres() else "schema_sqlite.sql")
    schema_sql = schema_file.read_text(encoding="utf-8")
    with get_conn() as conn:
        if is_postgres():
            with conn.cursor() as cur:
                cur.execute(schema_sql)
        else:
            conn.executescript(schema_sql)


def query_all(sql: str, params: Iterable[Any] = ()) -> list[dict]:
    adapted = _adapt_sql(sql)
    with get_conn() as conn:
        if is_postgres():
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(adapted, tuple(params))
                return [_normalize_row(r) for r in cur.fetchall()]
        else:
            cur = conn.execute(adapted, tuple(params))
            return [_normalize_row(r) for r in cur.fetchall()]


def query_one(sql: str, params: Iterable[Any] = ()) -> Optional[dict]:
    adapted = _adapt_sql(sql)
    with get_conn() as conn:
        if is_postgres():
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(adapted, tuple(params))
                return _normalize_row(cur.fetchone())
        else:
            cur = conn.execute(adapted, tuple(params))
            return _normalize_row(cur.fetchone())


def execute(sql: str, params: Iterable[Any] = (), return_id: bool = False) -> int:
    adapted = _adapt_sql(sql)
    with get_conn() as conn:
        if is_postgres():
            with conn.cursor() as cur:
                if return_id and "RETURNING" not in adapted.upper():
                    adapted = adapted.rstrip().rstrip(";") + " RETURNING id"
                cur.execute(adapted, tuple(params))
                if return_id:
                    row = cur.fetchone()
                    return int(row[0]) if row else 0
                return cur.rowcount
        else:
            cur = conn.execute(adapted, tuple(params))
            if return_id:
                return int(cur.lastrowid)
            return cur.rowcount


def parse_json_list(raw: Any) -> list:
    if isinstance(raw, list):
        return raw
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except (ValueError, TypeError):
        return []


def create_notification(
    user_id: int,
    notif_type: str,
    title: str,
    message: str,
    actor_id: Optional[int] = None,
    link_path: str = "",
) -> None:
    if actor_id is not None and actor_id == user_id:
        return
    execute(
        """
        INSERT INTO notifications (user_id, actor_id, type, title, message, link_path)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, actor_id, notif_type, title, message, link_path),
    )


def log_playlist_activity(
    playlist_id: int,
    user_id: Optional[int],
    action_type: str,
    summary: str,
) -> None:
    execute(
        """
        INSERT INTO playlist_activity (playlist_id, user_id, action_type, summary)
        VALUES (?, ?, ?, ?)
        """,
        (playlist_id, user_id, action_type, summary),
    )


def serialize_movie(row: dict, watchlist_ids: Optional[set] = None, watched_map: Optional[dict] = None) -> dict:
    if not row:
        return {}
    movie_id = row["id"]
    data = {
        "id": movie_id,
        "tmdb_id": row.get("tmdb_id"),
        "title": row["title"],
        "overview": row.get("overview", ""),
        "release_year": row["release_year"],
        "genres": parse_json_list(row.get("genres")),
        "language": row.get("language", "English"),
        "rating": round(float(row.get("rating") or 0.0), 1),
        "vote_count": int(row.get("vote_count") or 0),
        "runtime_minutes": int(row.get("runtime_minutes") or 0),
        "cast_members": parse_json_list(row.get("cast_members")),
        "director": row.get("director", ""),
        "poster_url": row.get("poster_url", ""),
        "backdrop_url": row.get("backdrop_url", ""),
        "trailer_key": row.get("trailer_key", ""),
        "categories": parse_json_list(row.get("categories")),
        "accent_color": row.get("accent_color", "#e50914"),
        "added_at": row.get("added_at"),
    }
    if watchlist_ids is not None:
        data["in_watchlist"] = movie_id in watchlist_ids
    if watched_map is not None:
        watch_info = watched_map.get(movie_id)
        data["is_watched"] = watch_info is not None
        data["user_rating"] = watch_info.get("user_rating") if watch_info else None
        data["review_note"] = watch_info.get("review_note", "") if watch_info else ""
    return data


def serialize_user(row: dict, include_email: bool = False) -> dict:
    if not row:
        return {}
    data = {
        "id": row["id"],
        "username": row["username"],
        "display_name": row["display_name"],
        "bio": row.get("bio", ""),
        "avatar_url": row.get("avatar_url", ""),
        "favorite_genres": parse_json_list(row.get("favorite_genres")),
        "preferred_languages": parse_json_list(row.get("preferred_languages")),
        "created_at": row.get("created_at"),
    }
    if include_email:
        data["email"] = row.get("email", "")
    return data
