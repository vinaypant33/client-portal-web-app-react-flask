// Small fetch wrapper for the Flask API.
// - sends the session cookie (same origin) and the CSRF token on writes
// - turns error responses into ApiError with the server's field messages
// Plain JS on purpose: tested with node --test using an injected fetch.

export class ApiError extends Error {
  constructor(status, message, fields = {}, extra = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
    this.extra = extra;
  }
}

const UNSAFE = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export function createApi({ fetchImpl = globalThis.fetch, base = "/api" } = {}) {
  let csrfToken = null;

  async function request(method, path, body) {
    const headers = { Accept: "application/json" };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (UNSAFE.has(method) && csrfToken) headers["X-CSRF-Token"] = csrfToken;
    const res = await fetchImpl(base + path, {
      method,
      headers,
      credentials: "same-origin",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const isJson = (res.headers.get("content-type") || "").includes("application/json");
    const data = isJson ? await res.json() : null;
    if (!res.ok) {
      const { error, fields, ...extra } = data || {};
      throw new ApiError(res.status, error || `Request failed (${res.status})`, fields || {}, extra);
    }
    return data;
  }

  return {
    setCsrf(token) { csrfToken = token; },
    get csrf() { return csrfToken; },
    async login(email, password) {
      const me = await request("POST", "/auth/login", { email, password });
      csrfToken = me.csrf_token;
      return me;
    },
    async me() {
      const me = await request("GET", "/auth/me");
      csrfToken = me.csrf_token;
      return me;
    },
    logout: () => request("POST", "/auth/logout").finally(() => { csrfToken = null; }),
    tickets: (query = {}) => request("GET", "/tickets" + toQuery(query)),
    ticket: (id) => request("GET", `/tickets/${id}`),
    createTicket: (data) => request("POST", "/tickets", data),
    comment: (id, body, internal = false) => request("POST", `/tickets/${id}/comments`, { body, internal }),
    setStatus: (id, status) => request("POST", `/tickets/${id}/status`, { status }),
    updateTicket: (id, changes) => request("PATCH", `/tickets/${id}`, changes),
    notifications: (unread = false) => request("GET", "/notifications" + (unread ? "?unread=1" : "")),
    markRead: (ids) => request("POST", "/notifications/read", ids === "all" ? { all: true } : { ids }),
    summary: () => request("GET", "/reports/summary"),
    users: () => request("GET", "/admin/users"),
    createUser: (data) => request("POST", "/admin/users", data),
    updateUser: (id, changes) => request("PATCH", `/admin/users/${id}`, changes),
    organizations: () => request("GET", "/admin/organizations"),
    cannedResponses: () => request("GET", "/canned-responses"),
  };
}

export function toQuery(params) {
  const parts = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null && v !== "" && !(Array.isArray(v) && v.length === 0))
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(Array.isArray(v) ? v.join(",") : v)}`);
  return parts.length ? "?" + parts.join("&") : "";
}

export const api = createApi();
