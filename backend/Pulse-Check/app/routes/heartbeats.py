from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from app import db
from app.models.monitor import Status
from app.models.schemas import HeartbeatOut

router = APIRouter(prefix="/heartbeat", tags=["Heartbeat"])


@router.post(
    "/{monitor_id}",
    response_model=HeartbeatOut,
    summary="Send a heartbeat",
    responses={404: {"description": "Monitor not found"}},
)
def ping(monitor_id: str):
    """
    Reset the countdown for a monitor.

    The monitored device calls this endpoint before its timeout expires.
    If the monitor was DOWN, a successful heartbeat returns it to ACTIVE.
    """
    monitor = db.monitors.get(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail=f"Monitor '{monitor_id}' not found.")

    monitor.status = Status.ACTIVE
    monitor.last_heartbeat = datetime.now(timezone.utc)

    return HeartbeatOut(
        id=monitor.id,
        status=monitor.status,
        last_heartbeat=monitor.last_heartbeat,
    )
