"""HTTP endpoint that shows the app is running."""

from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health() -> dict[str, str]:
    """Answer without calling Azure."""
    return {"status": "ok"}
