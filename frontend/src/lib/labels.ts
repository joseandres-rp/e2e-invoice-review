import type { DocumentType, FieldName, Language, ReviewStatus } from '@/lib/types'

export const TYPE_LABELS: Record<DocumentType, string> = {
  invoice: 'Invoice',
  receipt: 'Receipt',
  other: 'Not supported',
}

export const LANGUAGE_LABELS: Record<Language, string> = {
  en: 'English',
  nl: 'Dutch',
  de: 'German',
  fr: 'French',
}

export const STATUS_LABELS: Record<ReviewStatus, string> = {
  pending: 'To review',
  approved: 'Approved',
  rejected: 'Rejected',
}

export const CHECK_LABELS: Record<string, string> = {
  vendor_name: 'Supplier name',
  vendor_vat_id: 'Supplier VAT ID',
  customer_name: 'Customer name',
  customer_vat_id: 'Customer VAT ID',
  invoice_number: 'Invoice number',
  invoice_date: 'Invoice date',
  due_date: 'Due date',
  merchant_name: 'Merchant',
  transaction_date: 'Date',
  currency: 'Currency',
  vat_amount: 'VAT',
  total_amount: 'Total',
  invoice_total: 'Subtotal plus VAT',
  receipt_total: 'Subtotal plus VAT',
  duplicate: 'Duplicate invoice',
  purchase_order: 'Purchase order',
  conflict: 'Different readings',
  confidence: 'Reading confidence',
}

export type FieldConfig = {
  name: FieldName
  label: string
  type?: 'date' | 'number'
}

export const AMOUNT_FIELDS = new Set<string>(['subtotal', 'total_tax', 'total'])

const AMOUNTS: FieldConfig[] = [
  { name: 'currency', label: 'Currency' },
  { name: 'subtotal', label: 'Subtotal', type: 'number' },
  { name: 'total_tax', label: 'VAT', type: 'number' },
  { name: 'total', label: 'Total', type: 'number' },
]

export const INVOICE_FIELDS: FieldConfig[] = [
  { name: 'supplier_name', label: 'Supplier' },
  { name: 'supplier_vat_id', label: 'Supplier VAT ID' },
  { name: 'customer_name', label: 'Customer' },
  { name: 'customer_vat_id', label: 'Customer VAT ID' },
  { name: 'document_number', label: 'Invoice number' },
  { name: 'purchase_order', label: 'Purchase order' },
  { name: 'issue_date', label: 'Invoice date', type: 'date' },
  { name: 'due_date', label: 'Due date', type: 'date' },
  ...AMOUNTS,
]

export const RECEIPT_FIELDS: FieldConfig[] = [
  { name: 'supplier_name', label: 'Merchant' },
  { name: 'issue_date', label: 'Date', type: 'date' },
  ...AMOUNTS,
]
