
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.routes import monitors, heartbeats
from app.tasks.heartbeat_checker import check_monitors

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────────────
    task = asyncio.create_task(check_monitors())
    yield
    # ── Shutdown ─────────────────────────────────────────────────────────────
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


tags_metadata = [
    {
        "name": "Monitors",
        "description": "Register and manage dead man's switch monitors.",
    },
    {
        "name": "Heartbeat",
        "description": "Receive device heartbeats to reset monitor countdown timers.",
    },
    {
        "name": "Meta",
        "description": "Service health and operational metadata.",
    },
]

app = FastAPI(
    title="CritMon – Dead Man's Switch API",
    description=(
        "Monitors remote infrastructure devices using a dead man's switch pattern. "
        "Each device must send a heartbeat before its timeout expires or the monitor is marked DOWN."
    ),
    version="1.0.0",
    lifespan=lifespan,
    openapi_tags=tags_metadata,
)

app.include_router(monitors.router)
app.include_router(heartbeats.router)


@app.get("/health", tags=["Meta"])
def health():
    return {"status": "ok"}
