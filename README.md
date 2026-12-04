# AI Power Tower V1 — simulation-first prototype

A local, simulation-only dashboard prototype for exploring a conceptual power-tower system. It combines a React + TypeScript frontend with a Python FastAPI telemetry simulator. **All readings, charts, AI recommendations, alerts, and shutdown behavior are simulated; none are measurements from physical equipment.**

## Safety and scope

- V1 is a software simulation, not an electrical design, operating procedure, or validated energy model.
- Hardware integration is intentionally unavailable. There are no hardware drivers, control interfaces, or network paths to real equipment. Do not connect this prototype to batteries, heaters, pumps, turbines, inverters, or microwave-power equipment.
- The emergency shutdown control only changes simulated state in the software. It does not shut down any physical system.
- Thermal collection/storage is reported as thermal energy only. This prototype does not claim thermal collection produces net electricity. Any such claim would require validated engineering measurements.
- This project covers only the V1 local prototype; global power-tower and AI blimp concepts are out of scope.

## Features

- Responsive dashboard with an interactive isometric tower illustration (rotate, tilt, and select system layer).
- Simulated solar (1,500 W rated), wind and thermal collection telemetry.
- Two conceptual 100 US-gallon hot/cold water storage tanks.
- 48 V, 100 Ah battery visualization (4.8 kWh nominal), DC bus and inverter-output monitoring.
- AI-style, explainable energy-management recommendations based on simulated telemetry; this is rule-based demonstration logic, not a trained or safety-certified AI controller.
- Live simulation controls, historical trend chart, system status and simulated safety alerts for overtemperature, overvoltage, undervoltage, overcurrent, low water and emergency shutdown.
- FastAPI simulator API and backend tests.

## Requirements

- Python 3.10+ and pip
- Node.js 18+ and npm

## Run locally

From the repository root, open two terminals.

### Backend

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

The API is at `http://127.0.0.1:8000`; interactive API documentation is at `/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (typically `http://localhost:5173`). Vite proxies `/api` requests to the local FastAPI server. The frontend displays an explicit simulation badge. If the API is unavailable, the dashboard shows a connection warning rather than presenting fallback data as live telemetry.

## Tests and build

```bash
# Backend, from repository root
pip install -r backend/requirements.txt
PYTHONPATH=backend pytest -q backend/tests

# Frontend
cd frontend
npm install
npm test
npm run build
```

## API overview

- `GET /api/state` — current simulated telemetry, alerts, and recommendation.
- `POST /api/tick` — advance the simulation by one time step and return telemetry.
- `POST /api/simulation` — pause/resume simulated time with `{"running": true|false}`.
- `POST /api/shutdown` — latch a simulated emergency shutdown; no physical action occurs.
- `POST /api/reset` — clear the simulated shutdown latch for demonstration only.
- `GET /api/hardware-status` — always reports disabled and unconfigured. There is deliberately no hardware-enable endpoint.

The backend is intended for local development. Do not expose it as an operational control system.
