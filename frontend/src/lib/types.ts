/** The parts of the API's `DocumentResponse` this app uses. Amounts are decimal strings. */
export type DocumentType = 'invoice' | 'receipt' | 'other'

export type CheckStatus = 'passed' | 'failed' | 'not_checked'

export type ValidationCheck = {
  name: string
  status: CheckStatus
  message: string
}

export type FinancialDocument = {
  document_type: DocumentType
  supplier: { name: string | null }
  document_number: string | null
  issue_date: string | null
  currency: string | null
  total: string | null
}

export type DocumentResult = {
  file_name: string
  classification: { document_type: DocumentType; reason: string }
  document: FinancialDocument | null
  checks: ValidationCheck[]
  ledger: { account: string; account_name: string; reason: string } | null
}
