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


def test_scenario_configuration_preserves_simulation_step_and_is_validated():
    sim = Simulator(step=7)
    state = sim.configure(storage_medium="water", solar_generation_kw=0.8, load_shedding_enabled=False)
    assert state["step"] == 7
    assert state["controls"]["storage_medium"] == "water"
    assert state["sources"]["solar_w"] == 800
    assert state["controls"]["load_shedding_enabled"] is False


def test_battery_dispatch_is_limited_and_deep_discharge_inhibits_it():
    state = Simulator().configure(solar_generation_kw=0, wind_speed_ms=0, demand_w=2000, battery_soc_pct=50, power_setpoint_w=1200)
    assert state["storage"]["battery_dispatch_w"] <= state["storage"]["dispatch_limit_w"]
    depleted = Simulator().configure(solar_generation_kw=0, wind_speed_ms=0, demand_w=1000, battery_soc_pct=4.9)
    assert depleted["storage"]["battery_dispatch_w"] == 0
    assert "battery_deep_discharge" in depleted["safety"]["safe_mode_reasons"]


def test_high_wind_curtailment_safe_mode_and_recovery():
    sim = Simulator()
    state = sim.configure(wind_speed_ms=25.1)
    assert state["sources"]["wind_w"] == 0
    assert "wind_overspeed" in state["safety"]["safe_mode_reasons"]
    recovered = sim.configure(wind_speed_ms=8)
    assert recovered["safety"]["safe_mode"] is False
    assert recovered["sources"]["wind_w"] > 0


def test_unmet_demand_and_switchable_load_shedding():
    sim = Simulator()
    shed = sim.configure(solar_generation_kw=0, wind_speed_ms=0, demand_w=2000, battery_soc_pct=50)
    assert shed["electrical"]["unmet_demand_w"] > 0
    assert shed["electrical"]["load_shed_w"] == shed["electrical"]["unmet_demand_w"]
    no_shed = sim.configure(load_shedding_enabled=False)
    assert no_shed["electrical"]["load_shed_w"] == 0
    assert any(a["id"] == "load-shedding-disabled" for a in no_shed["alerts"])


def test_bus_protection_blocks_dispatch_and_output_and_recovers():
    sim = Simulator()
    low = sim.configure(bus_voltage_v=40)
    assert low["safety"]["bus_protection_active"] is True
    assert low["storage"]["battery_dispatch_w"] == 0
    assert low["electrical"]["inverter_output_w"] == 0
    assert "bus_undervoltage" in low["safety"]["safe_mode_reasons"]
    recovered = sim.configure(bus_voltage_v=48)
    assert recovered["safety"]["safe_mode"] is False


def test_water_and_thermal_storage_are_heat_only_and_never_electric_supply():
    for medium in ("water", "thermal"):
        state = Simulator().configure(storage_medium=medium, demand_w=500)
        assert state["storage"]["water_thermal_dispatch_w_th"] >= 0
        assert state["storage"]["battery_dispatch_w"] == 0
        assert "no net-electricity claim" in state["sources"]["thermal_note"]


def test_frontend_cannot_bypass_interlocks_through_configuration_api():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    state = client.post("/api/config", json={"battery_soc_pct": 2, "power_setpoint_w": 1200, "demand_w": 1200}).json()
    assert state["storage"]["battery_dispatch_w"] == 0
    assert state["electrical"]["inverter_output_w"] == 0
    assert client.post("/api/config", json={"solar_generation_kw": 2}).status_code == 422
    assert client.post("/api/config", json={"unexpected_actuator": True}).status_code == 422


def test_shutdown_is_simulated_and_latched():
    sim = Simulator()
    state = sim.shutdown()
    assert state["system_status"] == "shutdown_simulated"
    assert state["electrical"]["inverter_output_w"] == 0
    assert any(a["id"] == "emergency-shutdown" for a in state["alerts"])
    assert sim.tick()["step"] == 0
    assert sim.reset()["system_status"] != "shutdown_simulated"


def test_api_health_and_hardware_integration_remain_disabled():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    assert client.get("/api/health").json()["hardware_enabled"] is False
    status = client.get("/api/hardware-status").json()
    assert status["enabled"] is False
    assert status["configured"] is False
