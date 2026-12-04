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


def test_switch_to_water_storage_without_resetting_simulation():
    sim = Simulator(step=17)
    state = sim.configure(storage_medium="water")
    assert state["step"] == 17
    assert state["controls"]["storage_medium"] == "water"
    assert state["storage"]["battery_dispatch_w"] == 0
    assert state["storage"]["water_thermal_dispatch_w_th"] >= 0


def test_increasing_setpoint_allows_higher_modeled_output():
    sim = Simulator(step=35)
    low = sim.configure(power_setpoint_w=100, demand_w=0)["electrical"]["inverter_output_w"]
    high = sim.configure(power_setpoint_w=1000)["electrical"]["inverter_output_w"]
    assert high > low
    assert high <= 1000


def test_wind_overspeed_curtails_generation_and_enters_safe_mode():
    state = Simulator().configure(wind_speed_ms=25.1)
    assert state["sources"]["wind_w"] == 0
    assert state["safety"]["wind_overspeed"] is True
    assert state["safety"]["safe_mode"] is True
    assert "wind_overspeed" in state["safety"]["safe_mode_reasons"]


def test_battery_at_five_percent_inhibits_discharge_and_enters_safe_mode():
    state = Simulator().configure(battery_soc_pct=4.9, demand_w=1000)
    assert state["storage"]["battery_dispatch_w"] == 0
    assert state["safety"]["safe_mode"] is True
    assert "battery_deep_discharge" in state["safety"]["safe_mode_reasons"]


def test_unmet_demand_is_reported_and_load_shed():
    state = Simulator().configure(demand_w=3000, battery_soc_pct=50)
    assert state["electrical"]["unmet_demand_w"] > 0
    assert state["electrical"]["load_shed_w"] == state["electrical"]["unmet_demand_w"]
    assert any(alert["id"] == "unmet-demand" for alert in state["alerts"])


def test_safe_mode_recovers_when_simulated_fault_clears():
    sim = Simulator()
    assert sim.configure(wind_speed_ms=26)["safety"]["safe_mode"] is True
    recovered = sim.configure(wind_speed_ms=8)
    assert recovered["safety"]["safe_mode"] is False
    assert recovered["sources"]["wind_w"] > 0


def test_configuration_api_preserves_step_and_rejects_out_of_range_inputs():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    client.post("/api/tick")
    response = client.post("/api/config", json={"storage_medium": "water", "power_setpoint_w": 900})
    assert response.status_code == 200
    assert response.json()["controls"]["storage_medium"] == "water"
    assert response.json()["controls"]["power_setpoint_w"] == 900
    assert response.json()["step"] == 1
    assert client.post("/api/config", json={"wind_speed_ms": 100}).status_code == 422


def test_api_endpoints():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/hardware-status").json()["enabled"] is False
    assert client.post("/api/shutdown").json()["system_status"] == "shutdown_simulated"
    assert client.post("/api/reset").status_code == 200
