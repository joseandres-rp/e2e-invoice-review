/** The only place that reads environment values. */
export const API_BASE_URL = String(import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

// In the hosted app this is empty, because the API and the screens share one address.
const isValid = API_BASE_URL === '' ? import.meta.env.PROD : URL.canParse(API_BASE_URL)

export const envError = isValid
  ? null
  : 'VITE_API_BASE_URL is missing or not a valid URL. Copy frontend/.env.example to frontend/.env and restart Vite.'
