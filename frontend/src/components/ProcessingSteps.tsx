import { CheckIcon, CircleIcon, CircleXIcon, MinusIcon } from 'lucide-react'

import { Spinner } from '@/components/ui/spinner'
import { cn } from '@/lib/utils'
import type { Progress } from '@/lib/types'

type StepStatus = 'waiting' | 'running' | 'done' | 'skipped' | 'failed'

const STATUS_TEXT: Record<StepStatus, string> = {
  waiting: 'waiting',
  running: 'in progress',
  done: 'done',
  skipped: 'not needed',
  failed: 'failed',
}

type Props = {
  progress: Progress
  hasFailed: boolean
}

export function ProcessingSteps({ progress, hasFailed }: Props) {
  const { steps, started } = progress
  const currentName = started.at(-1)
  const currentIndex = steps.findIndex((step) => step.name === currentName)

  function statusOf(name: string, index: number): StepStatus {
    if (name === currentName) return hasFailed ? 'failed' : 'running'
    if (index > currentIndex) return 'waiting'
    return started.includes(name) ? 'done' : 'skipped'
  }

  return (
    <div className="space-y-3">
      <ol aria-label="Progress" className="space-y-2">
        {steps.map((step, index) => {
          const status = statusOf(step.name, index)
          return (
            <li
              key={step.name}
              aria-current={status === 'running' ? 'step' : undefined}
              className={cn(
                'flex items-center gap-2.5 text-muted-foreground',
                status === 'running' && 'font-medium text-foreground',
                status === 'done' && 'text-foreground',
                status === 'failed' && 'font-medium text-destructive',
              )}
            >
              <StatusIcon status={status} />
              {step.label}
              <span className="sr-only">, {STATUS_TEXT[status]}</span>
            </li>
          )
        })}
      </ol>
      {currentName === 'connect' && !hasFailed && (
        <p className="text-sm text-muted-foreground">
          If the database was asleep, waking it can take a minute.
        </p>
      )}
      <p role="status" className="sr-only">
        {!hasFailed && steps[currentIndex]?.label}
      </p>
    </div>
  )
}

function StatusIcon({ status }: { status: StepStatus }) {
  const className = 'size-4 shrink-0'
  switch (status) {
    case 'running':
      return <Spinner aria-hidden className={className} />
    case 'done':
      return <CheckIcon aria-hidden className={className} />
    case 'skipped':
      return <MinusIcon aria-hidden className={className} />
    case 'failed':
      return <CircleXIcon aria-hidden className={className} />
    case 'waiting':
      return <CircleIcon aria-hidden className={cn(className, 'opacity-40')} />
  }
}
