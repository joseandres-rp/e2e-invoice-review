"""Publish the agents whose instructions, output format, or model changed. Run from `backend/`:

uv run --locked --no-sync python -m scripts.publish_agents
"""

import asyncio

from app.config import AgentSettings
from app.correction_email.draft import agent as correction_email
from app.pipelines.document_reading import agent as document_reader
from app.pipelines.ledger_classification import agent as ledger_classifier
from app.services.azure_foundry import FoundryAgentService

AGENTS = (document_reader, ledger_classifier, correction_email)


async def main() -> None:
    service = FoundryAgentService(AgentSettings())  # type: ignore[call-arg]
    for agent in AGENTS:
        version, is_new = await service.publish(agent)
        print(f"{agent.name}: version {version} {'published' if is_new else 'is up to date'}")


if __name__ == "__main__":
    asyncio.run(main())
