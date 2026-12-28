/** The parts of the API's responses this app uses. Amounts are decimal strings. */
export type DocumentType = 'invoice' | 'receipt' | 'other'

/** The languages of the suppliers. */
export type Language = 'en' | 'nl' | 'de' | 'fr'

export type ReviewStatus = 'pending' | 'approved' | 'rejected'

export type ValidationCheck = {
  name: string
  status: 'passed' | 'failed' | 'not_checked'
  severity: 'error' | 'warning'
  message: string
}

/** The values a person can correct. */
export type ReviewFields = {
  supplier_name: string | null
  supplier_vat_id: string | null
  customer_name: string | null
  customer_vat_id: string | null
  document_number: string | null
  issue_date: string | null
  due_date: string | null
  purchase_order: string | null
  currency: string | null
  subtotal: string | null
  total_tax: string | null
  total: string | null
}

export type FieldName = keyof ReviewFields

export type DocumentResult = {
  id: string
  file_name: string
  classification: { document_type: DocumentType; reason: string; language: Language | null }
  document: { expense_category: string | null } | null
  checks: ValidationCheck[]
  ledger: { account: string; account_name: string; reason: string } | null
  status: ReviewStatus
  decided_at: string | null
  rejection_reason: string | null
  /** The values as read, then corrected. Empty when the document is not supported. */
  fields: ReviewFields | null
  original_fields: ReviewFields | null
  corrected_fields: FieldName[]
  /** What the second AI read. Empty for documents processed before it existed. */
  second_reading: ReviewFields | null
  /** Missed by Document Intelligence, so taken from the second reading. */
  filled_fields: FieldName[]
  /** Both found a value, but not the same one. */
  conflicts: FieldName[]
  ledger_account: string | null
  can_approve: boolean
  /** There is a problem that the supplier can fix. */
  can_request_correction: boolean
}

export type CorrectionEmail = { subject: string; body: string }

/** One line of the history. */
export type DocumentSummary = {
  id: string
  processed_at: string
  file_name: string
  document_type: DocumentType
  supplier_name: string | null
  currency: string | null
  total: string | null
  failed_checks: number
  status: ReviewStatus
  is_duplicate: boolean
}

export type LedgerAccount = {
  code: string
  name: string
  description: string
}

export type ProcessingStep = { name: string; label: string }

/** The steps of a document being processed, and the ones that have started. */
export type Progress = { steps: ProcessingStep[]; started: string[] }

/** One line of the response while a document is processed. */
export type ProcessingEvent =
  | { event: 'steps'; steps: ProcessingStep[] }
  | { event: 'step'; name: string }
  | { event: 'done'; document: DocumentResult }
  | { event: 'error'; code: string; message: string }
