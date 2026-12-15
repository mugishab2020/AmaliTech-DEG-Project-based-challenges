from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.admin import router as admin_router
from routes.payment import router as payment_router

tags_metadata = [
    {
        "name": "Payments",
        "description": "Process payments safely with idempotency-key based deduplication.",
    },
    {
        "name": "Admin",
        "description": "Operational visibility into stored idempotency keys.",
    },
    {
        "name": "Meta",
        "description": "Service health checks.",
    },
]

app = FastAPI(
    title="Idempotency Gateway",
    description=(
        "Pay-Once Protocol for FinSafe Transactions Ltd. "
        "Guarantees each payment request is processed exactly once per Idempotency-Key, "
        "even when clients retry the same request."
    ),
    version="1.0.0",
    openapi_tags=tags_metadata,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(payment_router)
app.include_router(admin_router)
