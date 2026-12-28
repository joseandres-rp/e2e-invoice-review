import { useRef, useState } from 'react'

import { ErrorAlert } from '@/components/ErrorAlert'
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { Spinner } from '@/components/ui/spinner'
import { Textarea } from '@/components/ui/textarea'
import { draftCorrectionEmail, errorText } from '@/lib/api'
import { LANGUAGE_LABELS } from '@/lib/labels'
import type { CorrectionEmail, Language } from '@/lib/types'

type Props = {
  documentId: string
  documentLanguage: Language | null
  disabled: boolean
}

export function CorrectionEmailDialog({ documentId, documentLanguage, disabled }: Props) {
  const [language, setLanguage] = useState<Language>(documentLanguage ?? 'en')
  const [email, setEmail] = useState<CorrectionEmail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isCopied, setIsCopied] = useState(false)
  const request = useRef<AbortController>(null)

  /** Write a new draft. An earlier one that is still being written is dropped. */
  async function write(newLanguage: Language) {
    request.current?.abort()
    const { signal } = (request.current = new AbortController())
    setLanguage(newLanguage)
    setEmail(null)
    setError(null)
    setIsCopied(false)
    try {
      const draft = await draftCorrectionEmail(documentId, newLanguage, signal)
      if (!signal.aborted) setEmail(draft)
    } catch (reason) {
      if (!signal.aborted) setError(errorText(reason))
    }
  }

  function edit(changes: Partial<CorrectionEmail>) {
    if (email) setEmail({ ...email, ...changes })
    setIsCopied(false)
  }

  async function copy({ subject, body }: CorrectionEmail) {
    try {
      await navigator.clipboard.writeText(`${subject}\n\n${body}`)
      setError(null)
      setIsCopied(true)
    } catch {
      setError("The browser didn't allow copying. Select the text and copy it yourself.")
    }
  }

  return (
    <AlertDialog
      onOpenChange={(isOpen) => {
        if (isOpen) void write(documentLanguage ?? 'en')
        else request.current?.abort()
      }}
    >
      <AlertDialogTrigger
        disabled={disabled}
        render={
          <Button size="lg" variant="outline">
            Draft correction email
          </Button>
        }
      />
      <AlertDialogContent className="max-h-[90svh] overflow-y-auto data-[size=default]:max-w-[calc(100vw-2rem)] data-[size=default]:sm:max-w-xl">
        <AlertDialogHeader>
          <AlertDialogTitle>Correction email</AlertDialogTitle>
          <AlertDialogDescription>
            An AI draft that this app never sends. Compare it with the document first: a value can
            be missing only because the AI couldn&apos;t read it.
          </AlertDialogDescription>
        </AlertDialogHeader>

        <div className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="email-language">Language</Label>
            <NativeSelect
              id="email-language"
              className="w-full"
              value={language}
              aria-describedby="email-language-note"
              onChange={(event) => void write(event.target.value as Language)}
            >
              {Object.entries(LANGUAGE_LABELS).map(([code, name]) => (
                <NativeSelectOption key={code} value={code}>
                  {name}
                </NativeSelectOption>
              ))}
            </NativeSelect>
            <p id="email-language-note" className="text-xs text-muted-foreground">
              Changing the language writes a new draft and replaces your edits.
            </p>
          </div>

          {email && (
            <>
              <div className="space-y-1.5">
                <Label htmlFor="email-subject">Subject</Label>
                <Input
                  id="email-subject"
                  lang={language}
                  value={email.subject}
                  onChange={(event) => edit({ subject: event.target.value })}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="email-body">Message</Label>
                <Textarea
                  id="email-body"
                  lang={language}
                  className="max-h-[25svh] sm:max-h-[40svh]"
                  value={email.body}
                  onChange={(event) => edit({ body: event.target.value })}
                />
              </div>
            </>
          )}
          <p role="status" className="flex items-center gap-2 text-muted-foreground empty:hidden">
            {!email && !error && (
              <>
                <Spinner aria-hidden />
                Writing the draft…
              </>
            )}
            {isCopied && 'Copied. Paste it into your email program.'}
          </p>
          {error && <ErrorAlert message={error} />}
        </div>

        <AlertDialogFooter>
          <AlertDialogCancel>Close</AlertDialogCancel>
          {!email && error ? (
            <Button
              onClick={() => {
                // This button is replaced, so keep the keyboard focus inside the dialog.
                document.getElementById('email-language')?.focus()
                void write(language)
              }}
            >
              Try again
            </Button>
          ) : (
            <Button disabled={!email} onClick={() => email && void copy(email)}>
              Copy
            </Button>
          )}
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
