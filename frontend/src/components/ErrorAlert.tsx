import { CircleAlertIcon } from 'lucide-react'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { SIGN_IN_EXPIRED } from '@/lib/api'

export function ErrorAlert({ message }: { message: string }) {
  return (
    <Alert variant="destructive">
      <CircleAlertIcon />
      <AlertDescription>
        {message}
        {message === SIGN_IN_EXPIRED && (
          <>
            {' '}
            {/* In a new tab, so unsaved changes stay on this screen. */}
            <a href="/" target="_blank" rel="noreferrer">
              Sign in (opens a new tab)
            </a>
          </>
        )}
      </AlertDescription>
    </Alert>
  )
}
