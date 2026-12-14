from fastapi import APIRouter, Header

from controllers.payment_controller import PaymentController
from models import PaymentRequest, PaymentResponse

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok", "service": "Idempotency Gateway"}


@router.post("/process-payment", status_code=201, response_model=PaymentResponse)
async def process_payment(
    payment: PaymentRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
):
    return await PaymentController.process_payment(payment, idempotency_key)
