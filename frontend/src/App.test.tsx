import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';

const simulatedState = {
  timestamp: 'T+0000s', step: 0,
  simulation: { active: true, only: true, label: 'SIMULATED — NOT MEASURED' },
  system_status: 'online_simulation',
  safety: { safe_mode: false, safe_mode_reasons: [], bus_protection_active: false },
  controls: { storage_medium: 'battery', power_setpoint_w: 1200, demand_w: 500, load_shedding_enabled: true },
  sources: { solar_w: 500, solar_rated_w: 1500, wind_w: 100, wind_speed_ms: 8, wind_rated_w: 400, thermal_w_th: 20, thermal_note: 'Heat only.' },
  storage: { battery_voltage_v: 48, battery_capacity_ah: 100, battery_nominal_kwh: 4.8, battery_soc_pct: 65, battery_dispatch_w: 0, water_thermal_dispatch_w_th: 10, dispatch_limit_w: 600, hot_tank_gal: 100, hot_tank_level_pct: 70, hot_tank_temp_c: 45, cold_tank_gal: 100, cold_tank_level_pct: 60, cold_tank_temp_c: 12 },
  electrical: { dc_bus_voltage_v: 48, dc_bus_current_a: 12, inverter_output_w: 600, inverter_rated_w: 1200, demand_w: 500, served_demand_w: 500, unmet_demand_w: 0, load_shed_w: 0, available_generation_w: 600 },
  alerts: [], recommendation: 'Simulation advisory.',
  history_point: { step: 0, solar_w: 500, wind_w: 100, thermal_w_th: 20, battery_soc_pct: 65 },
};

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => simulatedState }));
});

describe('simulation dashboard', () => {
  it('labels simulated performance and renders operating values', async () => {
    render(<App />);
    expect(await screen.findByText(/SIMULATED VALUES — NOT PHYSICAL MEASUREMENTS/)).toBeTruthy();
    expect(screen.getByText('Wind speed')).toBeTruthy();
    expect(screen.getByText('Safe mode')).toBeTruthy();
    expect(screen.getByText(/Hardware integration remains disabled/)).toBeTruthy();
  });

  it('sends valid scenario changes to backend without implying local interlock bypass', async () => {
    render(<App />);
    await screen.findByLabelText('Wind speed (m/s)');
    fireEvent.change(screen.getByLabelText('Wind speed (m/s)'), { target: { value: '26' } });
    await waitFor(() => expect(fetch).toHaveBeenCalledWith('/api/config', expect.objectContaining({ method: 'POST' })));
  });

  it('supports saving and restoring simulation scenarios locally', async () => {
    render(<App />);
    await screen.findByRole('button', { name: /save scenario/i });
    fireEvent.click(screen.getByRole('button', { name: /save scenario/i }));
    expect(screen.getByText(/Scenario saved locally/)).toBeTruthy();
  });
});
