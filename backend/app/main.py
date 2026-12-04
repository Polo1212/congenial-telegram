from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.simulator import Simulator

app = FastAPI(title="AI Power Tower V1 — Simulation API", version="1.0.0", description="Simulation-only telemetry. No real equipment control or hardware integrations.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["GET", "POST"], allow_headers=["*"])
sim = Simulator()


class SimulationControl(BaseModel):
    running: bool


@app.get("/api/health")
def health():
    return {"ok": True, "simulation_only": True, "hardware_enabled": False}


@app.get("/api/state")
def state():
    return sim.state()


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
