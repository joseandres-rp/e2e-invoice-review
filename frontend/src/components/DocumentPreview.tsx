import { ExternalLinkIcon } from 'lucide-react'

import { isImage } from '@/lib/file'

type Props = {
  url: string
  fileName: string
}

export function DocumentPreview({ url, fileName }: Props) {
  return (
    <section aria-label="Preview" className="min-w-0 space-y-2 lg:sticky lg:top-6">
      {isImage(fileName) ? (
        <img
          src={url}
          alt={`Preview of ${fileName}`}
          className="max-h-[45svh] w-full rounded-xl border bg-muted object-contain lg:max-h-[75svh]"
        />
      ) : (
        <iframe
          src={url}
          title={`Preview of ${fileName}`}
          className="h-[45svh] w-full rounded-xl border bg-muted lg:h-[75svh]"
        />
      )}
      {/* Phones often can't show a PDF inside a page. */}
      <a
        href={url}
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground underline underline-offset-4 hover:text-foreground"
      >
        Open in a new tab
        <ExternalLinkIcon aria-hidden className="size-3.5" />
      </a>
    </section>
  )
}
