/** The only place that reads environment values. */
export const API_BASE_URL = String(import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

export const envError = URL.canParse(API_BASE_URL)
  ? null
  : 'VITE_API_BASE_URL is missing or not a valid URL. Copy frontend/.env.example to frontend/.env and restart Vite.'
