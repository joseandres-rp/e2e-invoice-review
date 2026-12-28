import { CorrectionEmailDialog } from '@/components/CorrectionEmailDialog'
import { RejectDialog } from '@/components/RejectDialog'
import { Button } from '@/components/ui/button'
import { formatDateTime } from '@/lib/format'
import type { DocumentResult } from '@/lib/types'

type Props = {
  result: DocumentResult
  hasChanges: boolean
  isBusy: boolean
  onSave: () => void
  onApprove: () => void
  onReject: (reason: string) => void
  onReopen: () => void
}

export function ReviewDecision({
  result,
  hasChanges,
  isBusy,
  onSave,
  onApprove,
  onReject,
  onReopen,
}: Props) {
  const correctionEmail = result.can_request_correction && (
    <CorrectionEmailDialog
      documentId={result.id}
      documentLanguage={result.classification.language}
      disabled={isBusy || hasChanges}
    />
  )

  if (result.status !== 'pending') {
    return (
      <div className="w-full space-y-3">
        <p className="wrap-anywhere">
          {result.status === 'approved' ? 'Approved' : 'Rejected'}
          {result.decided_at && ` on ${formatDateTime(result.decided_at)}`}
          {result.rejection_reason && `: ${result.rejection_reason}`}
        </p>
        <div className="flex flex-wrap gap-2">
          <Button size="lg" variant="outline" disabled={isBusy} onClick={onReopen}>
            Reopen
          </Button>
          {correctionEmail}
        </div>
      </div>
    )
  }

  const hint = hasChanges
    ? 'Save your changes to run the checks again.'
    : result.can_approve
      ? null
      : 'Correct the errors to approve this document, or reject it.'

  return (
    <div className="w-full space-y-3">
      <div className="flex flex-wrap gap-2">
        {hasChanges ? (
          <Button size="lg" disabled={isBusy} onClick={onSave}>
            Save and check again
          </Button>
        ) : (
          <Button size="lg" disabled={isBusy || !result.can_approve} onClick={onApprove}>
            Approve
          </Button>
        )}
        <RejectDialog disabled={isBusy || hasChanges} onReject={onReject} />
        {correctionEmail}
      </div>
      <p role="status" className="text-muted-foreground empty:hidden">
        {hint}
      </p>
    </div>
  )
}
