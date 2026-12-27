import { Badge } from '@/components/ui/badge'
import { STATUS_LABELS } from '@/lib/labels'
import type { ReviewStatus } from '@/lib/types'

const VARIANTS = {
  pending: 'outline',
  approved: 'default',
  rejected: 'destructive',
} as const

export function StatusBadge({ status }: { status: ReviewStatus }) {
  return <Badge variant={VARIANTS[status]}>{STATUS_LABELS[status]}</Badge>
}
