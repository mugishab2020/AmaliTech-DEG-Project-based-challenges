from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.admin import router as admin_router
from routes.payment import router as payment_router

app = FastAPI(
    title="Idempotency Gateway",
    description="Pay-Once Protocol — FinSafe Transactions Ltd.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(payment_router)
app.include_router(admin_router)
