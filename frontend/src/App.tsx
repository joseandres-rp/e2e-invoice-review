import { useReducer } from 'react'
import { CircleAlertIcon } from 'lucide-react'

import { FileDropzone } from '@/components/FileDropzone'
import { HowItWorks } from '@/components/HowItWorks'
import { ResultSummary } from '@/components/ResultSummary'
import { SelectedFile } from '@/components/SelectedFile'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { ApiError, processDocument } from '@/lib/api'
import { fileProblem } from '@/lib/file'
import { cn } from '@/lib/utils'
import type { DocumentResult } from '@/lib/types'

type State =
  | { step: 'welcome'; error: string | null }
  | { step: 'selected'; file: File; error: string | null }
  | { step: 'processing'; file: File }
  | { step: 'done'; result: DocumentResult }

type Action =
  | { type: 'choose'; file: File }
  | { type: 'process'; file: File }
  | { type: 'succeed'; result: DocumentResult }
  | { type: 'fail'; file: File; error: string }
  | { type: 'reset' }

const INITIAL_STATE: State = { step: 'welcome', error: null }

function reducer(_state: State, action: Action): State {
  switch (action.type) {
    case 'choose': {
      const problem = fileProblem(action.file)
      return problem
        ? { step: 'welcome', error: problem }
        : { step: 'selected', file: action.file, error: null }
    }
    case 'process':
      return { step: 'processing', file: action.file }
    case 'succeed':
      return { step: 'done', result: action.result }
    case 'fail':
      return { step: 'selected', file: action.file, error: action.error }
    case 'reset':
      return INITIAL_STATE
  }
}

export default function App() {
  const [state, dispatch] = useReducer(reducer, INITIAL_STATE)
  const reset = () => dispatch({ type: 'reset' })

  async function process(file: File) {
    dispatch({ type: 'process', file })
    try {
      dispatch({ type: 'succeed', result: await processDocument(file) })
    } catch (error) {
      const message = error instanceof ApiError ? error.message : 'Something went wrong.'
      dispatch({ type: 'fail', file, error: message })
    }
  }

  return (
    <main
      className={cn(
        'mx-auto flex min-h-svh w-full flex-col justify-center gap-6 px-4 py-12',
        state.step === 'welcome' ? 'max-w-3xl gap-8' : 'max-w-xl',
      )}
    >
      <header className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight">Invoice Review</h1>
        <p className="text-muted-foreground">
          Turn a supplier invoice or receipt into checked data, ready for a person to review.
        </p>
      </header>

      {state.step === 'welcome' && (
        <>
          <HowItWorks />
          <FileDropzone onChoose={(file) => dispatch({ type: 'choose', file })} />
        </>
      )}

      {(state.step === 'selected' || state.step === 'processing') && (
        <SelectedFile
          file={state.file}
          isProcessing={state.step === 'processing'}
          hasFailed={state.step === 'selected' && state.error !== null}
          onProcess={() => void process(state.file)}
          onReset={reset}
        />
      )}

      {state.step === 'done' && <ResultSummary result={state.result} onReset={reset} />}

      {'error' in state && state.error && (
        <Alert variant="destructive">
          <CircleAlertIcon />
          <AlertDescription>{state.error}</AlertDescription>
        </Alert>
      )}
    </main>
  )
}
