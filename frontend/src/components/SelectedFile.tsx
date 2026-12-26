import { FileTextIcon } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardFooter } from '@/components/ui/card'
import { Spinner } from '@/components/ui/spinner'
import { formatFileSize } from '@/lib/format'

type Props = {
  file: File
  isProcessing: boolean
  hasFailed: boolean
  onProcess: () => void
  onReset: () => void
}

export function SelectedFile({ file, isProcessing, hasFailed, onProcess, onReset }: Props) {
  return (
    <Card>
      <CardContent className="flex items-center gap-3">
        <FileTextIcon aria-hidden className="size-8 shrink-0 text-muted-foreground" />
        <div className="min-w-0">
          <p className="truncate font-medium" title={file.name}>
            {file.name}
          </p>
          <p className="text-muted-foreground">{formatFileSize(file.size)}</p>
        </div>
      </CardContent>
      <CardFooter className="flex-wrap gap-2">
        <Button size="lg" onClick={onProcess} disabled={isProcessing}>
          {isProcessing && <Spinner aria-hidden />}
          {isProcessing ? 'Processing…' : hasFailed ? 'Try again' : 'Process document'}
        </Button>
        <Button size="lg" variant="outline" onClick={onReset} disabled={isProcessing}>
          Choose another file
        </Button>
        <p role="status" className="basis-full text-muted-foreground empty:hidden">
          {isProcessing && 'This usually takes about 10 seconds.'}
        </p>
      </CardFooter>
    </Card>
  )
}
