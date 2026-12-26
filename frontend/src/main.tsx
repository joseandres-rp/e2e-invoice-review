import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import App from '@/App'
import { envError } from '@/lib/env'
import '@/index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>{envError ? <p role="alert">{envError}</p> : <App />}</StrictMode>,
)
