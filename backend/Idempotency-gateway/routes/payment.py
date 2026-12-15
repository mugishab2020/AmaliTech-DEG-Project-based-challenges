from fastapi import APIRouter, Header

from controllers.payment_controller import PaymentController
from models import PaymentRequest, PaymentResponse

router = APIRouter()


@router.get("/health", tags=["Meta"], summary="Health check")
async def health():
    """Check whether the Idempotency Gateway is running."""
    return {"status": "ok", "service": "Idempotency Gateway"}


@router.post(
    "/process-payment",
    status_code=201,
    response_model=PaymentResponse,
    tags=["Payments"],
    summary="Process a payment (idempotent)",
    responses={
        201: {"description": "Payment processed (or cached duplicate replayed with the same result)"},
        422: {"description": "Missing/invalid request, or the Idempotency-Key was already used with a different request body"},
        500: {"description": "Payment processing failed"},
    },
)
async def process_payment(
    payment: PaymentRequest,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        description="Unique key for this payment attempt. Reusing the same key with the same body returns the original result.",
        examples=["order-abc-001"],
    ),
):
    """
    Process a payment exactly once for a given `Idempotency-Key`.

    - Same key + same body: returns the original result (duplicate replay; may include `X-Cache-Hit: true`).
    - Same key + different body: returns `422`.
    - Concurrent duplicate while the first request is in flight: waits for the original result.
    """
    return await PaymentController.process_payment(payment, idempotency_key)
