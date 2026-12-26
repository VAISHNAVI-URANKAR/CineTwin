import React, { useEffect, useRef, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { Bell, Clapperboard, LogOut, Menu, Search, User, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import Avatar from "./Avatar";

const NAV_ITEMS = [
  { to: "/", label: "Home", end: true },
  { to: "/search", label: "Explore" },
  { to: "/twin-playlists", label: "Twin Playlists" },
  { to: "/recommendations", label: "Recommendations" },
  { to: "/friends", label: "Friends" },
  { to: "/watchlist", label: "Watchlist" },
];

export default function Navbar() {
  const { user, unreadCount, logout } = useAuth();
  const navigate = useNavigate();
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const dropdownRef = useRef(null);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    const onClickOutside = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <>
      <header className={`navbar ${scrolled ? "scrolled" : ""}`}>
        <div className="nav-left">
          <Link to="/" className="brand-logo" onClick={() => setMobileOpen(false)}>
            <span className="brand-mark">
              <Clapperboard size={18} />
            </span>
            <span className="brand-text">
              Cine<span>Twin</span>
            </span>
          </Link>

          <nav className="nav-links" aria-label="Primary">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="nav-right">
          <Link to="/search" className="icon-btn" aria-label="Search movies" title="Search movies">
            <Search size={18} />
          </Link>

          <Link to="/notifications" className="icon-btn" aria-label="Notifications" title="Notifications">
            <Bell size={18} />
            {unreadCount > 0 && (
              <span className="badge-dot">{unreadCount > 9 ? "9+" : unreadCount}</span>
            )}
          </Link>

          <div className="user-menu-wrap" ref={dropdownRef}>
            <button
              type="button"
              className="nav-avatar-btn"
              onClick={() => setMenuOpen((o) => !o)}
              aria-expanded={menuOpen}
              aria-haspopup="menu"
            >
              <Avatar user={user} size={30} />
              <span className="nav-username">{user?.display_name?.split(" ")[0]}</span>
            </button>

            {menuOpen && (
              <div className="user-dropdown" role="menu">
                <div className="dropdown-header">
                  <strong>{user?.display_name}</strong>
                  <small>@{user?.username}</small>
                </div>
                <button
                  type="button"
                  className="dropdown-item"
                  onClick={() => {
                    setMenuOpen(false);
                    navigate("/profile");
                  }}
                >
                  <User size={16} /> Profile & Taste
                </button>
                <button
                  type="button"
                  className="dropdown-item"
                  onClick={() => {
                    setMenuOpen(false);
                    navigate("/notifications");
                  }}
                >
                  <Bell size={16} /> Notifications ({unreadCount})
                </button>
                <button type="button" className="dropdown-item danger" onClick={handleLogout}>
                  <LogOut size={16} /> Sign Out
                </button>
              </div>
            )}
          </div>

          <button
            type="button"
            className="icon-btn mobile-menu-btn"
            onClick={() => setMobileOpen((o) => !o)}
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
      </header>

      {mobileOpen && (
        <nav className="mobile-drawer" aria-label="Mobile navigation">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
              onClick={() => setMobileOpen(false)}
            >
              {item.label}
            </NavLink>
          ))}
          <NavLink
            to="/profile"
            className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            onClick={() => setMobileOpen(false)}
          >
            Profile & Preferences
          </NavLink>
        </nav>
      )}
    </>
  );
}
