import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_DIR / "backend"
SAMPLE_INVOICE = REPO_DIR / "samples" / "generated" / "01-en-happy-classic.pdf"

# Make `app` importable the same way the backend imports it.
sys.path.insert(0, str(BACKEND_DIR))

from app.services.azure_document_intelligence import (  # noqa: E402
    DocumentIntelligenceService,
)


def main() -> None:
    service = DocumentIntelligenceService()
    invoice = service.analyze_invoice(SAMPLE_INVOICE)
    print(invoice.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
