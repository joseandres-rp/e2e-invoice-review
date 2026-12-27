import { CircleXIcon, TriangleAlertIcon } from 'lucide-react'

import { CHECK_LABELS } from '@/lib/labels'
import type { ValidationCheck } from '@/lib/types'

export function CheckList({ checks }: { checks: ValidationCheck[] }) {
  const failed = checks.filter((check) => check.status === 'failed')
  const errors = failed.filter((check) => check.severity === 'error')
  const warnings = failed.filter((check) => check.severity === 'warning')
  const others = checks.filter((check) => check.status !== 'failed')

  return (
    <div className="space-y-3">
      {failed.length === 0 && <p>No problems found.</p>}
      {failed.length > 0 && (
        <ul className="space-y-3">
          {[...errors, ...warnings].map((check) => (
            <li key={check.name} className="flex gap-2.5">
              {check.severity === 'error' ? (
                <CircleXIcon aria-hidden className="mt-0.5 size-4 shrink-0 text-destructive" />
              ) : (
                <TriangleAlertIcon aria-hidden className="mt-0.5 size-4 shrink-0 text-amber-600" />
              )}
              <div className="min-w-0 wrap-anywhere">
                <p className="font-medium">
                  <span className="sr-only">
                    {check.severity === 'error' ? 'Error: ' : 'Warning: '}
                  </span>
                  {labelOf(check)}
                </p>
                <p className="text-muted-foreground">{check.message}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
      {others.length > 0 && (
        <details className="text-muted-foreground">
          <summary className="cursor-pointer">{summarize(others)}</summary>
          <ul className="mt-2 space-y-1 pl-4">
            {others.map((check) => (
              <li key={check.name}>
                {labelOf(check)}: {check.message}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}

function labelOf(check: ValidationCheck): string {
  return CHECK_LABELS[check.name] ?? check.name
}

function summarize(checks: ValidationCheck[]): string {
  const passed = checks.filter((check) => check.status === 'passed').length
  const skipped = checks.length - passed
  const text = `${passed} ${passed === 1 ? 'check' : 'checks'} passed`
  return skipped > 0 ? `${text}, ${skipped} not checked` : text
}
