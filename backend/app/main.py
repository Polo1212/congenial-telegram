from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from app.simulator import Simulator

app = FastAPI(title="AI Power Tower V1 — Simulation API", version="1.0.0", description="Simulation-only telemetry. No real equipment control or hardware integrations.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["GET", "POST"], allow_headers=["*"])
sim = Simulator()


class SimulationControl(BaseModel):
    running: bool


class ScenarioConfig(BaseModel):
    """Simulation inputs only. Backend interlocks remain authoritative."""

    model_config = ConfigDict(extra="forbid")
    storage_medium: Literal["battery", "water", "thermal"] | None = None
    power_setpoint_w: float | None = Field(default=None, ge=0, le=1200)
    wind_speed_ms: float | None = Field(default=None, ge=0, le=60)
    solar_generation_kw: float | None = Field(default=None, ge=0, le=1.5)
    demand_w: float | None = Field(default=None, ge=0, le=3000)
    battery_soc_pct: float | None = Field(default=None, ge=0, le=100)
    bus_voltage_v: float | None = Field(default=None, ge=0, le=60)
    load_shedding_enabled: bool | None = None


@app.get("/api/health")
def health():
    return {"ok": True, "simulation_only": True, "hardware_enabled": False}


@app.get("/api/state")
def state():
    return sim.state()


@app.post("/api/config")
def configure_simulation(config: ScenarioConfig):
    return sim.configure(**config.model_dump(exclude_unset=True))


@app.post("/api/tick")
def tick():
    return sim.tick()


@app.post("/api/simulation")
def simulation(control: SimulationControl):
    return sim.pause(control.running)


@app.post("/api/shutdown")
def shutdown():
    return sim.shutdown()


@app.post("/api/reset")
def reset():
    return sim.reset()


@app.get("/api/hardware-status")
def hardware_status():
    return sim.hardware_status()
