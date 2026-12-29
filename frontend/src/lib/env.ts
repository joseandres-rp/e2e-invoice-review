/** The only place that reads environment values. */
export const API_BASE_URL = String(import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

// In the hosted app this is empty, because the API and the screens share one address.
const isValid = API_BASE_URL === '' ? import.meta.env.PROD : URL.canParse(API_BASE_URL)

export const envError = isValid
  ? null
  : 'VITE_API_BASE_URL is missing or not a valid URL. Copy frontend/.env.example to frontend/.env and restart Vite.'

/** Where "Sign in" on the public welcome page leads. The app itself doesn't use it. */
export const APP_URL = String(import.meta.env.VITE_APP_URL ?? '')

export const appUrlError = /^https?:\/\//.test(APP_URL) && URL.canParse(APP_URL)
  ? null
  : 'VITE_APP_URL is missing or not a valid URL. Copy it from frontend/.env.example to frontend/.env and restart Vite.'
