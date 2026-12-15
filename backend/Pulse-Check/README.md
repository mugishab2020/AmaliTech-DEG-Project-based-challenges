# CritMon – Dead Man's Switch API

A FastAPI backend for monitoring remote infrastructure devices such as solar farms, weather stations, and other remote assets.

## Architecture Diagram

![Pulse-Check Architecture](flowchat.png)

The architecture is intentionally lightweight:
1. `POST /monitors/` registers a monitor and starts its timeout countdown.
2. `POST /heartbeat/{id}` resets the monitor's timer before the timeout expires.
3. A background task polls registered monitors and marks them `DOWN` when they miss a heartbeat.
4. `DELETE /monitors/{id}` removes a monitor entirely from the system.

## Setup Instructions

### Local Python setup
1. Clone the repo:
   ```bash
   git clone https://github.com/mugishab2020/AmaliTech-DEG-Project-based-challenges.git
   cd backend/Pulse-Check
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python3 -m venv env
   source env/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the app:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
5. Open the interactive docs:
   ```text
   http://localhost:8000/docs
   ```

### Docker setup
1. Build the Docker image:
   ```bash
   docker build -t pulse-check .
   ```
2. Run the container:
   ```bash
   docker run --rm -p 8000:8000 pulse-check
   ```
3. Access Swagger UI at:
   ```text
   http://localhost:8000/docs
   ```

## Swagger / API Documentation

FastAPI generates interactive Swagger documentation automatically.

- **Swagger UI:** `http://localhost:8000/docs`
- **OpenAPI JSON:** `http://localhost:8000/openapi.json`
- **Health check:** `GET http://localhost:8000/health`

How to test in Swagger UI:
1. Start the app and open `/docs`.
2. Expand an endpoint (for example `POST /monitors/`).
3. Click **Try it out**, fill the request body/parameters, then click **Execute**.
4. Inspect the response code and body. Use the same page to run the full lifecycle scenarios below.

## API Reference

### Monitor lifecycle

| Method   | Path                    | Description                       | Response | Notes |
| -------- | ----------------------- | --------------------------------- | -------- | ----- |
| `POST`   | `/monitors/`            | Register a new monitor            | `201`    | `409` if duplicate, `422` if invalid payload |
| `GET`    | `/monitors/`            | List all monitors                 | `200`    | |
| `GET`    | `/monitors/{id}`        | Retrieve monitor state            | `200`    | `404` if missing |
| `POST`   | `/monitors/{id}/pause`  | Pause monitor checking            | `200`    | `404` if missing |
| `POST`   | `/monitors/{id}/resume` | Resume monitor and reset timer    | `200`    | `404` if missing |
| `DELETE` | `/monitors/{id}`        | Remove monitor entirely           | `204`    | `404` if missing |

### Heartbeat

| Method | Path              | Description                    | Response | Notes |
| ------ | ----------------- | ------------------------------ | -------- | ----- |
| `POST` | `/heartbeat/{id}` | Reset the monitor countdown    | `200`    | `404` if monitor not found |

## User-Case Testing Scenarios

These scenarios project the normal operating routine for a monitored device. Run them in Swagger UI (`/docs`) or with the `curl` commands below.

### Scenario 1 — Normal device routine (register + heartbeat monitoring)

**Actor:** Operator registers a device; the device sends heartbeats while healthy.

1. **Register the device monitor**
   ```bash
   curl -X POST http://localhost:8000/monitors/ \
     -H "Content-Type: application/json" \
     -d '{"id":"solar-farm-01","timeout":60,"webhook_url":"https://hooks.example.com/alert"}'
   ```
   Expected: `201` with `"status": "ACTIVE"` and a `last_heartbeat` timestamp.

2. **Device sends a heartbeat (before timeout expires)**
   ```bash
   curl -X POST http://localhost:8000/heartbeat/solar-farm-01
   ```
   Expected: `200` with `"status": "ACTIVE"` and an updated `last_heartbeat`.

3. **Operator checks monitor state**
   ```bash
   curl http://localhost:8000/monitors/solar-farm-01
   ```
   Expected: `200` showing the monitor is `ACTIVE`.

### Scenario 2 — Maintenance routine (repairer pauses, then resumes)

**Actors:** Repairer/technician is maintaining the device; operator wants to avoid false DOWN alerts.

1. **Pause monitoring during maintenance** (heartbeats may stop while the device is serviced)
   ```bash
   curl -X POST http://localhost:8000/monitors/solar-farm-01/pause
   ```
   Expected: `200` with `"status": "PAUSED"`. The background checker skips paused monitors.

2. **Confirm paused state**
   ```bash
   curl http://localhost:8000/monitors/solar-farm-01
   ```
   Expected: `"status": "PAUSED"`.

3. **Resume after maintenance is complete** (resets the heartbeat clock)
   ```bash
   curl -X POST http://localhost:8000/monitors/solar-farm-01/resume
   ```
   Expected: `200` with `"status": "ACTIVE"` and a fresh `last_heartbeat`.

4. **Device sends its next heartbeat normally**
   ```bash
   curl -X POST http://localhost:8000/heartbeat/solar-farm-01
   ```
   Expected: `200`, monitor remains `ACTIVE`.

### Scenario 3 — Missed heartbeat (device goes DOWN)

**Actor:** Device stops sending heartbeats; the dead man's switch fires.

1. **Register a short-timeout monitor for testing**
   ```bash
   curl -X POST http://localhost:8000/monitors/ \
     -H "Content-Type: application/json" \
     -d '{"id":"weather-station-01","timeout":15}'
   ```
   Expected: `201`, status `ACTIVE`.

2. **Do not send heartbeats and wait longer than the timeout** (background checker polls every 10s).
   ```bash
   sleep 20
   curl http://localhost:8000/monitors/weather-station-01
   ```
   Expected: `"status": "DOWN"` (and a CRITICAL alert is logged; webhook is called if configured).

3. **Recover the device by resuming/resetting or sending a heartbeat after service is restored**
   ```bash
   curl -X POST http://localhost:8000/monitors/weather-station-01/resume
   ```
   Expected: `200` with `"status": "ACTIVE"`.

### Scenario 4 — Decommission a device

**Actor:** Operator removes a retired monitor.

1. **Delete the monitor**
   ```bash
   curl -X DELETE http://localhost:8000/monitors/weather-station-01 -i
   ```
   Expected: `204 No Content`.

2. **Verify it is gone**
   ```bash
   curl http://localhost:8000/monitors/weather-station-01
   ```
   Expected: `404` monitor not found.

## The Developer's Choice: Delete Monitor Feature

I added explicit documentation for the ability to delete a monitor entirely from the system.
This feature is important because it allows operators to clean up obsolete or retired monitors and stop any further resource checks for that monitor.

The `DELETE /monitors/{id}` endpoint removes the monitor from the in-memory store and returns `204 No Content`.
It is the natural counterpart to register/list/get operations and makes the lifecycle complete.

## Running Tests

```bash
pytest tests/ -v
```

## Code structure

```text
Pulse-Check/
├── app/
│   ├── main.py                 # FastAPI application entry point
│   ├── db.py                   # In-memory monitor store
│   ├── core/
│   │   └── logging.py          # Shared logger helper
│   ├── models/
│   │   ├── monitor.py          # Monitor dataclass + Status enum
│   │   └── schemas.py          # Pydantic request/response models
│   ├── routes/
│   │   ├── monitors.py         # Monitor CRUD and lifecycle operations
│   │   └── heartbeats.py       # Heartbeat reset endpoint
│   └── tasks/
│       └── heartbeat_checker.py # Background timeout checker
├── tests/                      # Unit tests
├── docker-compose.yml          # Local container run config
├── Dockerfile                  # Docker image build instructions
├── requirements.txt            # Python dependency list
└── README.md
```
