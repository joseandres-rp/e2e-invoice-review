import { ClipboardCheckIcon, FileUpIcon, ScanSearchIcon } from 'lucide-react'

const STEPS = [
  {
    icon: FileUpIcon,
    title: 'Upload a document',
    description:
      'One invoice or receipt, as a PDF or image. It can be in English, Dutch, German, or French.',
  },
  {
    icon: ScanSearchIcon,
    title: 'We read and check it',
    description:
      'AI detects the document type and reads the details. Fixed rules then check the VAT IDs and totals.',
  },
  {
    icon: ClipboardCheckIcon,
    title: 'Review and decide',
    description:
      'Correct what was misread, confirm the ledger account, then approve or reject. It stays in the history until the end of the day.',
  },
]

export function HowItWorks() {
  return (
    <section aria-label="How it works">
      <ol className="grid gap-6 sm:grid-cols-3">
        {STEPS.map(({ icon: Icon, title, description }, index) => (
          <li key={title} className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 sm:block sm:space-y-2">
            <Icon aria-hidden className="size-5 translate-y-0.5 text-muted-foreground" />
            <h2 className="font-medium">
              {index + 1}. {title}
            </h2>
            <p className="col-start-2 text-sm text-muted-foreground">{description}</p>
          </li>
        ))}
      </ol>
    </section>
  )
}
