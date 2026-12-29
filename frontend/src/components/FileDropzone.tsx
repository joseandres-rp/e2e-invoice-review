import { useEffect, useState, type ChangeEvent, type DragEvent } from 'react'
import { UploadIcon } from 'lucide-react'

import { ACCEPT } from '@/lib/file'
import { cn } from '@/lib/utils'

type Props = {
  onChoose: (file: File) => void
}

export function FileDropzone({ onChoose }: Props) {
  const [isDragging, setIsDragging] = useState(false)

  // A file dropped beside the area would otherwise replace the app with that file.
  useEffect(() => {
    const ignore = (event: Event) => event.preventDefault()
    window.addEventListener('dragover', ignore)
    window.addEventListener('drop', ignore)
    return () => {
      window.removeEventListener('dragover', ignore)
      window.removeEventListener('drop', ignore)
    }
  }, [])

  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    // Clear the input, so choosing the same file again still counts as a change.
    event.target.value = ''
    if (file) onChoose(file)
  }

  function handleDrop(event: DragEvent) {
    event.preventDefault()
    setIsDragging(false)
    const file = event.dataTransfer.files[0]
    if (file) onChoose(file)
  }

  return (
    <label
      onDragOver={() => setIsDragging(true)}
      onDragLeave={() => setIsDragging(false)}
      onDrop={handleDrop}
      className={cn(
        'flex cursor-pointer flex-col items-center gap-3 rounded-xl border-2 border-transparent bg-muted/60 px-6 py-14 text-center transition-colors hover:bg-muted has-focus-visible:border-ring has-focus-visible:ring-3 has-focus-visible:ring-ring/50',
        isDragging && 'border-primary bg-muted',
      )}
    >
      <input type="file" accept={ACCEPT} onChange={handleChange} className="sr-only" />
      <UploadIcon aria-hidden className="size-8 text-muted-foreground" />
      <span className="font-medium">Choose a file or drop it here</span>
      <span className="text-sm text-muted-foreground">PDF, PNG, or JPEG, up to 4 MB</span>
    </label>
  )
}
