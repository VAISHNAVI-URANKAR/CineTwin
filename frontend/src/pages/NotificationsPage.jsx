import React, { useCallback, useEffect, useState } from "react";
import { Bell, CheckCheck, Heart, ListPlus, MessageSquare, Send, UserPlus } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { apiRequest, formatLocalTime } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import Avatar from "../components/Avatar";

function getNotifIcon(type) {
  if (type.includes("friend")) return <UserPlus size={16} color="#38bdf8" />;
  if (type.includes("recommendation")) return <Send size={16} color="#fbbf24" />;
  if (type.includes("like")) return <Heart size={16} color="#e50914" />;
  if (type.includes("comment")) return <MessageSquare size={16} color="#c084fc" />;
  if (type.includes("playlist")) return <ListPlus size={16} color="#4ade80" />;
  return <Bell size={16} />;
}

export default function NotificationsPage() {
  const { setUnreadCount } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadNotifications = useCallback(async () => {
    try {
      const data = await apiRequest("/api/notifications");
      setItems(data.notifications || []);
      setUnreadCount(data.unread_count || 0);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [setUnreadCount, showToast]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const markReadAndOpen = async (n) => {
    try {
      if (!n.is_read) {
        await apiRequest(`/api/notifications/${n.id}/read`, { method: "PATCH" });
        setItems((prev) => prev.map((item) => (item.id === n.id ? { ...item, is_read: true } : item)));
        setUnreadCount((c) => Math.max(0, c - 1));
      }
      if (n.link_path) navigate(n.link_path);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const markAllRead = async () => {
    try {
      await apiRequest("/api/notifications/read-all", { method: "POST" });
      setItems((prev) => prev.map((item) => ({ ...item, is_read: true })));
      setUnreadCount(0);
      showToast("All notifications marked as read.");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">Notifications</h1>
          <p className="page-subtitle">
            Stay up to date with friend requests, movie recommendations, Twin Playlist invites, likes, and comments.
          </p>
        </div>
        {items.some((n) => !n.is_read) && (
          <button type="button" className="btn btn-secondary btn-sm" onClick={markAllRead}>
            <CheckCheck size={15} /> Mark All Read
          </button>
        )}
      </div>

      {loading ? (
        <div className="spinner-center"><div className="spinner" /></div>
      ) : items.length === 0 ? (
        <div className="empty-state">
          <Bell size={36} />
          <h3>You're all caught up!</h3>
          <p>New friend requests, recommendations, and Twin Playlist activity will appear here.</p>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {items.map((n) => (
            <button
              type="button"
              key={n.id}
              onClick={() => markReadAndOpen(n)}
              className="surface-card interactive"
              style={{
                width: "100%",
                textAlign: "left",
                display: "flex",
                alignItems: "center",
                gap: 14,
                padding: "16px 20px",
                borderColor: n.is_read ? "var(--border-subtle)" : "var(--accent)",
                background: n.is_read ? "var(--bg-elevated)" : "rgba(229, 9, 20, 0.08)",
              }}
            >
              {n.actor ? <Avatar user={n.actor} size={42} /> : <span className="icon-btn">{getNotifIcon(n.type)}</span>}
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  {getNotifIcon(n.type)}
                  <strong style={{ fontSize: "0.96rem" }}>{n.title}</strong>
                  {!n.is_read && <span className="chip" style={{ background: "var(--accent)", color: "#fff", padding: "1px 8px", fontSize: "0.68rem" }}>New</span>}
                </div>
                <p style={{ margin: "4px 0 2px", color: "var(--text-secondary)", fontSize: "0.86rem" }}>{n.message}</p>
                <small style={{ color: "var(--text-muted)", fontSize: "0.74rem" }}>{formatLocalTime(n.created_at)}</small>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
