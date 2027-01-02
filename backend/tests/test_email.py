import asyncio
import json

from app.correction_email.draft import CorrectionEmail, draft_correction_email
from app.correction_email.eligibility import find_supplier_issues
from app.documents.review.corrections import read_fields
from app.documents.validation.policy import validate_document
from app.schemas.common import DocumentType, Language
from tests.examples import failed_codes, make_invoice


def test_only_problems_the_supplier_can_fix_are_kept():
    checks = validate_document(
        make_invoice(purchase_order=None), 0.5, "first.pdf", ["supplier_name"]
    )

    issues = find_supplier_issues(DocumentType.INVOICE, checks)

    assert failed_codes(issues) == {"purchase_order_missing"}
    assert find_supplier_issues(DocumentType.RECEIPT, checks) == []


def test_agent_gets_only_the_language_values_and_problems():
    class FakeAgents:
        async def run(self, agent, content):
            self.name, self.content = agent.name, content
            return CorrectionEmail(subject="Subject", body="Body")

    agents = FakeAgents()
    invoice = make_invoice(purchase_order=None)
    issues = find_supplier_issues(DocumentType.INVOICE, validate_document(invoice))

    asyncio.run(draft_correction_email(read_fields(invoice), issues, Language.GERMAN, agents))

    request = json.loads(agents.content)
    assert agents.name == "correction-email"
    assert request.keys() == {"language", "invoice", "problems"}
    assert request["language"] == "German"
    assert request["invoice"]["document_number"] == "DE-1"
    assert "purchase_order" not in request["invoice"]
    assert [problem["code"] for problem in request["problems"]] == ["purchase_order_missing"]
