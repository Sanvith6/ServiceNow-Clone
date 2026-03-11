import os

import httpx


async def update_ticket(
    ticket_id: str,
    status: str,
    instance_id: str | None = None,
    error_reason: str | None = None,
    extra_fields: dict[str, str] | None = None,
) -> None:
    ticket_base_url = os.getenv("TICKET_SERVICE_URL", "http://localhost:8000")
    patch_body: dict[str, str] = {"status": status}
    if instance_id:
        patch_body["instance_id"] = instance_id
    if error_reason:
        patch_body["error_reason"] = error_reason
    if extra_fields:
        patch_body.update(extra_fields)

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.patch(f"{ticket_base_url}/tickets/{ticket_id}", json=patch_body)
        resp.raise_for_status()
