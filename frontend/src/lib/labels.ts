import type { DocumentType } from '@/lib/types'

export const TYPE_LABELS: Record<DocumentType, string> = {
  invoice: 'Invoice',
  receipt: 'Receipt',
  other: 'Not supported',
}
