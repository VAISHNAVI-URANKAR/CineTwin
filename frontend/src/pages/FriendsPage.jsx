import React, { useCallback, useEffect, useState } from "react";
import { Check, Search, UserCheck, UserMinus, UserPlus, Users, X } from "lucide-react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";
import Avatar from "../components/Avatar";

export default function FriendsPage() {
  const { showToast } = useToast();
  const [tab, setTab] = useState("friends");
  const [friends, setFriends] = useState([]);
  const [requests, setRequests] = useState({ incoming: [], outgoing: [] });
  const [users, setUsers] = useState([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);

  const loadAll = useCallback(async () => {
    try {
      const [frData, reqData, usrData] = await Promise.all([
        apiRequest("/api/social/friends"),
        apiRequest("/api/social/requests"),
        apiRequest(`/api/social/users?q=${encodeURIComponent(query)}`),
      ]);
      setFriends(frData.friends || []);
      setRequests(reqData);
      setUsers(usrData.users || []);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [query, showToast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const sendRequest = async (receiverId) => {
    try {
      const data = await apiRequest("/api/social/requests", {
        method: "POST",
        body: { receiver_id: receiverId },
      });
      showToast(data.message);
      loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const respondRequest = async (reqId, action) => {
    try {
      const data = await apiRequest(`/api/social/requests/${reqId}/respond`, {
        method: "POST",
        body: { action },
      });
      showToast(data.message, action === "accept" ? "success" : "info");
      loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const cancelRequest = async (reqId) => {
    try {
      await apiRequest(`/api/social/requests/${reqId}`, { method: "DELETE" });
      showToast("Friend request cancelled.", "info");
      loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const removeFriend = async (friendId, name) => {
    if (!window.confirm(`Remove ${name} from your friends list?`)) return;
    try {
      await apiRequest(`/api/social/friends/${friendId}`, { method: "DELETE" });
      showToast(`${name} removed from friends.`, "info");
      loadAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">Friends</h1>
          <p className="page-subtitle">
            Connect with friends to swap personal recommendations and collaborate on Twin Playlists.
          </p>
        </div>
      </div>

      <div className="tabs-bar">
        <button type="button" className={`tab-btn ${tab === "friends" ? "active" : ""}`} onClick={() => setTab("friends")}>
          <UserCheck size={15} /> My Friends <span className="tab-count">{friends.length}</span>
        </button>
        <button type="button" className={`tab-btn ${tab === "requests" ? "active" : ""}`} onClick={() => setTab("requests")}>
          <Users size={15} /> Requests{" "}
          <span className="tab-count">{requests.incoming.length + requests.outgoing.length}</span>
        </button>
        <button type="button" className={`tab-btn ${tab === "discover" ? "active" : ""}`} onClick={() => setTab("discover")}>
          <Search size={15} /> Find Users
        </button>
      </div>

      {loading ? (
        <div className="spinner-center"><div className="spinner" /></div>
      ) : tab === "friends" ? (
        friends.length === 0 ? (
          <div className="empty-state">
            <Users size={36} />
            <h3>No friends yet</h3>
            <p>Search for users in the Find Users tab to send your first friend request.</p>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => setTab("discover")}>
              Find Users
            </button>
          </div>
        ) : (
          <div className="cards-grid-3">
            {friends.map((f) => (
              <div key={f.id} className="surface-card interactive" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <Avatar user={f} size={48} />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <Link to={`/friends/${f.id}`} style={{ fontWeight: 700, fontSize: "1.02rem", display: "block" }}>
                      {f.display_name}
                    </Link>
                    <small style={{ color: "var(--text-muted)" }}>@{f.username}</small>
                  </div>
                  {f.taste && <span className="match-pill">{f.taste.compatibility_score}% Match</span>}
                </div>

                {f.bio && <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--text-secondary)" }}>{f.bio}</p>}

                <div className="chip-row">
                  {f.favorite_genres?.slice(0, 3).map((g) => (
                    <span key={g} className="chip">{g}</span>
                  ))}
                </div>

                <div style={{ display: "flex", gap: 8, marginTop: "auto" }}>
                  <Link to={`/friends/${f.id}`} className="btn btn-secondary btn-sm" style={{ flex: 1 }}>
                    View Profile
                  </Link>
                  <button
                    type="button"
                    className="btn btn-danger btn-sm"
                    onClick={() => removeFriend(f.id, f.display_name)}
                    title="Remove friend"
                  >
                    <UserMinus size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )
      ) : tab === "requests" ? (
        <div style={{ display: "grid", gap: 28 }}>
          <section>
            <h2 style={{ fontFamily: "var(--font-display)", fontSize: "1.2rem", margin: "0 0 12px" }}>
              Incoming Requests ({requests.incoming.length})
            </h2>
            {requests.incoming.length === 0 ? (
              <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>No incoming friend requests right now.</p>
            ) : (
              <div className="cards-grid-2">
                {requests.incoming.map((r) => (
                  <div key={r.id} className="surface-card" style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap" }}>
                    <Avatar user={r.user} size={46} />
                    <div style={{ flex: 1, minWidth: 160 }}>
                      <strong style={{ display: "block" }}>{r.user.display_name}</strong>
                      <small style={{ color: "var(--text-muted)" }}>@{r.user.username}</small>
                      {r.taste?.shared_genres?.length > 0 && (
                        <div style={{ fontSize: "0.78rem", color: "#4ade80", marginTop: 2 }}>
                          Shared taste: {r.taste.shared_genres.join(", ")}
                        </div>
                      )}
                    </div>
                    <div style={{ display: "flex", gap: 8 }}>
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => respondRequest(r.id, "accept")}>
                        <Check size={14} /> Accept
                      </button>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => respondRequest(r.id, "reject")}>
                        <X size={14} /> Decline
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section>
            <h2 style={{ fontFamily: "var(--font-display)", fontSize: "1.2rem", margin: "0 0 12px" }}>
              Sent Requests ({requests.outgoing.length})
            </h2>
            {requests.outgoing.length === 0 ? (
              <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>No outgoing pending requests.</p>
            ) : (
              <div className="cards-grid-2">
                {requests.outgoing.map((r) => (
                  <div key={r.id} className="surface-card" style={{ display: "flex", alignItems: "center", gap: 14 }}>
                    <Avatar user={r.user} size={42} />
                    <div style={{ flex: 1 }}>
                      <strong style={{ display: "block" }}>{r.user.display_name}</strong>
                      <small style={{ color: "var(--text-muted)" }}>@{r.user.username} • Pending</small>
                    </div>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => cancelRequest(r.id)}>
                      Cancel
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      ) : (
        <div>
          <div style={{ position: "relative", maxWidth: 460, marginBottom: 22 }}>
            <input
              className="input"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search users by name or @username..."
              style={{ paddingLeft: 38 }}
            />
            <Search size={16} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }} />
          </div>

          <div className="cards-grid-3">
            {users.map((u) => (
              <div key={u.id} className="surface-card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <Avatar user={u} size={44} />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <Link to={`/friends/${u.id}`} style={{ fontWeight: 700, display: "block" }}>{u.display_name}</Link>
                    <small style={{ color: "var(--text-muted)" }}>@{u.username}</small>
                  </div>
                  {u.taste && <span className="match-pill">{u.taste.compatibility_score}%</span>}
                </div>

                {u.bio && <p style={{ margin: 0, fontSize: "0.84rem", color: "var(--text-secondary)" }}>{u.bio}</p>}

                <div style={{ marginTop: "auto", display: "flex", gap: 8 }}>
                  {u.relationship === "friend" ? (
                    <span className="status-badge status-accepted" style={{ flex: 1, justifyContent: "center", padding: "7px 12px" }}>
                      <UserCheck size={14} /> Friends
                    </span>
                  ) : u.relationship === "request_sent" ? (
                    <button type="button" className="btn btn-secondary btn-sm" style={{ flex: 1 }} onClick={() => cancelRequest(u.request_id)}>
                      Request Sent (Cancel)
                    </button>
                  ) : u.relationship === "request_received" ? (
                    <button type="button" className="btn btn-primary btn-sm" style={{ flex: 1 }} onClick={() => respondRequest(u.request_id, "accept")}>
                      <Check size={14} /> Accept Request
                    </button>
                  ) : (
                    <button type="button" className="btn btn-primary btn-sm" style={{ flex: 1 }} onClick={() => sendRequest(u.id)}>
                      <UserPlus size={14} /> Add Friend
                    </button>
                  )}
                  <Link to={`/friends/${u.id}`} className="btn btn-ghost btn-sm">Profile</Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
