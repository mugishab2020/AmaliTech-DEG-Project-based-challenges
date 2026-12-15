from pydantic import BaseModel, Field


class PaymentRequest(BaseModel):
    amount: float = Field(..., gt=0, examples=[100.0], description="Payment amount")
    currency: str = Field(..., min_length=3, max_length=3, examples=["GHS"], description="3-letter currency code")


class PaymentResponse(BaseModel):
    message: str = Field(..., examples=["Charged 100.0 GHS"])
    amount: float = Field(..., examples=[100.0])
    currency: str = Field(..., examples=["GHS"])
    transaction_id: str = Field(..., examples=["TX-A1B2C3D4E5F6"])
    processed_at: float = Field(..., examples=[1718000000.123])
    cached: bool = Field(..., examples=[False], description="True when the response was replayed from an existing idempotency record")


class IdempotencyKeyInfo(BaseModel):
    key: str = Field(..., examples=["order-abc-001"])
    status: str = Field(..., examples=["COMPLETED"])
    age_seconds: float = Field(..., examples=[42.3])


class AdminKeysResponse(BaseModel):
    total: int = Field(..., examples=[2])
    keys: list[IdempotencyKeyInfo]