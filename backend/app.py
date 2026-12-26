"""
CineTwin Flask Backend Server.

Provides the complete REST API for authentication, movie discovery, search &
filtering, watchlists, watch history, social friends, movie recommendations,
content-based AI picks, Twin Playlists, and notifications.
"""

from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from config import Config, FRONTEND_DIST_DIR, UPLOADS_DIR
from db import close_db_connection, get_engine_name, init_db
from routes.auth_routes import auth_bp
from routes.movie_routes import movie_bp
from routes.notif_routes import notif_bp
from routes.playlist_routes import playlist_bp
from routes.rec_routes import rec_bp
from routes.social_routes import social_bp
from seed import seed_database


def _allowed_origins() -> set[str]:
    origins = {Config.FRONTEND_ORIGIN}
    if Config.ALLOW_LOCAL_CORS:
        origins.update({
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            f"http://localhost:{Config.FLASK_PORT}",
            f"http://127.0.0.1:{Config.FLASK_PORT}",
        })
    return {o for o in origins if o}


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = Config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    init_db()
    seed_database()

    app.teardown_appcontext(close_db_connection)

    # Register API blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(movie_bp)
    app.register_blueprint(social_bp)
    app.register_blueprint(rec_bp)
    app.register_blueprint(playlist_bp)
    app.register_blueprint(notif_bp)

    @app.before_request
    def verify_cookie_origin():
        """Defense-in-depth CSRF check for cookie-authenticated state changes."""
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return None
        if not request.path.startswith("/api/"):
            return None
        # Only enforce when browser sends an Origin header and cookie auth is used
        origin = request.headers.get("Origin", "")
        has_bearer = request.headers.get("Authorization", "").startswith("Bearer ")
        has_cookie = Config.SESSION_COOKIE_NAME in request.cookies
        if origin and has_cookie and not has_bearer:
            same_host = origin.rstrip("/") == request.host_url.rstrip("/")
            if not same_host and origin not in _allowed_origins():
                return jsonify({"error": "Cross-origin request rejected."}), 403
        return None

    @app.after_request
    def apply_headers(response):
        origin = request.headers.get("Origin", "")
        if origin in _allowed_origins():
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response.headers["Vary"] = "Origin"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data: https://image.tmdb.org; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "script-src 'self'; "
            "frame-src https://www.youtube-nocookie.com https://www.youtube.com; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self';"
        )
        if Config.COOKIE_SECURE:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    @app.route("/api/<path:_any>", methods=["OPTIONS"])
    def cors_preflight(_any):
        return ("", 204)

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "app": "CineTwin",
            "database_engine": get_engine_name(),
            "tmdb_configured": bool(Config.TMDB_API_KEY),
            "demo_seeding": Config.SEED_DEMO_USERS,
        })

    @app.errorhandler(404)
    def not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "API endpoint not found."}), 404
        index_file = Path(FRONTEND_DIST_DIR) / "index.html"
        if index_file.exists():
            return send_from_directory(str(FRONTEND_DIST_DIR), "index.html")
        return jsonify({"error": "Frontend build not found. Run Vite dev server or build frontend."}), 404

    @app.errorhandler(413)
    def too_large(_err):
        return jsonify({"error": "Uploaded file is too large (max 5 MB)."}), 413

    @app.errorhandler(500)
    def server_error(_err):
        return jsonify({"error": "Something went wrong on the server. Please try again."}), 500

    # Serve built React frontend cleanly when `frontend/dist` exists
    @app.get("/")
    @app.get("/<path:path>")
    def serve_spa(path: str = ""):
        if path.startswith("api/"):
            return jsonify({"error": "API endpoint not found."}), 404
        dist = Path(FRONTEND_DIST_DIR).resolve()
        if not dist.exists():
            return jsonify({
                "app": "CineTwin API",
                "status": "running",
                "message": "API is running! Start the React frontend with `npm run dev` or build `frontend/dist`.",
                "health": "/api/health",
            })
        if path:
            target = (dist / path).resolve()
            if target.is_relative_to(dist) and target.is_file():
                return send_from_directory(str(dist), path)
        return send_from_directory(str(dist), "index.html")

    return app


app = create_app()

if __name__ == "__main__":
    print(f"Starting CineTwin API on http://{Config.FLASK_HOST}:{Config.FLASK_PORT} (DB: {get_engine_name()})")
    app.run(host=Config.FLASK_HOST, port=Config.FLASK_PORT, debug=Config.FLASK_DEBUG)
