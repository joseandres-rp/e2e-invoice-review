import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { WelcomePage } from '@/components/WelcomePage'
import { appUrlError } from '@/lib/env'
import '@/index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>{appUrlError ? <p role="alert">{appUrlError}</p> : <WelcomePage />}</StrictMode>,
)
