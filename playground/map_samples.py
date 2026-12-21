"""Experiment: map a few corpus documents into the schemas and compare with the manifest.

Runs 5 live Document Intelligence analyze calls on fictional samples.
"""

import json
import sys
from decimal import Decimal
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_DIR / "backend"
SAMPLES_DIR = REPO_DIR / "samples" / "generated"
MANIFEST = REPO_DIR / "samples" / "manifest.json"

SAMPLE_FILES = [
    "01-en-happy-classic.pdf",
    "03-de-happy-modern.pdf",
    "11-fr-scan-quality.png",
    "12-en-two-page.pdf",
    "13-nl-fuel-receipt.png",
]

sys.path.insert(0, str(BACKEND_DIR))

from app.schemas.common import ExtractedField  # noqa: E402
from app.schemas.invoice.model import Invoice  # noqa: E402
from app.schemas.receipt.model import Receipt  # noqa: E402
from app.services.azure_document_intelligence import (  # noqa: E402
    DocumentIntelligenceService,
)

# Manifest key -> schema attribute. The manifest uses invoice names for both types.
INVOICE_FIELDS = {
    "invoice_number": "invoice_number",
    "invoice_date": "invoice_date",
    "due_date": "due_date",
    "purchase_order": "purchase_order",
    "vendor_name": "vendor_name",
    "vendor_vat_id": "vendor_tax_id",
    "customer_name": "customer_name",
    "customer_vat_id": "customer_tax_id",
    "subtotal": "subtotal",
    "total_tax": "total_tax",
    "invoice_total": "invoice_total",
    "currency": "currency",
}
RECEIPT_FIELDS = {
    "vendor_name": "merchant_name",
    "invoice_date": "transaction_date",
    "subtotal": "subtotal",
    "total_tax": "total_tax",
    "invoice_total": "total",
    "currency": "currency",
}


def normalized(value: object) -> str | None:
    """Turn a schema value into the manifest's string form."""
    if value is None:
        return None
    if hasattr(value, "amount"):
        value = value.amount  # Money
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    return str(value)


def compare(document: Invoice | Receipt, expected: dict, fields: dict[str, str]) -> int:
    mismatches = 0
    print(f"  {'field':<16} {'expected':<28} {'extracted':<28} {'conf':>5}  ok")
    for manifest_key, attribute in fields.items():
        raw = getattr(document, attribute)
        if isinstance(raw, ExtractedField):
            extracted, confidence = normalized(raw.value), raw.confidence
        else:
            extracted, confidence = normalized(raw), None
        want = expected.get(manifest_key)
        ok = extracted == want
        mismatches += not ok
        conf = "" if confidence is None else f"{confidence:.2f}"
        flag = "yes" if ok else "NO"
        if ok and confidence is not None and confidence < 0.80:
            flag = "yes (low conf)"
        print(f"  {manifest_key:<16} {want!s:<28} {extracted!s:<28} {conf:>5}  {flag}")
    return mismatches


def main() -> None:
    manifest = {entry["filename"]: entry for entry in json.loads(MANIFEST.read_text("utf-8"))}
    service = DocumentIntelligenceService()
    total_mismatches = 0

    for filename in SAMPLE_FILES:
        entry = manifest[filename]
        path = SAMPLES_DIR / filename
        print(f"\n{filename} ({entry['document_type']}, {entry['scenario']})")

        document: Invoice | Receipt
        if entry["document_type"] == "receipt":
            document = service.analyze_receipt(path)
            fields = RECEIPT_FIELDS
            extra = f"receipt_type={document.receipt_type.value}, items={len(document.items)}"
        else:
            document = service.analyze_invoice(path)
            fields = INVOICE_FIELDS
            extra = f"items={len(document.items)}, tax_details={len(document.tax_details)}"

        # The schema must survive a JSON round trip unchanged (it will be stored later).
        round_trip = type(document).model_validate_json(document.model_dump_json())
        assert round_trip == document, f"{filename}: JSON round trip changed the model"

        print(f"  document_confidence={document.document_confidence}, {extra}")
        total_mismatches += compare(document, entry["expected"], fields)

    print(f"\n{len(SAMPLE_FILES)} documents, {total_mismatches} mismatched fields")


if __name__ == "__main__":
    main()
