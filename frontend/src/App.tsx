import { useEffect, useReducer } from 'react'
import { CircleAlertIcon } from 'lucide-react'

import { DocumentPreview } from '@/components/DocumentPreview'
import { FileDropzone } from '@/components/FileDropzone'
import { HistoryList } from '@/components/HistoryList'
import { HowItWorks } from '@/components/HowItWorks'
import { ResultSummary } from '@/components/ResultSummary'
import { SelectedFile } from '@/components/SelectedFile'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { documentFileUrl, errorText, processDocument } from '@/lib/api'
import { fileProblem } from '@/lib/file'
import { cn } from '@/lib/utils'
import type { DocumentResult } from '@/lib/types'

type State =
  | { step: 'welcome'; error: string | null }
  | { step: 'selected'; file: File; fileUrl: string; error: string | null }
  | { step: 'processing'; file: File; fileUrl: string }
  | { step: 'done'; result: DocumentResult }
  | { step: 'history' }

type Action =
  | { type: 'choose'; file: File; fileUrl: string }
  | { type: 'process'; file: File; fileUrl: string }
  | { type: 'show'; result: DocumentResult }
  | { type: 'fail'; file: File; fileUrl: string; error: string }
  | { type: 'history' }
  | { type: 'reset' }

const PREVIEW_LAYOUT = 'grid items-start gap-6 lg:grid-cols-2'

const INITIAL_STATE: State = { step: 'welcome', error: null }

function reducer(_state: State, action: Action): State {
  switch (action.type) {
    case 'choose': {
      const { file, fileUrl } = action
      const problem = fileProblem(file)
      return problem
        ? { step: 'welcome', error: problem }
        : { step: 'selected', file, fileUrl, error: null }
    }
    case 'process':
      return { step: 'processing', file: action.file, fileUrl: action.fileUrl }
    case 'show':
      return { step: 'done', result: action.result }
    case 'fail':
      return { step: 'selected', file: action.file, fileUrl: action.fileUrl, error: action.error }
    case 'history':
      return { step: 'history' }
    case 'reset':
      return INITIAL_STATE
  }
}

export default function App() {
  const [state, dispatch] = useReducer(reducer, INITIAL_STATE)
  const reset = () => dispatch({ type: 'reset' })
  const show = (result: DocumentResult) => dispatch({ type: 'show', result })

  function choose(file: File) {
    dispatch({ type: 'choose', file, fileUrl: URL.createObjectURL(file) })
  }

  // Free the memory behind the preview once its file is no longer shown.
  const fileUrl = 'fileUrl' in state ? state.fileUrl : null
  useEffect(() => {
    if (fileUrl) return () => URL.revokeObjectURL(fileUrl)
  }, [fileUrl])

  async function process(file: File, fileUrl: string) {
    dispatch({ type: 'process', file, fileUrl })
    try {
      show(await processDocument(file))
    } catch (error) {
      dispatch({ type: 'fail', file, fileUrl, error: errorText(error) })
    }
  }

  const hasPreview = fileUrl !== null || state.step === 'done'

  return (
    <main
      className={cn(
        'mx-auto flex min-h-svh w-full max-w-3xl flex-col gap-8 px-4 py-12',
        state.step === 'welcome' && 'justify-center',
        hasPreview && 'max-w-6xl',
      )}
    >
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 flex-1 basis-80 space-y-2">
          <h1 className="text-3xl font-semibold tracking-tight">Invoice Review</h1>
          <p className="text-muted-foreground">
            Turn a supplier invoice or receipt into checked data, ready for a person to review.
          </p>
        </div>
        <nav aria-label="Main" className="flex gap-2">
          <Button
            variant={state.step === 'history' ? 'ghost' : 'secondary'}
            aria-current={state.step === 'history' ? undefined : 'page'}
            disabled={state.step === 'processing'}
            onClick={reset}
          >
            New document
          </Button>
          <Button
            variant={state.step === 'history' ? 'secondary' : 'ghost'}
            aria-current={state.step === 'history' ? 'page' : undefined}
            disabled={state.step === 'processing'}
            onClick={() => dispatch({ type: 'history' })}
          >
            History
          </Button>
        </nav>
      </header>

      {state.step === 'welcome' && (
        <>
          <HowItWorks />
          <FileDropzone onChoose={choose} />
        </>
      )}

      {(state.step === 'selected' || state.step === 'processing') && (
        <div className={PREVIEW_LAYOUT}>
          <DocumentPreview url={state.fileUrl} fileName={state.file.name} />
          <div className="space-y-4">
            <SelectedFile
              file={state.file}
              isProcessing={state.step === 'processing'}
              hasFailed={state.step === 'selected' && state.error !== null}
              onProcess={() => void process(state.file, state.fileUrl)}
              onReset={reset}
            />
            {state.step === 'selected' && state.error && <ErrorAlert message={state.error} />}
          </div>
        </div>
      )}

      {state.step === 'done' && (
        <div className={PREVIEW_LAYOUT}>
          <DocumentPreview
            url={documentFileUrl(state.result.id)}
            fileName={state.result.file_name}
          />
          <ResultSummary result={state.result} onReset={reset} />
        </div>
      )}

      {state.step === 'history' && <HistoryList onOpen={show} />}

      {state.step === 'welcome' && state.error && <ErrorAlert message={state.error} />}
    </main>
  )
}

function ErrorAlert({ message }: { message: string }) {
  return (
    <Alert variant="destructive">
      <CircleAlertIcon />
      <AlertDescription>{message}</AlertDescription>
    </Alert>
  )
}
