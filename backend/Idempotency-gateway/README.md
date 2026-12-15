# Idempotency Gateway — Pay-Once Protocol

A FastAPI service that guarantees every payment request is processed **exactly once**, even when a client retries a request.

## Architecture Diagram

![Architecture Diagram](architecture.png)

This diagram shows the request flow for the idempotency gateway:
1. Receive a payment request.
2. Verify the `Idempotency-Key` header.
3. Lookup the existing key in the in-memory store.
4. Compare request body hash to determine whether to reuse a previous response, wait for an in-flight request, or reject a conflicting duplicate.
5. Process the payment once and return the same result for future duplicate requests.

## Setup Instructions

### Local Python setup
1. Clone the repo:
   ```bash
   git clone https://github.com/YOUR_USERNAME/idempotency-gateway.git
   cd idempotency-gateway
   ```
2. Activate the local virtual environment:
   ```bash
   source env/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the service:
   ```bash
   uvicorn app:app --reload
   ```
5. Open the docs:
   ```text
   http://localhost:8000/docs
   ```

### Docker setup
1. Build the image:
   ```bash
   docker compose build
   ```
2. Run the container:
   ```bash
   docker compose up -d
   ```
3. Open the docs:
   ```text
   http://localhost:8001/docs
   ```

> In Docker mode, the service is exposed at `http://localhost:8001`.

## Swagger / API Documentation

FastAPI generates interactive Swagger documentation automatically.

- **Swagger UI (local):** `http://localhost:8000/docs`
- **Swagger UI (Docker compose):** `http://localhost:8001/docs`
- **OpenAPI JSON:** `/openapi.json`
- **Health check:** `GET /health`

How to test in Swagger UI:
1. Start the service and open `/docs`.
2. Expand `POST /process-payment`.
3. Click **Try it out**.
4. Set the `Idempotency-Key` header and request body, then click **Execute**.
5. Re-run the same request to observe idempotent replay behavior.

## API Reference

### `POST /process-payment`

Process a payment with an `Idempotency-Key` header.

#### Headers

| Header            | Required | Description                        |
|-------------------|----------|------------------------------------|
| `Idempotency-Key` | Yes      | Unique string per payment attempt  |
| `Content-Type`    | Yes      | `application/json`                 |

#### Request body

```json
{
  "amount": 100,
  "currency": "GHS"
}
```

#### Responses

- `201 Created` — New payment processed.
- `201 Created` — Duplicate request with the same key and same body; original result is replayed (`cached: true`, may include `X-Cache-Hit: true`).
- `422 Unprocessable Entity` — Same key reused with a different request body, or invalid/missing request data.
- `500 Internal Server Error` — Processing failed.

### `GET /health`

Returns service health.

### `GET /admin/keys`

Lists active idempotency keys, their status, and age. Expired keys (older than 24h) are pruned automatically.

## User-Case Testing Scenarios

These scenarios project the normal payment routine and safe retry behavior. Use Swagger UI (`/docs`) or the `curl` commands below (use port `8001` when running with Docker compose).

### Scenario 1 — Normal payment (first attempt succeeds once)

**Actor:** Client submits a new payment.

1. **Submit a payment with a unique idempotency key**
   ```bash
   curl -i -X POST http://localhost:8000/process-payment \
     -H "Content-Type: application/json" \
     -H "Idempotency-Key: order-abc-001" \
     -d '{"amount": 100, "currency": "GHS"}'
   ```
   Expected: `201` with a response like:
   ```json
   {
     "message": "Charged 100.0 GHS",
     "amount": 100.0,
     "currency": "GHS",
     "transaction_id": "TX-...",
     "processed_at": 1718000000.123,
     "cached": false
   }
   ```

2. **Check service health (optional)**
   ```bash
   curl http://localhost:8000/health
   ```
   Expected: `{"status":"ok","service":"Idempotency Gateway"}`.

### Scenario 2 — Safe retry (same key + same body returns the same result)

**Actor:** Client/network retries the same payment after a timeout or reconnect.

1. **Send the exact same request again**
   ```bash
   curl -i -X POST http://localhost:8000/process-payment \
     -H "Content-Type: application/json" \
     -H "Idempotency-Key: order-abc-001" \
     -d '{"amount": 100, "currency": "GHS"}'
   ```
   Expected: `201` with the **same** `transaction_id` and `"cached": true` (and `X-Cache-Hit: true` header). The payment is not processed a second time.

### Scenario 3 — Conflicting reuse (same key + different body is rejected)

**Actor:** Client accidentally reuses an idempotency key for a different payment.

1. **Reuse the key with a different body**
   ```bash
   curl -i -X POST http://localhost:8000/process-payment \
     -H "Content-Type: application/json" \
     -H "Idempotency-Key: order-abc-001" \
     -d '{"amount": 250, "currency": "GHS"}'
   ```
   Expected: `422` with detail indicating the idempotency key was already used for a different request body.

### Scenario 4 — Operations visibility (admin reviews keys)

**Actor:** Ops/support team inspects idempotency records.

1. **List stored idempotency keys**
   ```bash
   curl http://localhost:8000/admin/keys
   ```
   Expected: `200` with totals and key records, e.g.
   ```json
   {
     "total": 1,
     "keys": [
       { "key": "order-abc-001", "status": "COMPLETED", "age_seconds": 42.3 }
     ]
   }
   ```

2. **Use this view for debugging**: confirm whether a payment is `PROCESSING` or `COMPLETED`, and verify the key age (expired keys are pruned automatically after 24 hours).

## Design Decisions

### 1. In-memory store with `asyncio.Event`

The service uses a simple Python `dict` as the key store. Each `IdempotencyRecord` includes an `asyncio.Event` so duplicate requests can wait for the first request to complete without racing or duplicating work.

### 2. Body hashing with SHA-256

Request payloads are canonicalized with `json.dumps(..., sort_keys=True)` and hashed using SHA-256. This means matching requests are compared efficiently and safely without storing full request bodies.

### 3. Deterministic transaction IDs

The `transaction_id` is derived from the `Idempotency-Key`. This ensures the same key always produces the same transaction identifier for auditing and tracking.

### 4. Lazy expiry of idempotency keys

Expired keys are removed when admin data is requested, avoiding the need for a background cleanup thread while still preventing unbounded memory growth.

## Developer's Choice — Admin Visibility & Key Expiry

**Why:** Idempotency keys should not live forever in a real payment system. Keeping them indefinitely wastes memory and makes it harder for operators to know which keys are active.

**What I added:**
- `GET /admin/keys` to list active keys, status, and age.
- Automatic pruning of expired keys older than 24 hours.
- Operational visibility into in-flight vs completed payments.

This makes the gateway more robust for support and operations teams, not just for clients sending payment requests.
