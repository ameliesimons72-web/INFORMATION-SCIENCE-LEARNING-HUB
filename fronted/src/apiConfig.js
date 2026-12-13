const configuredApiBaseUrl = import.meta.env.VITE_API_BASE_URL;
const apiBaseUrl =
  configuredApiBaseUrl ??
  (import.meta.env.DEV ? "http://127.0.0.1:8000" : "");

export const API_BASE_URL = apiBaseUrl.replace(/\/+$/, "");
