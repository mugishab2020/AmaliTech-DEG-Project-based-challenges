import time

from fastapi import APIRouter

from models import AdminKeysResponse
from store import KEY_TTL_SECONDS, store, store_lock

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/keys",
    response_model=AdminKeysResponse,
    summary="List idempotency keys",
)
async def list_keys():
    """
    List stored idempotency keys with status and age.

    Also prunes keys older than the TTL (24 hours) before returning the result.
    """
    now = time.time()
    async with store_lock:
        expired = [k for k, v in store.items() if now - v.created_at > KEY_TTL_SECONDS]
        for k in expired:
            del store[k]

        return {
            "total": len(store),
            "keys": [
                {
                    "key": k,
                    "status": v.status,
                    "age_seconds": round(now - v.created_at, 1),
                }
                for k, v in store.items()
            ],
        }