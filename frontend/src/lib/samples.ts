// Copies of files in `samples/generated/`. `no-inline` keeps such small files out of the code.
import correctInvoiceUrl from '@/assets/samples/02-nl-happy-compact.pdf?no-inline'
import wrongTotalUrl from '@/assets/samples/08-en-total-mismatch.pdf?no-inline'
import fuelReceiptUrl from '@/assets/samples/13-nl-fuel-receipt.png?no-inline'

export type Sample = {
  title: string
  description: string
  fileName: string
  url: string
}

export const WRONG_TOTAL: Sample = {
  title: 'Invoice with a wrong total',
  description: 'English PDF. See how a mistake is caught.',
  fileName: '08-en-total-mismatch.pdf',
  url: wrongTotalUrl,
}

export const CORRECT_INVOICE: Sample = {
  title: 'Correct invoice',
  description: 'Dutch PDF. Ready to approve.',
  fileName: '02-nl-happy-compact.pdf',
  url: correctInvoiceUrl,
}

export const FUEL_RECEIPT: Sample = {
  title: 'Fuel receipt',
  description: 'Dutch photo. Receipts have their own rules.',
  fileName: '13-nl-fuel-receipt.png',
  url: fuelReceiptUrl,
}
