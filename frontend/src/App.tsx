import { useCallback, useEffect, useMemo, useState } from 'react';
import { Activity, AlertTriangle, ArrowDown, ArrowUp, BatteryCharging, Bolt, Box, ChevronDown, CircleHelp, Gauge, Leaf, Menu, Pause, Play, RotateCcw, ShieldAlert, Sun, Thermometer, Wind, Zap } from 'lucide-react';

type Alert = { id: string; severity: string; message: string };
type Telemetry = {
  timestamp: string; step: number; simulation: { active: boolean; only: boolean; label: string }; system_status: string;
  sources: { solar_w: number; solar_rated_w: number; wind_w: number; wind_rated_w: number; thermal_w_th: number; thermal_note: string };
  storage: { battery_voltage_v: number; battery_capacity_ah: number; battery_nominal_kwh: number; battery_soc_pct: number; hot_tank_gal: number; hot_tank_level_pct: number; hot_tank_temp_c: number; cold_tank_gal: number; cold_tank_level_pct: number; cold_tank_temp_c: number };
  electrical: { dc_bus_voltage_v: number; dc_bus_current_a: number; inverter_output_w: number; inverter_rated_w: number };
  alerts: Alert[]; recommendation: string; history_point: { step: number; solar_w: number; wind_w: number; thermal_w_th: number; battery_soc_pct: number };
};
const api = async (path: string, method = 'GET', body?: object): Promise<Telemetry> => {
  const response = await fetch(`/api/${path}`, { method, headers: body ? { 'Content-Type': 'application/json' } : undefined, body: body ? JSON.stringify(body) : undefined });
  if (!response.ok) throw new Error(`API request failed (${response.status})`);
  return response.json();
};
const fmt = (n: number) => new Intl.NumberFormat('en-US').format(Math.round(n));

function Tower({ data }: { data: Telemetry }) {
  const [yaw, setYaw] = useState(0); const [selected, setSelected] = useState('Tower core');
  const layers = ['Solar array', 'Wind rotor', 'Thermal store', 'Battery + DC bus'];
  return <section className="panel tower-panel">
    <div className="panel-heading"><div><span className="eyebrow">SYSTEM OVERVIEW</span><h2>Power tower</h2></div><button className="icon-button" title="Rotate tower" onClick={() => setYaw((yaw + 45) % 360)}><RotateCcw size={16}/></button></div>
    <div className="tower-scene" style={{'--yaw': `${yaw}deg`} as React.CSSProperties} aria-label="Interactive isometric conceptual tower visualization">
      <div className="tower-grid"></div><div className="tower-model">
        <button className={`tower-part rotor ${selected === 'Wind rotor' ? 'chosen' : ''}`} onClick={() => setSelected('Wind rotor')} aria-label="Select wind rotor"><span className="blade b1"></span><span className="blade b2"></span><span className="blade b3"></span><i></i></button>
        <button className={`tower-part solar ${selected === 'Solar array' ? 'chosen' : ''}`} onClick={() => setSelected('Solar array')} aria-label="Select solar array"><span></span><span></span><span></span></button>
        <button className={`tower-part core ${selected === 'Tower core' ? 'chosen' : ''}`} onClick={() => setSelected('Tower core')} aria-label="Select tower core"><i></i><i></i><i></i><b></b></button>
        <button className={`tower-part tank tank-hot ${selected === 'Hot tank' ? 'chosen' : ''}`} onClick={() => setSelected('Hot tank')} aria-label="Select hot tank"><span></span></button>
        <button className={`tower-part tank tank-cold ${selected === 'Cold tank' ? 'chosen' : ''}`} onClick={() => setSelected('Cold tank')} aria-label="Select cold tank"><span></span></button>
        <button className={`tower-part base ${selected === 'Battery + DC bus' ? 'chosen' : ''}`} onClick={() => setSelected('Battery + DC bus')} aria-label="Select battery and DC bus"><span></span></button>
      </div>
      <div className="tower-label label-solar"><Sun size={12}/> SOLAR</div><div className="tower-label label-wind"><Wind size={12}/> WIND</div><div className="tower-label label-thermal"><Thermometer size={12}/> THERMAL</div>
      <div className="tower-caption"><span>{selected}</span><small>Concept visualization · not to scale</small></div>
    </div>
    <div className="layer-list">{layers.map((l, i) => <button key={l} className={selected === l ? 'layer-active' : ''} onClick={() => setSelected(l)}><span className={`layer-dot dot-${i}`}></span>{l}<ChevronDown size={13}/></button>)}</div>
  </section>;
}
function Trend({ history }: { history: Telemetry['history_point'][] }) {
  const points = history.slice(-24); const max = Math.max(100, ...points.flatMap(p => [p.solar_w, p.wind_w, p.thermal_w_th]));
  const line = (key: 'solar_w'|'wind_w'|'thermal_w_th') => points.map((p, i) => `${points.length < 2 ? 0 : i / (points.length - 1) * 100},${95 - p[key] / max * 80}`).join(' ');
  return <section className="panel trend-panel"><div className="panel-heading"><div><span className="eyebrow">LIVE SIMULATION · LAST 48 SECONDS</span><h2>Energy flow history</h2></div><span className="chart-tag"><span></span> W · simulated</span></div>
    <div className="chart"><div className="chart-y"><span>{fmt(max)} W</span><span>{fmt(max*.5)} W</span><span>0 W</span></div><svg viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="Simulated solar, wind and thermal output history"><path className="chart-grid" d="M0 15H100 M0 55H100 M0 95H100"/><polyline className="line solar-line" points={line('solar_w')}/><polyline className="line wind-line" points={line('wind_w')}/><polyline className="line thermal-line" points={line('thermal_w_th')}/></svg></div>
    <div className="chart-legend"><span><i className="solar-key"/>Solar electric</span><span><i className="wind-key"/>Wind electric</span><span><i className="thermal-key"/>Thermal heat (Wth)</span></div>
  </section>;
}
function Meter({ label, value, unit, pct, tone, icon: Icon, detail }: { label: string; value: string; unit?: string; pct: number; tone: string; icon: typeof Sun; detail: string }) {
  return <article className="metric-card"><div className="metric-top"><span className={`metric-icon ${tone}`}><Icon size={17}/></span><span className="sim-label">SIM</span></div><div className="metric-label">{label}</div><div className="metric-value">{value}<small>{unit}</small></div><div className="meter-track"><i className={tone} style={{width: `${Math.min(100, Math.max(0, pct))}%`}}/></div><div className="metric-detail">{detail}</div></article>;
}
export default function App() {
  const [data, setData] = useState<Telemetry | null>(null); const [history, setHistory] = useState<Telemetry['history_point'][]>([]); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const refresh = useCallback(async (tick = false) => { try { const next = await api(tick ? 'tick' : 'state', tick ? 'POST' : 'GET'); setData(next); setHistory(h => [...h, next.history_point].slice(-60)); setError(''); } catch { setError('API unavailable — start the FastAPI simulator to view simulated telemetry.'); } }, []);
  useEffect(() => { void refresh(); const id = window.setInterval(() => void refresh(true), 2000); return () => window.clearInterval(id); }, [refresh]);
  const act = async (path: string, method = 'POST', body?: object) => { setBusy(true); try { const next = await api(path, method, body); setData(next); setHistory(h => [...h, next.history_point].slice(-60)); setError(''); } catch { setError('Simulator request failed. Check that the local FastAPI service is running.'); } finally { setBusy(false); } };
  const active = data?.simulation.active ?? false;
  const activeAlerts = data?.alerts ?? [];
  const totalElectric = useMemo(() => (data?.sources.solar_w ?? 0) + (data?.sources.wind_w ?? 0), [data]);
  return <main className="app-shell">
    <aside className="sidebar"><div className="brand"><div className="brand-mark"><Zap size={20}/></div><div>FIELDNOTE<span>ENERGY SYSTEMS</span></div></div><div className="nav-label">WORKSPACE</div><a className="nav-item selected"><Activity size={17}/>Overview<span className="nav-pill">V1</span></a><a className="nav-item"><Box size={17}/>System model</a><a className="nav-item"><Gauge size={17}/>Telemetry</a><div className="nav-label nav-bottom">SYSTEM</div><div className="hardware-card"><span className="lock-dot"></span><div><b>Hardware bridge</b><small>Disabled · not configured</small></div><CircleHelp size={15}/></div><div className="sidebar-foot">LOCAL DEMO <span>v1.0.0</span></div></aside>
    <div className="main-area"><header className="topbar"><div className="mobile-brand"><Menu size={18}/><b>POWER TOWER</b></div><div className="breadcrumb">Workspace <span>/</span> <b>Power Tower V1</b></div><div className="top-actions"><span className="sim-chip"><i></i> SIMULATION MODE</span><span className="user-avatar">PT</span></div></header>
      <div className="content"><section className="page-title"><div><div className="eyebrow">LOCAL PROTOTYPE <span>·</span> NOT A CONTROL SYSTEM</div><h1>Energy overview</h1><p>Explore a conceptual hybrid tower using simulated sensor data.</p></div><div className="title-actions"><span className={`status-chip ${data?.system_status === 'shutdown_simulated' ? 'status-danger' : ''}`}><i></i>{data?.system_status === 'shutdown_simulated' ? 'SIM SHUTDOWN' : active ? 'SIM ONLINE' : 'SIM PAUSED'}</span><button className="control-button" disabled={busy || !data} onClick={() => void act('simulation', 'POST', {running: !active})}>{active ? <Pause size={15}/> : <Play size={15}/>} {active ? 'Pause' : 'Resume'}</button><button className="shutdown-button" disabled={busy || !data || data.system_status === 'shutdown_simulated'} onClick={() => void act('shutdown')}><ShieldAlert size={15}/> E-stop simulation</button></div></section>
      {error && <div className="connection-alert"><AlertTriangle size={17}/>{error}</div>}
      <div className="sim-banner"><span><AlertTriangle size={16}/></span><div><b>SIMULATED VALUES — NOT PHYSICAL MEASUREMENTS</b><p>Live values below are generated by software. No equipment is connected or controlled.</p></div><span className="banner-time">{data?.timestamp ?? 'Waiting for simulator'}</span></div>
      <div className="section-heading"><div><h2>Generation & storage</h2><p>Illustrative telemetry · all values simulated</p></div><span className="last-update"><i></i> {data?.timestamp || '—'}</span></div>
      <div className="metrics-grid">
        <Meter label="Solar input" value={fmt(data?.sources.solar_w ?? 0)} unit="W" pct={(data?.sources.solar_w ?? 0)/15} tone="tone-solar" icon={Sun} detail={`of ${fmt(data?.sources.solar_rated_w ?? 1500)} W rated`} />
        <Meter label="Wind input" value={fmt(data?.sources.wind_w ?? 0)} unit="W" pct={(data?.sources.wind_w ?? 0)/4} tone="tone-wind" icon={Wind} detail="Conceptual electric input" />
        <Meter label="Thermal collection" value={fmt(data?.sources.thermal_w_th ?? 0)} unit="Wth" pct={(data?.sources.thermal_w_th ?? 0)/4} tone="tone-thermal" icon={Thermometer} detail="Heat only · not electric generation" />
        <Meter label="Battery state" value={`${data?.storage.battery_soc_pct ?? 0}`} unit="%" pct={data?.storage.battery_soc_pct ?? 0} tone="tone-battery" icon={BatteryCharging} detail="48 V · 100 Ah · 4.8 kWh nominal" />
      </div>
      <div className="dashboard-grid"><Tower data={data ?? emptyData}/><div className="right-stack"><section className="panel tanks-panel"><div className="panel-heading"><div><span className="eyebrow">THERMAL STORAGE</span><h2>Water tanks</h2></div><span className="concept-tag">CONCEPT ONLY</span></div><div className="tank-row"><Tank name="Hot storage" level={data?.storage.hot_tank_level_pct ?? 0} temp={data?.storage.hot_tank_temp_c ?? 0} hot/><Tank name="Cold storage" level={data?.storage.cold_tank_level_pct ?? 0} temp={data?.storage.cold_tank_temp_c ?? 0}/></div><p className="tank-note">100 US gal each · storage volumes are conceptual. Thermal values do not imply electricity generation.</p></section>
        <section className="panel electrical-panel"><div className="panel-heading"><div><span className="eyebrow">ELECTRICAL PATH</span><h2>DC bus & inverter</h2></div><span className="sim-label">SIM</span></div><div className="electrical-readings"><Reading icon={Bolt} label="DC bus" value={`${data?.electrical.dc_bus_voltage_v ?? 0}`} unit="V"/><Reading icon={Activity} label="Bus current" value={`${data?.electrical.dc_bus_current_a ?? 0}`} unit="A"/><Reading icon={Zap} label="Inverter output" value={fmt(data?.electrical.inverter_output_w ?? 0)} unit="W"/></div><div className="output-bar"><span>Modeled electric inputs</span><b>{fmt(totalElectric)} W</b></div><small className="subtle">Inverter model rated 1,200 W · no physical inverter connected</small></section></div></div>
      <div className="lower-grid"><Trend history={history}/><div className="right-stack"><section className="panel ai-panel"><div className="panel-heading"><div><span className="eyebrow">ENERGY MANAGEMENT</span><h2><span className="ai-spark">✳</span> AI operator</h2></div><span className="rule-tag">RULE-BASED DEMO</span></div><p className="ai-copy">{data?.recommendation ?? 'Waiting for simulated telemetry.'}</p><div className="ai-foot"><span><i></i> Advisory only · no controls</span><span>SIMULATED</span></div></section>
      <section className="panel alerts-panel"><div className="panel-heading"><div><span className="eyebrow">SAFETY MONITORING</span><h2>Alerts <span className="count-badge">{activeAlerts.length}</span></h2></div><span className="sim-label">SIM</span></div>{activeAlerts.length ? <ul className="alert-list">{activeAlerts.map(a => <li key={a.id} className={a.severity}><AlertTriangle size={15}/><span>{a.message}</span></li>)}</ul> : <div className="clear-alerts"><span><ShieldAlert size={16}/></span><div><b>No active simulated alerts</b><small>Temperature · voltage · current · water · E-stop monitored</small></div></div>}{data?.system_status === 'shutdown_simulated' && <button className="reset-button" onClick={() => void act('reset')}><RotateCcw size={13}/> Reset shutdown simulation</button>}</section></div></div>
      <footer className="disclaimer"><span><CircleHelp size={15}/></span><p><b>Prototype disclaimer.</b> Software simulation only; values are not measured performance. Hardware integration remains disabled pending qualified electrical-engineer review. Thermal collection is represented as heat; no net electricity claim is made. This V1 prototype is separate from future global tower and AI blimp concepts.</p></footer>
      </div>
    </div>
  </main>;
}
function Tank({name,level,temp,hot}: {name:string;level:number;temp:number;hot?:boolean}) { return <div className="tank-unit"><div className="tank-title"><span className={hot?'tank-color hot':'tank-color cold'}></span>{name}<b>{Math.round(level)}%</b></div><div className={`tank-vessel ${hot?'hot-vessel':'cold-vessel'}`}><div className="water-fill" style={{height:`${level}%`}}></div><div className="tank-ribs"></div><span className="tank-temp">{temp.toFixed(1)}°C</span></div><div className="tank-capacity"><span>{hot?'HOT':'COLD'} · SIMULATED</span><b>100 gal</b></div></div>; }
function Reading({icon:Icon,label,value,unit}:{icon:typeof Bolt;label:string;value:string;unit:string}) {return <div className="reading"><span><Icon size={14}/>{label}</span><b>{value}<small>{unit}</small></b></div>;}
const emptyData: Telemetry = {timestamp:'—',step:0,simulation:{active:false,only:true,label:'SIMULATED'},system_status:'paused_simulation',sources:{solar_w:0,solar_rated_w:1500,wind_w:0,wind_rated_w:400,thermal_w_th:0,thermal_note:''},storage:{battery_voltage_v:48,battery_capacity_ah:100,battery_nominal_kwh:4.8,battery_soc_pct:0,hot_tank_gal:100,hot_tank_level_pct:0,hot_tank_temp_c:0,cold_tank_gal:100,cold_tank_level_pct:0,cold_tank_temp_c:0},electrical:{dc_bus_voltage_v:0,dc_bus_current_a:0,inverter_output_w:0,inverter_rated_w:1200},alerts:[],recommendation:'',history_point:{step:0,solar_w:0,wind_w:0,thermal_w_th:0,battery_soc_pct:0}};
