import asyncio
import time

from fastapi import HTTPException
from fastapi.responses import JSONResponse

from models import PaymentRequest
from store import (
    IdempotencyRecord,
    Status,
    compute_body_hash,
    generate_tx_id,
    store,
    store_lock,
)


class PaymentController:
    """Handles idempotency checks and payment processing."""

    @staticmethod
    async def process_payment(payment: PaymentRequest, idempotency_key: str):
        payload = payment.model_dump()
        req_hash = compute_body_hash(payload)

        # Atomically check for an existing key or register a new in-flight record.
        # This prevents two identical requests arriving at the same time from both
        # starting processing (TOCTOU race).
        async with store_lock:
            existing = store.get(idempotency_key)
            if existing is None:
                record = IdempotencyRecord(body_hash=req_hash)
                store[idempotency_key] = record
                is_owner = True
            else:
                record = existing
                is_owner = False

        # Duplicate key: validate body, then either wait for the in-flight request
        # or return the completed cached result.
        if not is_owner:
            if record.body_hash != req_hash:
                raise HTTPException(
                    status_code=422,
                    detail="Idempotency key already used for a different request body.",
                )

            # In-flight duplicate: block until the original request finishes.
            if record.status == Status.PROCESSING:
                await asyncio.wait_for(record.ready.wait(), timeout=30.0)

            # If the original request failed, surface its error so the client can retry.
            if record.error is not None:
                raise HTTPException(status_code=500, detail=str(record.error))

            cached_body = {**record.response_body, "cached": True}
            return JSONResponse(
                content=cached_body,
                status_code=record.status_code,
                headers={"X-Cache-Hit": "true"},
            )

        # New idempotency key — this request owns processing.
        try:
            # Simulate payment processing
            await asyncio.sleep(2)

            response_body = {
                "message": f"Charged {payment.amount} {payment.currency}",
                "amount": payment.amount,
                "currency": payment.currency,
                "transaction_id": generate_tx_id(idempotency_key),
                "processed_at": time.time(),
                "cached": False,
            }

            record.response_body = response_body
            record.status_code = 201
            record.status = Status.COMPLETED
            record.ready.set()

            return JSONResponse(content=response_body, status_code=201)

        except Exception as exc:
            # Release waiters and the key so the client can retry on failure.
            record.error = exc
            record.ready.set()
            async with store_lock:
                # Only remove if this record is still the current one for the key.
                if store.get(idempotency_key) is record:
                    del store[idempotency_key]
            raise HTTPException(status_code=500, detail=str(exc)) from exc
