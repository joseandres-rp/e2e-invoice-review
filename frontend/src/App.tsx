import { useEffect, useReducer, useState } from 'react'

import { AppTitle } from '@/components/AppTitle'
import { AuthorFooter } from '@/components/AuthorFooter'
import { DocumentPreview } from '@/components/DocumentPreview'
import { DocumentReview } from '@/components/DocumentReview'
import { ErrorAlert } from '@/components/ErrorAlert'
import { FileDropzone } from '@/components/FileDropzone'
import { HistoryList } from '@/components/HistoryList'
import { HowItWorks } from '@/components/HowItWorks'
import { SampleList } from '@/components/SampleList'
import { SelectedFile } from '@/components/SelectedFile'
import { Button } from '@/components/ui/button'
import { documentFileUrl, errorText, processDocument } from '@/lib/api'
import { fileProblem } from '@/lib/file'
import { cn } from '@/lib/utils'
import type { DocumentResult, ProcessingEvent, Progress } from '@/lib/types'

type State =
  | { step: 'welcome'; error: string | null }
  | { step: 'selected'; file: File; fileUrl: string; error: string | null; progress: Progress | null }
  | { step: 'processing'; file: File; fileUrl: string; progress: Progress | null }
  | { step: 'done'; result: DocumentResult }
  | { step: 'history' }

type Action =
  | { type: 'choose'; file: File; fileUrl: string }
  | { type: 'process'; file: File; fileUrl: string }
  | { type: 'progress'; event: ProcessingEvent }
  | { type: 'show'; result: DocumentResult }
  | { type: 'fail'; file: File; fileUrl: string; error: string }
  | { type: 'history' }
  | { type: 'reset' }

const PREVIEW_LAYOUT = 'grid items-start gap-6 lg:grid-cols-2'

const INITIAL_STATE: State = { step: 'welcome', error: null }

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case 'choose': {
      const { file, fileUrl } = action
      const problem = fileProblem(file)
      return problem
        ? { step: 'welcome', error: problem }
        : { step: 'selected', file, fileUrl, error: null, progress: null }
    }
    case 'process':
      return { step: 'processing', file: action.file, fileUrl: action.fileUrl, progress: null }
    case 'progress':
      return state.step === 'processing'
        ? { ...state, progress: nextProgress(state.progress, action.event) }
        : state
    case 'show':
      return { step: 'done', result: action.result }
    case 'fail':
      return {
        step: 'selected',
        file: action.file,
        fileUrl: action.fileUrl,
        error: action.error,
        // Keep the steps, so the screen shows where it stopped.
        progress: 'progress' in state ? state.progress : null,
      }
    case 'history':
      return { step: 'history' }
    case 'reset':
      return INITIAL_STATE
  }
}

function nextProgress(progress: Progress | null, event: ProcessingEvent): Progress | null {
  if (event.event === 'steps') return { steps: event.steps, started: [] }
  if (event.event === 'step' && progress) {
    return { ...progress, started: [...progress.started, event.name] }
  }
  return progress
}

export default function App() {
  const [state, dispatch] = useReducer(reducer, INITIAL_STATE)
  const [hasUnsavedReview, setHasUnsavedReview] = useState(false)
  const reset = () => dispatch({ type: 'reset' })
  const show = (result: DocumentResult) => dispatch({ type: 'show', result })

  // Also ask before the tab is closed or reloaded.
  useEffect(() => {
    if (!hasUnsavedReview) return
    const ask = (event: Event) => event.preventDefault()
    window.addEventListener('beforeunload', ask)
    return () => window.removeEventListener('beforeunload', ask)
  }, [hasUnsavedReview])

  function leave(action: Action) {
    if (hasUnsavedReview && !window.confirm('Leave without saving your changes?')) return
    dispatch(action)
  }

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
      show(await processDocument(file, (event) => dispatch({ type: 'progress', event })))
    } catch (error) {
      dispatch({ type: 'fail', file, fileUrl, error: errorText(error) })
    }
  }

  const hasPreview = fileUrl !== null || state.step === 'done'

  return (
    <div
      className={cn(
        'mx-auto flex min-h-svh w-full max-w-3xl flex-col px-4',
        hasPreview && 'max-w-6xl',
      )}
    >
      <main
        className={cn(
          'flex flex-1 flex-col gap-8 py-12',
          state.step === 'welcome' && 'justify-center',
        )}
      >
        <header className="flex flex-wrap items-start justify-between gap-4">
          <AppTitle />
          <nav aria-label="Main" className="flex gap-2">
            <Button
              variant={state.step === 'history' ? 'ghost' : 'secondary'}
              aria-current={state.step === 'history' ? undefined : 'page'}
              disabled={state.step === 'processing'}
              onClick={() => leave({ type: 'reset' })}
            >
              New document
            </Button>
            <Button
              variant={state.step === 'history' ? 'secondary' : 'ghost'}
              aria-current={state.step === 'history' ? 'page' : undefined}
              disabled={state.step === 'processing'}
              onClick={() => leave({ type: 'history' })}
            >
              History
            </Button>
          </nav>
        </header>

        {state.step === 'welcome' && (
          <>
            <HowItWorks />
            <FileDropzone onChoose={choose} />
            <SampleList onChoose={choose} />
          </>
        )}

        {(state.step === 'selected' || state.step === 'processing') && (
          <div className={PREVIEW_LAYOUT}>
            <DocumentPreview url={state.fileUrl} fileName={state.file.name} />
            <div className="space-y-4">
              <SelectedFile
                file={state.file}
                progress={state.progress}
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
            <DocumentReview result={state.result} onUnsavedChange={setHasUnsavedReview} />
          </div>
        )}

        {state.step === 'history' && <HistoryList onOpen={show} />}

        {state.step === 'welcome' && state.error && <ErrorAlert message={state.error} />}
      </main>
      <AuthorFooter />
    </div>
  )
}
