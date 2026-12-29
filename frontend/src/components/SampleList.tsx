import { useEffect, useRef, useState } from 'react'
import { ChevronRightIcon, FileCheckIcon, FileWarningIcon, ReceiptTextIcon } from 'lucide-react'

import { ErrorAlert } from '@/components/ErrorAlert'
import { Spinner } from '@/components/ui/spinner'
import { errorText, loadSample } from '@/lib/api'
import { CORRECT_INVOICE, FUEL_RECEIPT, WRONG_TOTAL, type Sample } from '@/lib/samples'

const SAMPLES = [
  { icon: FileWarningIcon, sample: WRONG_TOTAL },
  { icon: FileCheckIcon, sample: CORRECT_INVOICE },
  { icon: ReceiptTextIcon, sample: FUEL_RECEIPT },
]

type Props = {
  onChoose: (file: File) => void
}

export function SampleList({ onChoose }: Props) {
  const [loading, setLoading] = useState<Sample | null>(null)
  const [error, setError] = useState<string | null>(null)
  const request = useRef<AbortController | null>(null)

  // Leaving the screen cancels the download, so a late file never replaces the next screen.
  useEffect(() => () => request.current?.abort(), [])

  async function choose(sample: Sample) {
    const controller = new AbortController()
    request.current = controller
    setLoading(sample)
    setError(null)
    try {
      const file = await loadSample(sample, controller.signal)
      if (!controller.signal.aborted) onChoose(file)
    } catch (reason) {
      if (controller.signal.aborted) return
      setError(errorText(reason))
      setLoading(null)
    }
  }

  return (
    <section aria-labelledby="samples-title" className="space-y-2">
      <h2 id="samples-title" className="font-medium">
        No document at hand? Try a fictional one.
      </h2>
      <ul className="divide-y">
        {SAMPLES.map(({ icon: Icon, sample }) => (
          <li key={sample.fileName}>
            <button
              type="button"
              disabled={loading !== null}
              onClick={() => void choose(sample)}
              className="group flex w-full cursor-pointer items-center gap-3 rounded-lg py-3 text-left outline-none focus-visible:ring-3 focus-visible:ring-ring/50 disabled:cursor-default disabled:opacity-50"
            >
              <Icon aria-hidden className="size-5 shrink-0 text-muted-foreground" />
              <span className="min-w-0 flex-1">
                <span className="block font-medium underline-offset-4 group-enabled:group-hover:underline">
                  {sample.title}
                </span>
                <span className="block text-sm text-muted-foreground">{sample.description}</span>
              </span>
              {loading === sample ? (
                <Spinner className="size-4 shrink-0" />
              ) : (
                <ChevronRightIcon aria-hidden className="size-4 shrink-0 text-muted-foreground" />
              )}
            </button>
          </li>
        ))}
      </ul>
      <p className="text-sm text-muted-foreground">
        Everyone shares these samples. An invoice someone already processed today is marked as a
        duplicate.
      </p>
      {error && <ErrorAlert message={error} />}
    </section>
  )
}
