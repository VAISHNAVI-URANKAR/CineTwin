import React, { useState } from "react";
import { Save, Sparkles, Upload } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import Avatar, { AVATAR_PRESETS, getPresetBackground } from "../components/Avatar";

const ALL_GENRES = [
  "Action", "Adventure", "Animation", "Comedy", "Crime", "Drama",
  "Horror", "Mystery", "Romance", "Sci-Fi", "Thriller",
];
const ALL_LANGUAGES = ["English", "Hindi", "Korean", "Japanese", "French", "Spanish"];

export default function ProfilePage() {
  const { user, stats, setUser, setStats } = useAuth();
  const { showToast } = useToast();

  const [username, setUsername] = useState(user?.username || "");
  const [displayName, setDisplayName] = useState(user?.display_name || "");
  const [bio, setBio] = useState(user?.bio || "");
  const [avatarUrl, setAvatarUrl] = useState(user?.avatar_url || "preset:crimson");
  const [favGenres, setFavGenres] = useState(user?.favorite_genres || []);
  const [prefLangs, setPrefLangs] = useState(user?.preferred_languages || ["English"]);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);

  const toggleItem = (list, setList, value) => {
    setList(list.includes(value) ? list.filter((i) => i !== value) : [...list, value]);
  };

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    setUploading(true);
    try {
      const data = await apiRequest("/api/auth/avatar", { method: "POST", body: formData });
      setAvatarUrl(data.avatar_url);
      setUser(data.user);
      showToast("Profile picture uploaded!");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setUploading(false);
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const data = await apiRequest("/api/auth/profile", {
        method: "PUT",
        body: {
          username,
          display_name: displayName,
          bio,
          avatar_url: avatarUrl,
          favorite_genres: favGenres,
          preferred_languages: prefLangs,
        },
      });
      setUser(data.user);
      setStats(data.stats);
      showToast("Profile & taste preferences saved!");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">Profile & Taste Preferences</h1>
          <p className="page-subtitle">
            Customize your profile and tell CineTwin what you love so your content-based recommendations stay sharp.
          </p>
        </div>
      </div>

      {stats && (
        <div className="stat-grid" style={{ marginBottom: 24 }}>
          <div className="stat-box"><strong>{stats.watchlist_count}</strong><span>Watchlist</span></div>
          <div className="stat-box"><strong>{stats.watched_count}</strong><span>Watched</span></div>
          <div className="stat-box"><strong>{stats.friends_count}</strong><span>Friends</span></div>
          <div className="stat-box"><strong>{stats.playlists_count}</strong><span>Twin Playlists</span></div>
          <div className="stat-box"><strong>{stats.recommendations_sent}</strong><span>Sent Picks</span></div>
          <div className="stat-box"><strong>{stats.recommendations_received}</strong><span>Received Picks</span></div>
        </div>
      )}

      <form onSubmit={handleSave} className="surface-card" style={{ display: "flex", flexDirection: "column", gap: 22, maxWidth: 820 }}>
        {/* Avatar Section */}
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 20 }}>
          <Avatar user={{ ...user, display_name: displayName, avatar_url: avatarUrl }} size={82} />
          <div style={{ flex: 1, minWidth: 220 }}>
            <strong style={{ display: "block", marginBottom: 8 }}>Profile Picture</strong>
            <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
              <label className="btn btn-secondary btn-sm" style={{ cursor: "pointer" }}>
                <Upload size={14} /> {uploading ? "Uploading..." : "Upload Photo"}
                <input type="file" accept="image/*" hidden onChange={handleUpload} />
              </label>
              {AVATAR_PRESETS.map((preset) => (
                <button
                  type="button"
                  key={preset}
                  onClick={() => setAvatarUrl(preset)}
                  aria-label={`Select ${preset}`}
                  style={{
                    width: 28,
                    height: 28,
                    borderRadius: "50%",
                    background: getPresetBackground(preset),
                    border: avatarUrl === preset ? "2px solid #fff" : "2px solid transparent",
                  }}
                />
              ))}
            </div>
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 14 }}>
          <div className="field">
            <label htmlFor="prof-display">Display Name</label>
            <input id="prof-display" className="input" value={displayName} onChange={(e) => setDisplayName(e.target.value)} required />
          </div>
          <div className="field">
            <label htmlFor="prof-username">Username</label>
            <input id="prof-username" className="input" value={username} onChange={(e) => setUsername(e.target.value)} required />
          </div>
        </div>

        <div className="field">
          <label htmlFor="prof-bio">Bio</label>
          <textarea id="prof-bio" className="textarea" value={bio} onChange={(e) => setBio(e.target.value)} maxLength={300} />
        </div>

        <div className="field">
          <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <Sparkles size={14} color="var(--accent)" /> Favorite Genres (40% of recommendation score)
          </label>
          <div className="chip-row">
            {ALL_GENRES.map((g) => (
              <button
                type="button"
                key={g}
                className={`chip selectable ${favGenres.includes(g) ? "selected" : ""}`}
                onClick={() => toggleItem(favGenres, setFavGenres, g)}
              >
                {g}
              </button>
            ))}
          </div>
        </div>

        <div className="field">
          <label>Preferred Languages (10% of recommendation score)</label>
          <div className="chip-row">
            {ALL_LANGUAGES.map((l) => (
              <button
                type="button"
                key={l}
                className={`chip selectable ${prefLangs.includes(l) ? "selected" : ""}`}
                onClick={() => toggleItem(prefLangs, setPrefLangs, l)}
              >
                {l}
              </button>
            ))}
          </div>
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end" }}>
          <button type="submit" className="btn btn-primary btn-lg" disabled={saving}>
            <Save size={16} /> {saving ? "Saving..." : "Save Changes"}
          </button>
        </div>
      </form>
    </div>
  );
}
