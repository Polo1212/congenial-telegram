from __future__ import annotations

from dataclasses import dataclass
from math import sin
from typing import Literal

StorageMedium = Literal["battery", "water", "thermal"]

# Demonstration-only thresholds retained from the existing simulator; these are
# not engineering limits and must never be used to protect physical equipment.
BUS_UNDERVOLTAGE_SIM_V = 42.0
BUS_OVERVOLTAGE_SIM_V = 54.0
BATTERY_DEEP_DISCHARGE_SIM_PCT = 5.0
WIND_OVERSPEED_SIM_MS = 25.0


@dataclass
class Simulator:
    """Illustrative simulation only; never connected to physical devices."""

    step: int = 0
    running: bool = True
    emergency_shutdown: bool = False
    storage_medium: StorageMedium = "battery"
    power_setpoint_w: float = 1200.0
    wind_speed_override_ms: float | None = None
    solar_generation_override_kw: float | None = None
    demand_override_w: float | None = None
    battery_soc_override_pct: float | None = None
    bus_voltage_override_v: float | None = None
    load_shedding_enabled: bool = True

    def configure(
        self,
        *,
        storage_medium: StorageMedium | None = None,
        power_setpoint_w: float | None = None,
        wind_speed_ms: float | None = None,
        solar_generation_kw: float | None = None,
        demand_w: float | None = None,
        battery_soc_pct: float | None = None,
        bus_voltage_v: float | None = None,
        load_shedding_enabled: bool | None = None,
    ) -> dict:
        """Apply simulation inputs in place without resetting the simulation step."""
        if storage_medium is not None:
            self.storage_medium = storage_medium
        if power_setpoint_w is not None:
            self.power_setpoint_w = power_setpoint_w
        if wind_speed_ms is not None:
            self.wind_speed_override_ms = wind_speed_ms
        if solar_generation_kw is not None:
            self.solar_generation_override_kw = solar_generation_kw
        if demand_w is not None:
            self.demand_override_w = demand_w
        if battery_soc_pct is not None:
            self.battery_soc_override_pct = battery_soc_pct
        if bus_voltage_v is not None:
            self.bus_voltage_override_v = bus_voltage_v
        if load_shedding_enabled is not None:
            self.load_shedding_enabled = load_shedding_enabled
        return self.state()

    def tick(self) -> dict:
        if self.running and not self.emergency_shutdown:
            self.step += 1
        return self.state()

    def pause(self, running: bool) -> dict:
        self.running = running
        return self.state()

    def shutdown(self) -> dict:
        self.emergency_shutdown = True
        return self.state()

    def reset(self) -> dict:
        """Clear the software-only shutdown latch; no physical action is possible."""
        self.emergency_shutdown = False
        return self.state()

    def state(self) -> dict:
        t = self.step
        daylight = max(0.0, sin((t % 120) / 120 * 3.14159))
        solar = round(1500 * daylight * (0.82 + 0.08 * sin(t / 7)))
        if self.solar_generation_override_kw is not None:
            solar = round(self.solar_generation_override_kw * 1000)
        wind_speed = self.wind_speed_override_ms
        if wind_speed is None:
            wind_speed = max(0.0, 8.0 + 3.0 * sin(t / 9) + 1.0 * sin(t / 3))
        wind_speed = round(wind_speed, 1)
        wind_overspeed = wind_speed > WIND_OVERSPEED_SIM_MS
        # Illustrative capped curve only; not a turbine performance model.
        wind = 0 if wind_overspeed else round(min(400, 400 * (wind_speed / 12) ** 3))
        thermal = round(260 * daylight * (0.8 + 0.1 * sin(t / 11)))
        battery_soc = self.battery_soc_override_pct
        if battery_soc is None:
            battery_soc = round(max(10, min(98, 68 + 19 * sin(t / 24))), 1)
        battery_voltage = round(48 + 1.4 * sin(t / 13), 1)
        bus_voltage = self.bus_voltage_override_v
        if bus_voltage is None:
            bus_voltage = round(48 + 1.8 * sin(t / 10), 1)
        hot_temp = round(48 + 5 * sin(t / 18), 1)
        cold_temp = round(12 + 2 * sin(t / 15), 1)
        hot_level = round(74 + 8 * sin(t / 20), 1)
        cold_level = round(67 + 10 * sin(t / 23), 1)
        demand = self.demand_override_w if self.demand_override_w is not None else 500.0

        reasons: list[str] = []
        if wind_overspeed:
            reasons.append("wind_overspeed")
        if battery_soc <= BATTERY_DEEP_DISCHARGE_SIM_PCT:
            reasons.append("battery_deep_discharge")
        if bus_voltage <= BUS_UNDERVOLTAGE_SIM_V:
            reasons.append("bus_undervoltage")
        elif bus_voltage >= BUS_OVERVOLTAGE_SIM_V:
            reasons.append("bus_overvoltage")
        if self.emergency_shutdown:
            reasons.append("emergency_shutdown_simulated")

        battery_dispatch = 0.0
        water_thermal_dispatch = 0.0
        if not reasons:
            renewable = solar + wind
            remaining_demand = max(0.0, demand - renewable)
            if self.storage_medium == "battery":
                battery_dispatch = min(remaining_demand, max(0.0, self.power_setpoint_w - renewable), 600.0)
            else:
                # Water/thermal dispatch is heat only, never electrical supply.
                water_thermal_dispatch = min(float(thermal), max(0.0, demand))

        if self.emergency_shutdown:
            solar = wind = thermal = 0
            battery_dispatch = water_thermal_dispatch = 0.0
        available_electric = solar + wind + battery_dispatch
        # Bus protection and safety conditions are enforced server-side. UI controls
        # cannot force output past this modeled interlock.
        bus_protection_active = any(r in reasons for r in ("bus_undervoltage", "bus_overvoltage", "wind_overspeed", "battery_deep_discharge", "emergency_shutdown_simulated"))
        inverter_output = 0 if bus_protection_active else round(min(available_electric, self.power_setpoint_w, 1200.0))
        served_demand = min(demand, inverter_output)
        unmet_demand = round(max(0.0, demand - served_demand), 1)
        load_shed = unmet_demand if self.load_shedding_enabled else 0.0
        current = round(available_electric / max(bus_voltage, 1), 1)
        alerts = []
        if hot_temp >= 55:
            alerts.append({"id": "overtemperature", "severity": "critical", "message": "Hot tank temperature is at or above the simulated 55°C alert threshold."})
        if bus_voltage >= BUS_OVERVOLTAGE_SIM_V:
            alerts.append({"id": "overvoltage", "severity": "critical", "message": "DC bus is at or above the simulated 54 V demonstration threshold."})
        if bus_voltage <= BUS_UNDERVOLTAGE_SIM_V:
            alerts.append({"id": "undervoltage", "severity": "critical", "message": "DC bus is at or below the simulated 42 V demonstration threshold."})
        if current >= 35:
            alerts.append({"id": "overcurrent", "severity": "warning", "message": "DC bus current is at or above the simulated 35 A demonstration threshold."})
        if min(hot_level, cold_level) <= 20:
            alerts.append({"id": "low-water", "severity": "warning", "message": "A conceptual tank is at or below the simulated 20% low-water threshold."})
        if wind_overspeed:
            alerts.append({"id": "wind-overspeed", "severity": "critical", "message": "Simulated wind speed exceeds 25 m/s; modeled wind generation is curtailed."})
        if battery_soc <= BATTERY_DEEP_DISCHARGE_SIM_PCT:
            alerts.append({"id": "battery-deep-discharge", "severity": "critical", "message": "Simulated battery state of charge is at or below 5%; battery dispatch is inhibited."})
        if unmet_demand > 0:
            alerts.append({"id": "unmet-demand", "severity": "warning", "message": f"Simulated demand exceeds available modeled supply by {unmet_demand:.1f} W."})
        if unmet_demand > 0 and not self.load_shedding_enabled:
            alerts.append({"id": "load-shedding-disabled", "severity": "critical", "message": "Unmet demand is present and simulated load shedding is disabled."})
        if self.emergency_shutdown:
            alerts.append({"id": "emergency-shutdown", "severity": "critical", "message": "Emergency shutdown is latched in simulation; simulated outputs are zero."})

        safe_mode = bool(reasons)
        if self.emergency_shutdown:
            recommendation = "Shutdown simulation is latched. Review the simulated alert state before using the demo reset."
        elif safe_mode:
            recommendation = "Automatic simulation safe mode is active: modeled unsafe output and storage dispatch are inhibited."
        elif battery_soc < 35:
            recommendation = "Simulated battery reserve is low. Prioritize conserving modeled electrical loads."
        elif solar > 700:
            recommendation = "Simulated solar input is available. The rule-based demo recommends charging the modeled battery."
        else:
            recommendation = "Simulated inputs are variable. Maintain the modeled reserve and monitor alerts."
        return {
            "timestamp": f"T+{t * 2:04d}s", "step": t,
            "simulation": {"active": self.running and not self.emergency_shutdown, "only": True, "label": "SIMULATED — NOT MEASURED"},
            "system_status": "shutdown_simulated" if self.emergency_shutdown else ("safe_mode_simulation" if safe_mode else ("online_simulation" if self.running else "paused_simulation")),
            "safety": {"safe_mode": safe_mode, "safe_mode_reasons": reasons, "bus_protection_active": bus_protection_active, "wind_overspeed": wind_overspeed, "wind_cutout_threshold_ms": WIND_OVERSPEED_SIM_MS, "thresholds_are_simulation_assumptions": True},
            "controls": {"storage_medium": self.storage_medium, "power_setpoint_w": self.power_setpoint_w, "demand_w": demand, "load_shedding_enabled": self.load_shedding_enabled},
            "sources": {"solar_w": solar, "solar_rated_w": 1500, "wind_w": wind, "wind_speed_ms": wind_speed, "wind_rated_w": 400, "thermal_w_th": thermal, "thermal_note": "Thermal collection shown as heat only; no net-electricity claim."},
            "storage": {"dispatch_medium": self.storage_medium, "battery_voltage_v": battery_voltage, "battery_capacity_ah": 100, "battery_nominal_kwh": 4.8, "battery_soc_pct": battery_soc, "battery_dispatch_w": round(battery_dispatch, 1), "water_thermal_dispatch_w_th": round(water_thermal_dispatch, 1), "dispatch_limit_w": 600, "hot_tank_gal": 100, "hot_tank_level_pct": hot_level, "hot_tank_temp_c": hot_temp, "cold_tank_gal": 100, "cold_tank_level_pct": cold_level, "cold_tank_temp_c": cold_temp},
            "electrical": {"dc_bus_voltage_v": bus_voltage, "dc_bus_current_a": current, "inverter_output_w": inverter_output, "inverter_rated_w": 1200, "demand_w": demand, "served_demand_w": round(served_demand, 1), "unmet_demand_w": unmet_demand, "load_shed_w": load_shed, "available_generation_w": solar + wind},
            "alerts": alerts,
            "recommendation": recommendation,
            "history_point": {"step": t, "solar_w": solar, "wind_w": wind, "thermal_w_th": thermal, "battery_soc_pct": battery_soc},
        }

    def hardware_status(self) -> dict:
        return {"enabled": False, "configured": False, "status": "DISABLED — ENGINEERING REVIEW REQUIRED", "message": "No hardware integrations or physical control are implemented. Any future integration requires qualified electrical-engineer review and approval."}
