import { FileTextIcon } from 'lucide-react'

import { ProcessingSteps } from '@/components/ProcessingSteps'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardFooter } from '@/components/ui/card'
import { formatFileSize } from '@/lib/format'
import type { Progress } from '@/lib/types'

type Props = {
  file: File
  progress: Progress | null
  isProcessing: boolean
  hasFailed: boolean
  onProcess: () => void
  onReset: () => void
}

export function SelectedFile({
  file,
  progress,
  isProcessing,
  hasFailed,
  onProcess,
  onReset,
}: Props) {
  return (
    <Card>
      <CardContent className="space-y-6">
        <div className="flex items-center gap-3">
          <FileTextIcon aria-hidden className="size-8 shrink-0 text-muted-foreground" />
          <div className="min-w-0">
            <p className="truncate font-medium" title={file.name}>
              {file.name}
            </p>
            <p className="text-muted-foreground">{formatFileSize(file.size)}</p>
          </div>
        </div>
        {progress && <ProcessingSteps progress={progress} hasFailed={hasFailed} />}
      </CardContent>
      <CardFooter className="flex-wrap gap-2">
        <Button size="lg" onClick={onProcess} disabled={isProcessing}>
          {isProcessing ? 'Processing…' : hasFailed ? 'Try again' : 'Process document'}
        </Button>
        <Button size="lg" variant="outline" onClick={onReset} disabled={isProcessing}>
          Choose another file
        </Button>
      </CardFooter>
    </Card>
  )
}
