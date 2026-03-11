from fastapi import APIRouter

router = APIRouter(tags=["callbacks"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ticket-service"}
