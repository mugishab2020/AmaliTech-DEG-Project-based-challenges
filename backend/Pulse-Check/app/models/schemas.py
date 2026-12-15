from pydantic import BaseModel, Field
from datetime import datetime


class MonitorCreate(BaseModel):
    id: str = Field(..., examples=["solar-farm-01"], description="Unique monitor identifier")
    timeout: int = Field(3600, ge=10, description="Seconds before the monitor is marked DOWN")
    webhook_url: str | None = Field(
        None,
        examples=["https://hooks.example.com/alert"],
        description="Optional webhook URL to call when the monitor goes DOWN",
    )


class MonitorOut(BaseModel):
    id: str = Field(..., examples=["solar-farm-01"])
    status: str = Field(..., examples=["ACTIVE"])
    timeout: int = Field(..., examples=[3600])
    last_heartbeat: datetime
    webhook_url: str | None = Field(None, examples=["https://hooks.example.com/alert"])


class HeartbeatOut(BaseModel):
    id: str = Field(..., examples=["solar-farm-01"])
    status: str = Field(..., examples=["ACTIVE"])
    last_heartbeat: datetime
