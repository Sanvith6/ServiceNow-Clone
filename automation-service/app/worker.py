from datetime import UTC, datetime

from app.aws_client import create_bucket, create_server
from app.logger import get_logger
from app.ticket_client import update_ticket
from shared.constants import REQUEST_TYPE_CREATE_BUCKET
from shared.constants import STATUS_COMPLETED, STATUS_FAILED
from shared.constants import TASK_FAILED, TASK_SUCCESS

logger = get_logger("automation-worker")


async def process_ticket(
    ticket_id: str, request_type: str, instance_type: str
) -> tuple[str, str | None, str | None]:
    try:
        instance_id = None
        bucket_name = None
        if request_type == REQUEST_TYPE_CREATE_BUCKET:
            bucket_name = create_bucket(ticket_id)
        else:
            instance_id = create_server(instance_type)

        await update_ticket(
            ticket_id=ticket_id,
            status=STATUS_COMPLETED,
            instance_id=instance_id,
            extra_fields={
                "bucket_name": bucket_name,
                "fulfillment_task_status": TASK_SUCCESS,
                "completed_at": datetime.now(UTC).isoformat(),
            },
        )
        logger.info(
            "ticket=%s status=completed instance_id=%s bucket_name=%s",
            ticket_id,
            instance_id,
            bucket_name,
        )
        return STATUS_COMPLETED, instance_id, bucket_name
    except Exception as exc:
        reason = f"{type(exc).__name__}: {exc}"
        await update_ticket(
            ticket_id=ticket_id,
            status=STATUS_FAILED,
            error_reason=reason,
            extra_fields={"fulfillment_task_status": TASK_FAILED},
        )
        logger.error("ticket=%s status=failed error=%s", ticket_id, reason)
        return STATUS_FAILED, None, None
