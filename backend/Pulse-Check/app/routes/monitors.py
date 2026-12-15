from fastapi import APIRouter, HTTPException
from app import db
from app.models.monitor import Monitor, Status
from app.models.schemas import MonitorCreate, MonitorOut

router = APIRouter(prefix="/monitors", tags=["Monitors"])

NOT_FOUND_RESPONSE = {404: {"description": "Monitor not found"}}
CONFLICT_RESPONSE = {409: {"description": "Monitor with this ID already exists"}}


@router.post(
    "/",
    status_code=201,
    response_model=MonitorOut,
    summary="Register a monitor",
    responses={**CONFLICT_RESPONSE},
)
def register_monitor(payload: MonitorCreate):
    """
    Register a new monitor (Dead Man's Switch).

    - `id`: unique monitor identifier
    - `timeout`: seconds to wait for a heartbeat before marking the monitor DOWN
    - `webhook_url`: optional URL to notify when the monitor goes DOWN
    """
    if payload.id in db.monitors:
        raise HTTPException(status_code=409, detail=f"Monitor '{payload.id}' already exists.")

    monitor = Monitor(
        id=payload.id,
        timeout=payload.timeout,
        webhook_url=payload.webhook_url,
    )
    db.monitors[payload.id] = monitor
    return to_out(monitor)


@router.post(
    "/{monitor_id}/pause",
    response_model=MonitorOut,
    summary="Pause a monitor",
    responses={**NOT_FOUND_RESPONSE},
)
def pause_monitor(monitor_id: str):
    """Pause a monitor. The background checker skips PAUSED monitors."""
    monitor = _get_or_404(monitor_id)
    monitor.status = Status.PAUSED
    return to_out(monitor)


@router.post(
    "/{monitor_id}/resume",
    response_model=MonitorOut,
    summary="Resume a monitor",
    responses={**NOT_FOUND_RESPONSE},
)
def resume_monitor(monitor_id: str):
    """Resume a paused or downed monitor and reset its heartbeat clock."""
    from datetime import datetime, timezone

    monitor = _get_or_404(monitor_id)
    monitor.status = Status.ACTIVE
    monitor.last_heartbeat = datetime.now(timezone.utc)
    return to_out(monitor)


@router.get(
    "/{monitor_id}",
    response_model=MonitorOut,
    summary="Get a monitor",
    responses={**NOT_FOUND_RESPONSE},
)
def get_monitor(monitor_id: str):
    """Inspect the current state of a monitor."""
    return to_out(_get_or_404(monitor_id))


@router.get("/", response_model=list[MonitorOut], summary="List monitors")
def list_monitors():
    """List all registered monitors."""
    return [to_out(m) for m in db.monitors.values()]


@router.delete(
    "/{monitor_id}",
    status_code=204,
    summary="Delete a monitor",
    responses={**NOT_FOUND_RESPONSE},
)
def delete_monitor(monitor_id: str):
    """Remove a monitor entirely."""
    _get_or_404(monitor_id)
    del db.monitors[monitor_id]


def _get_or_404(monitor_id: str):
    monitor = db.monitors.get(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail=f"Monitor '{monitor_id}' not found.")
    return monitor


def to_out(m) -> MonitorOut:
    return MonitorOut(
        id=m.id,
        status=m.status,
        timeout=m.timeout,
        last_heartbeat=m.last_heartbeat,
        webhook_url=m.webhook_url,
    )
