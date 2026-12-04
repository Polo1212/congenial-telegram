from app.simulator import Simulator


def test_system_is_explicitly_simulated_and_hardware_disabled():
    sim = Simulator()
    state = sim.state()
    assert state["simulation"]["only"] is True
    assert "SIMULATED" in state["simulation"]["label"]
    assert sim.hardware_status()["enabled"] is False
    assert sim.hardware_status()["configured"] is False


def test_rated_components_and_thermal_claim_guardrail():
    state = Simulator().state()
    assert state["sources"]["solar_rated_w"] == 1500
    assert state["storage"]["battery_capacity_ah"] == 100
    assert state["storage"]["battery_nominal_kwh"] == 4.8
    assert state["storage"]["hot_tank_gal"] == 100
    assert state["storage"]["cold_tank_gal"] == 100
    assert "no net-electricity claim" in state["sources"]["thermal_note"]


def test_simulation_pause_and_tick():
    sim = Simulator()
    sim.pause(False)
    assert sim.tick()["step"] == 0
    sim.pause(True)
    assert sim.tick()["step"] == 1


def test_shutdown_latches_and_zeros_simulated_outputs():
    sim = Simulator()
    state = sim.shutdown()
    assert state["system_status"] == "shutdown_simulated"
    assert state["sources"]["solar_w"] == state["sources"]["wind_w"] == 0
    assert state["electrical"]["inverter_output_w"] == 0
    assert any(a["id"] == "emergency-shutdown" for a in state["alerts"])
    assert sim.tick()["step"] == 0
    assert sim.reset()["system_status"] != "shutdown_simulated"


def test_api_endpoints():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/hardware-status").json()["enabled"] is False
    assert client.post("/api/shutdown").json()["system_status"] == "shutdown_simulated"
    assert client.post("/api/reset").status_code == 200
