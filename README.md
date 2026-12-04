# AI Power Tower V1 — simulation-first prototype

A local dashboard and FastAPI scenario simulator for a conceptual hybrid power tower. **Every reading and response is simulated, not measured physical performance.** The simulator has no equipment drivers or physical control paths; hardware integration stays disabled and unconfigured.

## Current architecture

- `frontend/`: React + TypeScript + Vite dashboard; requests `/api` through the development proxy.
- `backend/app/main.py`: FastAPI endpoints for telemetry, simulation controls, scenario configuration, shutdown simulation, and disabled hardware status.
- `backend/app/simulator.py`: deterministic scenario model for solar, wind, thermal collection, water/battery storage, demand, dispatch and simulated protection logic.
- `backend/tests/`: pytest simulator/API tests.

## Safety and scope

- Simulation only; thresholds, curves, dispatch, and performance are illustrative, not validated protection settings or engineering predictions.
- Battery deep-discharge, automatic load-shed, overspeed cut-out, unmet-demand detection, safe mode, and emergency shutdown change software simulation state only.
- Thermal output is shown in Wth as heat. No net-electricity claim is made for thermal collection or water storage.
- Hardware integration remains disabled pending review/configuration by a qualified electrical engineer. Do not connect this application to real batteries, heaters, pumps, turbines, inverters, or microwave-power equipment.
- This is the V1 local prototype; global power-tower and AI blimp concepts are outside scope.

## Requirements and setup

Python 3.10+, pip, Node.js 18+, npm. From the repository root, use two terminals.

### Backend (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
python -m pytest -q backend\tests
python -m uvicorn app.main:app --app-dir backend --reload
```

### Backend (macOS/Linux)

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m pytest -q backend/tests
python -m uvicorn app.main:app --app-dir backend --reload
```

API documentation is available at `http://127.0.0.1:8000/docs`.

### Frontend (second terminal)

```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

Open the Vite URL (usually `http://localhost:5173`). Keep the backend running for API telemetry.

## Simulation scenarios API

`POST /api/config` changes scenario inputs in place and preserves the simulation step. All parameters are optional; unknown fields and out-of-range values are rejected.

```json
{
  "storage_medium": "water",
  "power_setpoint_w": 900,
  "wind_speed_ms": 26,
  "demand_w": 1800,
  "battery_soc_pct": 4.5
}
```

- `storage_medium`: `battery` or `water`. Water dispatch is heat-only (Wth) and never counted as electric supply.
- `power_setpoint_w`: 0–1200 W modeled output cap.
- `wind_speed_ms`: 0–60 m/s simulated sensor input; above 25 m/s modeled wind generation is curtailed and safe mode is shown.
- `demand_w`: 0–3000 W simulated load.
- `battery_soc_pct`: 0–100% simulated battery SOC; at/below 5%, simulated discharge is inhibited and safe mode is shown.

Other endpoints: `GET /api/state`, `POST /api/tick`, `POST /api/simulation` (`{"running": true|false}`), `POST /api/shutdown`, `POST /api/reset`, and `GET /api/hardware-status` (always disabled/unconfigured). Configuration inputs do not reset simulation time. Fault recovery in the simulator occurs when the scenario input returns to a safe value; emergency shutdown is separately latched until the simulation-only reset endpoint is used.

## Engineering status

Implemented: existing React dashboard preserved; simulation-only FastAPI model; persistent-in-step scenario configuration; solar/wind/thermal telemetry; conceptual hot/cold tanks; battery/DC bus/inverter values; battery discharge limit; wind cutout; simulated safe mode, load shedding and unmet-demand alerts; rule-based advisory; hardware-disabled status; automated backend tests.

Limitations: no frontend scenario editor yet (scenario inputs use `/api/config`); no physical sensor data, validated generation/storage model, electrical protection certification, or hardware integration; thermal storage cannot be treated as electricity production. Run the commands above to verify tests locally; remotely committing source does not constitute a test run.
