import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [unreadCount, setUnreadCount] = useState(0);

  const refreshUnread = useCallback(async () => {
    try {
      const data = await apiRequest("/api/notifications/unread-count");
      setUnreadCount(data.unread_count || 0);
    } catch {
      // ignore if signed out
    }
  }, []);

  const refreshMe = useCallback(async () => {
    try {
      const data = await apiRequest("/api/auth/me");
      setUser(data.user);
      setStats(data.stats);
      await refreshUnread();
    } catch {
      setUser(null);
      setStats(null);
      setUnreadCount(0);
    } finally {
      setLoading(false);
    }
  }, [refreshUnread]);

  useEffect(() => {
    refreshMe();
  }, [refreshMe]);

  // Poll unread notification badge gently every 25 seconds while signed in
  useEffect(() => {
    if (!user) return undefined;
    const timer = setInterval(refreshUnread, 25000);
    return () => clearInterval(timer);
  }, [user, refreshUnread]);

  const login = async (identifier, password) => {
    const data = await apiRequest("/api/auth/login", {
      method: "POST",
      body: { identifier, password },
    });
    setUser(data.user);
    setStats(data.stats);
    await refreshUnread();
    return data;
  };

  const register = async (payload) => {
    const data = await apiRequest("/api/auth/register", {
      method: "POST",
      body: payload,
    });
    setUser(data.user);
    setStats(data.stats);
    setUnreadCount(0);
    return data;
  };

  const logout = async () => {
    try {
      await apiRequest("/api/auth/logout", { method: "POST" });
    } catch {
      // ignore network errors on logout
    }
    setUser(null);
    setStats(null);
    setUnreadCount(0);
  };

  const value = {
    user,
    stats,
    loading,
    unreadCount,
    isAuthenticated: Boolean(user),
    login,
    register,
    logout,
    refreshMe,
    refreshUnread,
    setUser,
    setStats,
    setUnreadCount,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
