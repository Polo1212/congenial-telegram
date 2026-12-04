# AI Power Tower V1 — engineering validation status

All prototype values, scenario inputs, safety thresholds and simulator output are simulated. No manufacturer specifications, engineering calculations, or independent validation evidence have been supplied or represented as approved.

| Engineering area | Current status | Required before physical integration |
|---|---|---|
| Battery voltage/current and charge/discharge | Simulation assumptions only | Manufacturer limits, chemistry-specific BMS data, engineering calculations and review |
| DC bus operating voltage and protection | Existing 42 V/54 V simulator warning/interlock thresholds are demonstration-only, not validated limits | Component ratings, fault analysis, protection coordination and independent review |
| Wind turbine operating/cut-out | 25 m/s is a software scenario trigger only | Turbine manufacturer operating/shutdown specs, structural/load analysis and approved braking/isolation design |
| Thermal storage temperatures/pressures | Illustrative temperatures only; pressure not modeled | Tank/pipe/vessel ratings, fluid properties, relief design and applicable code review |
| Water storage/hydraulics | Two conceptual 100-gallon tanks; no pressure or pump model | Vessel ratings, hydraulic calculations, flow/pressure limits and relief/containment review |
| Inverter ratings | 1.2 kW is a dashboard model value only | Actual inverter datasheet, overload/fault characteristics and protection coordination |
| Wire sizing/overcurrent | Not designed or validated | Installation method, conductor ampacity, derating, fault current and protective-device calculations |
| Grounding/bonding/lightning | Not modeled | Site-specific code-compliant design and qualified review |
| Emergency shutdown | Software latch only | Reviewed safety architecture, isolation scheme, hazards analysis and tested physical procedure |

Approval gates: distinguish manufacturer specifications, calculated limits, and independently validated limits in controlled design records; obtain qualified electrical-engineer approval for the complete system, protection architecture, ratings and procedures. No such limits are invented here. Hardware integration and physical actuation must remain disabled until these gates are met.
