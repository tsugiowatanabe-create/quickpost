import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const TOKEN_KEY = "blog_saas_token";

export const api = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 120000, // 記事生成で時間がかかるので長め
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (resp) => resp,
  (error) => {
    if (error?.response?.status === 401) {
      localStorage.removeItem(TOKEN_KEY);
      window.dispatchEvent(new CustomEvent("auth:unauthorized"));
    }
    return Promise.reject(error);
  }
);

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export const authApi = {
  register: (email, password) =>
    api.post("/auth/register", { email, password }).then((r) => r.data),
  login: (email, password) =>
    api.post("/auth/login", { email, password }).then((r) => r.data),
  me: () => api.get("/auth/me").then((r) => r.data),
};

export const accountApi = {
  cancelSubscription: (mode = "end_of_period") =>
    api
      .post("/account/subscription/cancel", { mode })
      .then((r) => r.data),
  deleteAccount: () => api.delete("/account").then((r) => r.data),
};

export const billingApi = {
  createCheckoutSession: (plan) =>
    api
      .post("/api/billing/create-checkout-session", { plan })
      .then((r) => r.data),
};

export const articlesApi = {
  list: (params = {}) => api.get("/articles", { params }).then((r) => r.data),
  get: (id) => api.get(`/articles/${id}`).then((r) => r.data),
  quota: () => api.get("/articles/quota").then((r) => r.data),
  generate: (payload) => api.post("/articles/generate", payload).then((r) => r.data),
  update: (id, payload) => api.patch(`/articles/${id}`, payload).then((r) => r.data),
  remove: (id) => api.delete(`/articles/${id}`).then((r) => r.data),
  publish: (id, payload = {}) =>
    api.post(`/articles/${id}/publish`, {
      status: payload.status || "publish",
      wp_site_id: payload.wp_site_id ?? null,
    }).then((r) => r.data),
  getDailyAutoPost: () =>
    api.get("/articles/daily-auto-post").then((r) => r.data),
  setDailyAutoPost: (payload) =>
    api.post("/articles/daily-auto-post", payload).then((r) => r.data),
  exportCsv: () =>
    api
      .get("/articles/export/csv", { responseType: "blob" })
      .then((r) => r.data),
  exportFormat: (id, format) =>
    api
      .get(`/articles/${id}/export`, { params: { format } })
      .then((r) => r.data),
};

export const wpSitesApi = {
  list: () => api.get("/wp-sites").then((r) => r.data),
  create: (payload) => api.post("/wp-sites", payload).then((r) => r.data),
  update: (id, payload) =>
    api.patch(`/wp-sites/${id}`, payload).then((r) => r.data),
  remove: (id) => api.delete(`/wp-sites/${id}`).then((r) => r.data),
  verify: (id) => api.post(`/wp-sites/${id}/verify`).then((r) => r.data),
};

export const calendarApi = {
  list: (params = {}) => api.get("/calendar", { params }).then((r) => r.data),
  get: (id) => api.get(`/calendar/${id}`).then((r) => r.data),
  create: (payload) => api.post("/calendar", payload).then((r) => r.data),
  update: (id, payload) =>
    api.patch(`/calendar/${id}`, payload).then((r) => r.data),
  remove: (id) => api.delete(`/calendar/${id}`).then((r) => r.data),
};

export const eyecatchApi = {
  list: () => api.get("/eyecatch").then((r) => r.data),
  upload: (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return api
      .post("/eyecatch", fd, { headers: { "Content-Type": "multipart/form-data" } })
      .then((r) => r.data);
  },
  remove: (id) => api.delete(`/eyecatch/${id}`).then((r) => r.data),
};

export const settingsApi = {
  read: () => api.get("/settings").then((r) => r.data),
  update: (payload) => api.put("/settings", payload).then((r) => r.data),
  verifyWordpress: () =>
    api.post("/settings/wordpress/verify").then((r) => r.data),
  convertTemplateToHtml: (text) =>
    api.post("/settings/templates/to-html", { text }).then((r) => r.data),
};

export const seoApi = {
  list: (params = {}) => api.get("/seo/keywords", { params }).then((r) => r.data),
  create: (payload) => api.post("/seo/keywords", payload).then((r) => r.data),
  remove: (id) => api.delete(`/seo/keywords/${id}`).then((r) => r.data),
  suggest: (seed, limit = 10) =>
    api.get("/seo/suggest", { params: { seed, limit } }).then((r) => r.data),
};

export const adminApi = {
  listUsers: (params = {}) => api.get("/admin/users", { params }).then((r) => r.data),
  updateUser: (id, payload) =>
    api.patch(`/admin/users/${id}`, payload).then((r) => r.data),
  stats: () => api.get("/admin/stats").then((r) => r.data),
  exportCsv: () =>
    api
      .get("/admin/articles/export/csv", { responseType: "blob" })
      .then((r) => r.data),
};

export function downloadBlob(blob, filename) {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}

export const apiBaseUrl = BASE_URL;
export const authTokenKey = TOKEN_KEY;

export const faqApi = {
  query: (question) => api.post("/faq/query", { question }).then((r) => r.data),
};

export function errorMessage(error, fallback = "エラーが発生しました") {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d) => `${d.loc?.slice(-1)?.[0] ?? ""}: ${d.msg}`)
      .join(" / ");
  }
  return error?.message || fallback;
}
