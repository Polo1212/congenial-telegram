from __future__ import annotations

from dataclasses import asdict, dataclass
from math import sin


@dataclass
class Simulator:
    """Deterministic illustrative telemetry. Never connected to physical devices."""

    step: int = 0
    running: bool = True
    emergency_shutdown: bool = False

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
        self.emergency_shutdown = False
        return self.state()

    def state(self) -> dict:
        t = self.step
        daylight = max(0.0, sin((t % 120) / 120 * 3.14159))
        solar = round(1500 * daylight * (0.82 + 0.08 * sin(t / 7)))
        wind = round(180 + 120 * sin(t / 9) + 35 * sin(t / 3))
        wind = max(0, min(400, wind))
        thermal = round(260 * daylight * (0.8 + 0.1 * sin(t / 11)))
        battery_soc = round(max(10, min(98, 68 + 19 * sin(t / 24))), 1)
        battery_voltage = round(48 + 1.4 * sin(t / 13), 1)
        bus_voltage = round(48 + 1.8 * sin(t / 10), 1)
        current = round((solar + wind) / max(bus_voltage, 1) * 0.78, 1)
        hot_temp = round(48 + 5 * sin(t / 18), 1)
        cold_temp = round(12 + 2 * sin(t / 15), 1)
        hot_level = round(74 + 8 * sin(t / 20), 1)
        cold_level = round(67 + 10 * sin(t / 23), 1)
        inverter = round(min(1200, max(0, solar + wind - 180)), 1)
        if self.emergency_shutdown:
            solar = wind = thermal = current = inverter = 0
        alerts = []
        if hot_temp >= 55:
            alerts.append({"id": "overtemperature", "severity": "critical", "message": "Hot tank temperature is at or above the simulated 55°C alert threshold."})
        if bus_voltage >= 54:
            alerts.append({"id": "overvoltage", "severity": "critical", "message": "DC bus is at or above the simulated 54 V alert threshold."})
        if bus_voltage <= 42:
            alerts.append({"id": "undervoltage", "severity": "critical", "message": "DC bus is at or below the simulated 42 V alert threshold."})
        if current >= 35:
            alerts.append({"id": "overcurrent", "severity": "warning", "message": "DC bus current is at or above the simulated 35 A alert threshold."})
        if min(hot_level, cold_level) <= 20:
            alerts.append({"id": "low-water", "severity": "warning", "message": "A conceptual tank is at or below the simulated 20% low-water threshold."})
        if self.emergency_shutdown:
            alerts.append({"id": "emergency-shutdown", "severity": "critical", "message": "Emergency shutdown is latched in simulation; simulated outputs are zero."})
        if self.emergency_shutdown:
            recommendation = "Shutdown simulation is latched. Review the simulated alert state before using the demo reset."
        elif battery_soc < 35:
            recommendation = "Simulated battery reserve is low. Prioritize conserving modeled electrical loads."
        elif solar > 700:
            recommendation = "Simulated solar input is available. The rule-based demo recommends charging the modeled battery."
        else:
            recommendation = "Simulated inputs are variable. Maintain the modeled reserve and monitor alerts."
        return {
            "timestamp": f"T+{t * 2:04d}s", "step": t,
            "simulation": {"active": self.running and not self.emergency_shutdown, "only": True, "label": "SIMULATED — NOT MEASURED"},
            "system_status": "shutdown_simulated" if self.emergency_shutdown else ("online_simulation" if self.running else "paused_simulation"),
            "sources": {"solar_w": solar, "solar_rated_w": 1500, "wind_w": wind, "wind_rated_w": 400, "thermal_w_th": thermal, "thermal_note": "Thermal collection shown as heat only; no net-electricity claim."},
            "storage": {"battery_voltage_v": battery_voltage, "battery_capacity_ah": 100, "battery_nominal_kwh": 4.8, "battery_soc_pct": battery_soc, "hot_tank_gal": 100, "hot_tank_level_pct": hot_level, "hot_tank_temp_c": hot_temp, "cold_tank_gal": 100, "cold_tank_level_pct": cold_level, "cold_tank_temp_c": cold_temp},
            "electrical": {"dc_bus_voltage_v": bus_voltage, "dc_bus_current_a": current, "inverter_output_w": inverter, "inverter_rated_w": 1200},
            "alerts": alerts,
            "recommendation": recommendation,
            "history_point": {"step": t, "solar_w": solar, "wind_w": wind, "thermal_w_th": thermal, "battery_soc_pct": battery_soc},
        }

    def hardware_status(self) -> dict:
        return {"enabled": False, "configured": False, "status": "DISABLED — ENGINEERING REVIEW REQUIRED", "message": "No hardware integrations or physical control are implemented. Any future integration requires qualified electrical-engineer review and configuration."}
