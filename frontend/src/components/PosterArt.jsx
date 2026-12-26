import React, { useState } from "react";

function hashString(str = "") {
  let h = 2166136261;
  for (let i = 0; i < str.length; i += 1) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return Math.abs(h);
}

function escapeLines(title = "", maxChars = 14) {
  const words = String(title).split(" ");
  const lines = [];
  let current = "";
  for (const w of words) {
    if ((current + " " + w).trim().length <= maxChars) {
      current = (current + " " + w).trim();
    } else {
      if (current) lines.push(current);
      current = w;
    }
    if (lines.length === 3) break;
  }
  if (current && lines.length < 3) lines.push(current);
  return lines;
}

/**
 * Renders a TMDB poster/backdrop image when available, with a gorgeous
 * custom cinematic SVG poster fallback so cards never look broken offline.
 */
export default function PosterArt({ movie, variant = "poster", className = "", style = {} }) {
  const [imgFailed, setImgFailed] = useState(false);
  if (!movie) return null;

  const src = variant === "backdrop" ? movie.backdrop_url || movie.poster_url : movie.poster_url;
  if (src && !imgFailed) {
    return (
      <img
        src={src}
        alt={movie.title}
        className={className}
        style={style}
        loading="lazy"
        onError={() => setImgFailed(true)}
      />
    );
  }

  const accent = movie.accent_color || "#e50914";
  const seed = hashString(movie.title);
  const cx = 18 + (seed % 64);
  const cy = 18 + ((seed >> 4) % 45);
  const primaryGenre = movie.genres?.[0] || "Cinema";
  const secondGenre = movie.genres?.[1] || "";
  const gradId = `ct-grad-${variant}-${movie.id || seed}`;
  const glowId = `ct-glow-${variant}-${movie.id || seed}`;

  if (variant === "backdrop") {
    return (
      <svg
        viewBox="0 0 1280 720"
        preserveAspectRatio="xMidYMid slice"
        className={className}
        style={{ width: "100%", height: "100%", ...style }}
        role="img"
        aria-label={movie.title}
      >
        <defs>
          <linearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#09090d" />
            <stop offset="52%" stopColor="#14141c" />
            <stop offset="100%" stopColor={accent} stopOpacity="0.6" />
          </linearGradient>
          <radialGradient id={glowId} cx={`${cx + 22}%`} cy={`${cy}%`} r="52%">
            <stop offset="0%" stopColor={accent} stopOpacity="0.58" />
            <stop offset="55%" stopColor={accent} stopOpacity="0.14" />
            <stop offset="100%" stopColor="#000" stopOpacity="0" />
          </radialGradient>
        </defs>
        <rect width="1280" height="720" fill={`url(#${gradId})`} />
        <rect width="1280" height="720" fill={`url(#${glowId})`} />
        <circle cx={780 + (seed % 280)} cy={180 + (seed % 180)} r={210} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="2" />
        <circle cx={780 + (seed % 280)} cy={180 + (seed % 180)} r={310} fill="none" stroke="rgba(255,255,255,0.04)" strokeWidth="1.5" />
        <line x1="0" y1="540" x2="1280" y2="300" stroke="rgba(255,255,255,0.05)" strokeWidth="1" />
      </svg>
    );
  }

  const lines = escapeLines(movie.title, 13);
  const startY = 365 - (lines.length - 1) * 34;

  return (
    <svg
      viewBox="0 0 320 480"
      preserveAspectRatio="xMidYMid slice"
      className={className}
      style={{ width: "100%", height: "100%", ...style }}
      role="img"
      aria-label={movie.title}
    >
      <defs>
        <linearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#0f0f14" />
          <stop offset="58%" stopColor="#1b1b24" />
          <stop offset="100%" stopColor={accent} stopOpacity="0.88" />
        </linearGradient>
        <radialGradient id={glowId} cx={`${cx}%`} cy={`${cy}%`} r="62%">
          <stop offset="0%" stopColor={accent} stopOpacity="0.62" />
          <stop offset="60%" stopColor={accent} stopOpacity="0.12" />
          <stop offset="100%" stopColor="#0a0a0d" stopOpacity="0" />
        </radialGradient>
      </defs>

      <rect width="320" height="480" fill={`url(#${gradId})`} />
      <rect width="320" height="480" fill={`url(#${glowId})`} />

      {/* Geometric theatrical lighting motif */}
      <circle
        cx={90 + (seed % 140)}
        cy={125 + ((seed >> 3) % 70)}
        r={84 + (seed % 26)}
        fill="none"
        stroke="rgba(255,255,255,0.14)"
        strokeWidth="1.6"
      />
      <circle
        cx={90 + (seed % 140)}
        cy={125 + ((seed >> 3) % 70)}
        r={52}
        fill={accent}
        fillOpacity="0.18"
      />
      <path
        d={`M0 ${250 + (seed % 40)} Q160 ${170 + (seed % 50)} 320 ${270 - (seed % 40)}`}
        fill="none"
        stroke="rgba(255,255,255,0.12)"
        strokeWidth="1.5"
      />

      {/* Bottom dark vignette for crisp title readability */}
      <rect x="0" y="210" width="320" height="270" fill="rgba(8,8,12,0.58)" />

      {/* Top genre label */}
      <text
        x="22"
        y="44"
        fill="rgba(255,255,255,0.72)"
        fontSize="11"
        fontWeight="700"
        letterSpacing="2.2"
        fontFamily="Inter, Arial, sans-serif"
      >
        {primaryGenre.toUpperCase()}
      </text>

      {/* Center movie title */}
      {lines.map((line, idx) => (
        <text
          key={idx}
          x="22"
          y={startY + idx * 36}
          fill="#ffffff"
          fontSize="30"
          fontWeight="800"
          fontFamily="Outfit, Inter, Arial, sans-serif"
        >
          {line}
        </text>
      ))}

      {/* Accent divider bar */}
      <rect x="22" y="424" width="42" height="3.5" rx="2" fill={accent} />

      {/* Footer metadata */}
      <text
        x="22"
        y="450"
        fill="rgba(255,255,255,0.78)"
        fontSize="12"
        fontWeight="600"
        fontFamily="Inter, Arial, sans-serif"
      >
        {movie.release_year} {secondGenre ? `• ${secondGenre}` : ""}
      </text>
      <text
        x="298"
        y="450"
        textAnchor="end"
        fill="rgba(255,255,255,0.55)"
        fontSize="10"
        fontWeight="700"
        letterSpacing="1.5"
        fontFamily="Inter, Arial, sans-serif"
      >
        {(movie.language || "EN").slice(0, 3).toUpperCase()}
      </text>
    </svg>
  );
}
