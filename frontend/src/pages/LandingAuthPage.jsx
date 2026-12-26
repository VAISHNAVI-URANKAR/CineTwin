import React, { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Clapperboard, Film, HeartHandshake, Sparkles, Users } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const GENRE_OPTIONS = [
  "Action",
  "Sci-Fi",
  "Thriller",
  "Comedy",
  "Romance",
  "Drama",
  "Mystery",
  "Animation",
];

export default function LandingAuthPage() {
  const { isAuthenticated, login, register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from || "/";

  const [mode, setMode] = useState("login");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  // Login fields
  const [identifier, setIdentifier] = useState("vaishnavi");
  const [password, setPassword] = useState("demo1234");

  // Register fields
  const [regUsername, setRegUsername] = useState("");
  const [regDisplay, setRegDisplay] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regBio, setRegBio] = useState("");
  const [regGenres, setRegGenres] = useState(["Sci-Fi", "Thriller"]);

  if (isAuthenticated) {
    return <Navigate to={redirectTo} replace />;
  }

  const toggleGenre = (g) => {
    setRegGenres((prev) =>
      prev.includes(g) ? prev.filter((item) => item !== g) : [...prev, g]
    );
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(identifier, password);
      showToast("Welcome back to CineTwin!");
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await register({
        username: regUsername,
        display_name: regDisplay || regUsername,
        email: regEmail,
        password: regPassword,
        bio: regBio,
        favorite_genres: regGenres,
        preferred_languages: ["English", "Hindi"],
      });
      showToast("Account created! Welcome to CineTwin.");
      navigate("/", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (userHandle) => {
    setMode("login");
    setIdentifier(userHandle);
    setPassword("demo1234");
    setError("");
  };

  return (
    <div className="auth-page">
      <section className="auth-showcase">
        <div className="brand-logo" style={{ fontSize: "1.6rem" }}>
          <span className="brand-mark">
            <Clapperboard size={19} />
          </span>
          <span className="brand-text">
            Cine<span>Twin</span>
          </span>
        </div>

        <div style={{ maxWidth: 560, position: "relative", zIndex: 2 }}>
          <div className="hero-kicker" style={{ marginBottom: 20 }}>
            <Sparkles size={13} /> Social Movie Discovery Platform
          </div>
          <h1>Movies hit harder when you pick them together.</h1>
          <p style={{ color: "var(--text-secondary)", fontSize: "1.06rem", lineHeight: 1.65, margin: "0 0 32px" }}>
            Explore cinematic recommendations, swap personal movie picks with friends, and build{" "}
            <strong style={{ color: "#fff" }}>Twin Playlists</strong> — shared watchlists where two friends suggest, vote, comment, and approve movie night together.
          </p>

          <div style={{ display: "grid", gap: 16 }}>
            <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
              <span className="icon-btn" style={{ background: "var(--accent-soft)", color: "#ff6b72" }}>
                <HeartHandshake size={18} />
              </span>
              <div>
                <strong style={{ display: "block" }}>Twin Playlists</strong>
                <small style={{ color: "var(--text-secondary)" }}>
                  Collaborative Suggested → Approved by both → Watching → Watched workflow
                </small>
              </div>
            </div>
            <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
              <span className="icon-btn" style={{ background: "var(--info-soft)", color: "#38bdf8" }}>
                <Users size={18} />
              </span>
              <div>
                <strong style={{ display: "block" }}>Friends & Personal Notes</strong>
                <small style={{ color: "var(--text-secondary)" }}>
                  Private recommendations with custom messages & live notifications
                </small>
              </div>
            </div>
            <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
              <span className="icon-btn" style={{ background: "var(--success-soft)", color: "#4ade80" }}>
                <Film size={18} />
              </span>
              <div>
                <strong style={{ display: "block" }}>Transparent Taste Matching</strong>
                <small style={{ color: "var(--text-secondary)" }}>
                  Content-based recommendations driven by your genres, ratings & watchlist
                </small>
              </div>
            </div>
          </div>
        </div>

        <small style={{ color: "var(--text-muted)" }}>
          CineTwin is an original portfolio project with legal trailer embeds and no unauthorized streaming.
        </small>
      </section>

      <section className="auth-form-side">
        <div className="auth-card">
          <div style={{ display: "flex", gap: 8, marginBottom: 24 }}>
            <button
              type="button"
              className={`btn ${mode === "login" ? "btn-primary" : "btn-secondary"}`}
              style={{ flex: 1 }}
              onClick={() => { setMode("login"); setError(""); }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={`btn ${mode === "register" ? "btn-primary" : "btn-secondary"}`}
              style={{ flex: 1 }}
              onClick={() => { setMode("register"); setError(""); }}
            >
              Create Account
            </button>
          </div>

          {error && (
            <div
              role="alert"
              style={{
                background: "var(--accent-soft)",
                border: "1px solid var(--accent)",
                color: "#ffb4b8",
                padding: "10px 13px",
                borderRadius: 8,
                fontSize: "0.86rem",
                marginBottom: 16,
              }}
            >
              {error}
            </div>
          )}

          {mode === "login" ? (
            <form onSubmit={handleLogin} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <div className="field">
                <label htmlFor="login-id">Email or Username</label>
                <input
                  id="login-id"
                  className="input"
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="vaishnavi@cinetwin.dev"
                  required
                  autoComplete="username"
                />
              </div>

              <div className="field">
                <label htmlFor="login-pw">Password</label>
                <input
                  id="login-pw"
                  type="password"
                  className="input"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  required
                  autoComplete="current-password"
                />
              </div>

              <button type="submit" className="btn btn-primary btn-lg" disabled={submitting}>
                {submitting ? "Signing in..." : "Sign In to CineTwin"}
              </button>

              <div className="demo-chip-box">
                <strong style={{ color: "#fff", display: "block", marginBottom: 8 }}>
                  Try a demo account (password: <code>demo1234</code>):
                </strong>
                <div className="chip-row">
                  {["vaishnavi", "aarav", "maya", "rohan"].map((u) => (
                    <button
                      type="button"
                      key={u}
                      className={`chip selectable ${identifier === u ? "selected" : ""}`}
                      onClick={() => fillDemo(u)}
                    >
                      @{u}
                    </button>
                  ))}
                </div>
              </div>
            </form>
          ) : (
            <form onSubmit={handleRegister} style={{ display: "flex", flexDirection: "column", gap: 13 }}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                <div className="field">
                  <label htmlFor="reg-username">Username</label>
                  <input
                    id="reg-username"
                    className="input"
                    value={regUsername}
                    onChange={(e) => setRegUsername(e.target.value)}
                    placeholder="alex_movies"
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="reg-display">Display Name</label>
                  <input
                    id="reg-display"
                    className="input"
                    value={regDisplay}
                    onChange={(e) => setRegDisplay(e.target.value)}
                    placeholder="Alex Rao"
                    required
                  />
                </div>
              </div>

              <div className="field">
                <label htmlFor="reg-email">Email</label>
                <input
                  id="reg-email"
                  type="email"
                  className="input"
                  value={regEmail}
                  onChange={(e) => setRegEmail(e.target.value)}
                  placeholder="you@example.com"
                  required
                />
              </div>

              <div className="field">
                <label htmlFor="reg-pw">Password (min 6 chars)</label>
                <input
                  id="reg-pw"
                  type="password"
                  className="input"
                  value={regPassword}
                  onChange={(e) => setRegPassword(e.target.value)}
                  minLength={6}
                  required
                />
              </div>

              <div className="field">
                <label htmlFor="reg-bio">Short Bio (optional)</label>
                <input
                  id="reg-bio"
                  className="input"
                  value={regBio}
                  onChange={(e) => setRegBio(e.target.value)}
                  placeholder="Love Nolan sci-fi and cozy rom-coms..."
                />
              </div>

              <div className="field">
                <label>Favorite Genres (powers your AI recommendations)</label>
                <div className="chip-row">
                  {GENRE_OPTIONS.map((g) => (
                    <button
                      type="button"
                      key={g}
                      className={`chip selectable ${regGenres.includes(g) ? "selected" : ""}`}
                      onClick={() => toggleGenre(g)}
                    >
                      {g}
                    </button>
                  ))}
                </div>
              </div>

              <button type="submit" className="btn btn-primary btn-lg" disabled={submitting} style={{ marginTop: 4 }}>
                {submitting ? "Creating account..." : "Create My Account"}
              </button>
            </form>
          )}
        </div>
      </section>
    </div>
  );
}
