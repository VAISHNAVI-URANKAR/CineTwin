import React, { useState } from "react";

const PRESET_GRADIENTS = {
  "preset:crimson": "linear-gradient(135deg, #e50914 0%, #831843 100%)",
  "preset:ocean": "linear-gradient(135deg, #0ea5e9 0%, #1e3a8a 100%)",
  "preset:violet": "linear-gradient(135deg, #a855f7 0%, #4c1d95 100%)",
  "preset:emerald": "linear-gradient(135deg, #10b981 0%, #065f46 100%)",
  "preset:amber": "linear-gradient(135deg, #f59e0b 0%, #9a3412 100%)",
  "preset:rose": "linear-gradient(135deg, #ec4899 0%, #881337 100%)",
};

export const AVATAR_PRESETS = Object.keys(PRESET_GRADIENTS);

export function getPresetBackground(avatarUrl) {
  return PRESET_GRADIENTS[avatarUrl] || "linear-gradient(135deg, #3f3f46 0%, #18181b 100%)";
}

export default function Avatar({ user, size = 38, className = "" }) {
  const [failed, setFailed] = useState(false);
  const name = user?.display_name || user?.username || "?";
  const initials = name
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const url = user?.avatar_url || "";
  const isImage = url && !url.startsWith("preset:") && !failed;

  if (isImage) {
    return (
      <img
        src={url}
        alt={name}
        className={`avatar ${className}`}
        style={{ width: size, height: size }}
        onError={() => setFailed(true)}
      />
    );
  }

  return (
    <span
      className={`avatar ${className}`}
      title={name}
      style={{
        width: size,
        height: size,
        fontSize: Math.max(11, Math.round(size * 0.36)),
        background: getPresetBackground(url),
      }}
    >
      {initials}
    </span>
  );
}
