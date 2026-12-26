import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import ProtectedRoute from "./components/ProtectedRoute";
import { useAuth } from "./context/AuthContext";
import LandingAuthPage from "./pages/LandingAuthPage";
import HomePage from "./pages/HomePage";
import SearchPage from "./pages/SearchPage";
import WatchlistPage from "./pages/WatchlistPage";
import FriendsPage from "./pages/FriendsPage";
import FriendProfilePage from "./pages/FriendProfilePage";
import RecommendationsPage from "./pages/RecommendationsPage";
import TwinPlaylistsPage from "./pages/TwinPlaylistsPage";
import TwinPlaylistDetailPage from "./pages/TwinPlaylistDetailPage";
import NotificationsPage from "./pages/NotificationsPage";
import ProfilePage from "./pages/ProfilePage";

function AppShell({ children }) {
  return (
    <div className="app-shell">
      <Navbar />
      <main className="main-content">{children}</main>
      <footer className="footer">
        <span>
          <strong>CineTwin</strong> — Social movie discovery &amp; collaborative Twin Playlists.
        </span>
        <span>Built with React, Flask &amp; PostgreSQL / SQLite • Trailers via YouTube</span>
      </footer>
    </div>
  );
}

export default function App() {
  const { loading } = useAuth();

  if (loading) {
    return (
      <div className="spinner-center" style={{ minHeight: "100vh" }}>
        <div className="spinner" aria-label="Loading CineTwin" />
      </div>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={<LandingAuthPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppShell><HomePage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/search"
        element={
          <ProtectedRoute>
            <AppShell><SearchPage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/watchlist"
        element={
          <ProtectedRoute>
            <AppShell><WatchlistPage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/friends"
        element={
          <ProtectedRoute>
            <AppShell><FriendsPage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/friends/:userId"
        element={
          <ProtectedRoute>
            <AppShell><FriendProfilePage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/recommendations"
        element={
          <ProtectedRoute>
            <AppShell><RecommendationsPage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/twin-playlists"
        element={
          <ProtectedRoute>
            <AppShell><TwinPlaylistsPage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/twin-playlists/:playlistId"
        element={
          <ProtectedRoute>
            <AppShell><TwinPlaylistDetailPage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/notifications"
        element={
          <ProtectedRoute>
            <AppShell><NotificationsPage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/profile"
        element={
          <ProtectedRoute>
            <AppShell><ProfilePage /></AppShell>
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
