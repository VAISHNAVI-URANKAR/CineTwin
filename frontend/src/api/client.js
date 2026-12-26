// Clean up any legacy bearer token previously stored in localStorage.
// Authentication now relies exclusively on HttpOnly session cookies.
try {
  localStorage.removeItem("cinetwin_token");
} catch {
  // ignore storage errors
}

export async function apiRequest(path, options = {}) {
  const isFormData = options.body instanceof FormData;
  const headers = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(options.headers || {}),
  };

  const response = await fetch(path, {
    ...options,
    headers,
    credentials: "include",
    body: isFormData
      ? options.body
      : options.body !== undefined
        ? JSON.stringify(options.body)
        : undefined,
  });

  let data = null;
  const text = await response.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { message: text };
    }
  }

  if (!response.ok) {
    const err = new Error(data?.error || `Request failed (${response.status})`);
    err.status = response.status;
    err.data = data;
    throw err;
  }

  return data;
}

export function formatLocalTime(isoOrSqlTs) {
  if (!isoOrSqlTs) return "";
  const raw = String(isoOrSqlTs);
  // SQLite `datetime('now')` produces "YYYY-MM-DD HH:MM:SS" in UTC without a Z suffix.
  const normalized = raw.includes("T")
    ? (raw.endsWith("Z") || /[+-]\d\d:\d\d$/.test(raw) ? raw : `${raw}Z`)
    : `${raw.replace(" ", "T")}Z`;
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return raw.slice(0, 16).replace("T", " ");
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
