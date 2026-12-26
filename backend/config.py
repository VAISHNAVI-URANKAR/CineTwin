import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
UPLOADS_DIR = BASE_DIR / "uploads"
FRONTEND_DIST_DIR = PROJECT_ROOT / "frontend" / "dist"


def _load_dotenv(env_path: Path) -> None:
    """Minimal .env loader (no extra dependency required)."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(PROJECT_ROOT / ".env")
_load_dotenv(BASE_DIR / ".env")


def _get_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _get_secret_key() -> str:
    env_secret = os.environ.get("SECRET_KEY", "").strip()
    if env_secret:
        return env_secret
    # Keep a local dev secret file so sessions survive Flask reloads.
    secret_file = BASE_DIR / ".dev_secret_key"
    if secret_file.exists():
        return secret_file.read_text(encoding="utf-8").strip()
    generated = secrets.token_urlsafe(48)
    try:
        secret_file.write_text(generated, encoding="utf-8")
    except OSError:
        pass
    return generated


class Config:
    SECRET_KEY = _get_secret_key()
    DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
    SQLITE_PATH = str(BASE_DIR / "cinetwin.db")
    TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
    FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173").strip()
    ALLOW_LOCAL_CORS = _get_bool("ALLOW_LOCAL_CORS", True)
    COOKIE_SECURE = _get_bool("COOKIE_SECURE", False)
    SEED_DEMO_USERS = _get_bool("SEED_DEMO_USERS", True)
    TMDB_SYNC_COOLDOWN_SECONDS = int(os.environ.get("TMDB_SYNC_COOLDOWN_SECONDS", "300"))
    FLASK_HOST = os.environ.get("FLASK_HOST", "127.0.0.1").strip()
    FLASK_PORT = int(os.environ.get("FLASK_PORT", "5000"))
    FLASK_DEBUG = _get_bool("FLASK_DEBUG", False)
    SESSION_COOKIE_NAME = "cinetwin_session"
    TOKEN_MAX_AGE_SECONDS = 60 * 60 * 24 * 7  # 7 days
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB upload limit
    ALLOWED_AVATAR_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
