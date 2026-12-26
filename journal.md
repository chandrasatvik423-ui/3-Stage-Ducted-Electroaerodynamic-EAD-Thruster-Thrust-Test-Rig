# Build Journal — 3-Stage Ducted Electroaerodynamic (MSD-EAD) Thruster

Engineering log tracking research, physics simulation, CAD design iterations, 3D printing, and benchtop thrust testing for the 3-Stage Ducted Ionic-Wind (MSD-EAD) Thruster.

## Entry 1 — Literature Review & Physics Feasibility Analysis (2026-12-26)

- **Goal:** Investigate whether atmospheric plasma propulsion can replace spinning drone propellers and identify a realistic, testable benchtop aerospace research prototype.
- **Key Findings:**
  - Space Hall/ion thrusters require vacuum and produce tiny thrust (millinewtons), so they cannot operate in Earth's atmosphere.
  - Single-stage atmospheric electroaerodynamic (EAD) propulsion (demonstrated by MIT AeroAstro's 2018 5 m solid-state glider) operates silently with zero moving parts, but reaches only ~3 N/m² static thrust density.
  - Cascading multiple emitter-collector stages inside an insulating aerodynamic duct (multi-stage ducted EAD, Drew et al. 2023; AIAA Journal Dec 2025) boosts static thrust density to 17.9–26.0 N/m² without moving parts.
- **Design Decision:** Build a 3-stage benchtop ducted EAD thruster (`100 mm` ID × `240 mm` length) mounted on an HX711 digital load-cell test stand to validate a coupled physics model against real experimental thrust data.
- **Critical Material Correction:** Ruled out making the outer duct from iron or steel—conductive metal walls divert high-voltage electric fields radially into the wall, causing flashover and turning the casing into a shock hazard. Switched the duct material to 100% non-conductive **PETG / ABS** with **M3 nylon bolts**.

## Entry 2 — Coupled 1D/2D Python Physics Simulator (`msd_ead_thruster_sim.py`) (2026-12-26)

- **Goal:** Build a deterministic first-principles simulator before 3D printing to size the electrode gaps, wire gauges, ballast resistors, and expected load-cell thrust range.
- **Models Implemented:**
  - Ambient atmosphere calibrated to Hyderabad, India (`25 °C`, `95.1 kPa`, `ρ = 1.111 kg/m³`).
  - Peek's Law corona onset (`V0 = 5.04 kV`) and non-uniform air sparkover limit (`V_arc = 21.32 kV` for a `22 mm` gap).
  - Townsend space-charge I–V law coupled with per-stage `5 MΩ` HV ballast resistors and inter-stage electrostatic shielding (`50 mm` spacing).
  - Coupled 1D momentum balance with Darcy–Weisbach duct wall friction (`0.59 Pa`) and collector drag (`0.72 Pa`).
  - 2D axisymmetric Red-Black SOR Laplace electrostatic field solver proving an insulating PETG wall maintains **76.3%** axial field alignment versus **63.5%** for a grounded metal wall.
- **Verified Simulation Output at 18.50 kV Design Point:**

| Parameter | Simulated Value |
| :--- | :--- |
| Total HV Bus Current (3 stages) | `0.693 mA` |
| Gross EHD Thrust | `87.97 mN` |
| Net Thrust (Load Cell Target) | `77.73 mN` (`7.93 gf`) |
| Net Thrust Density | `9.90 N/m²` |
| Exhaust Air Velocity | `4.22 m/s` (`36.83 g/s`) |
| Total 4S LiPo Input (85% HVPS + ballasts) | `15.09 W` (`1.02 A` at `14.8 V`) |
| System Thrust-to-Power Ratio | `5.15 N/kW` |

- **Artifact:** `msd_ead_simulation_dashboard.png` (4-panel electrostatic map, voltage sweep, stage acceleration, and power budget).

## Entry 3 — Parametric CAD Iterations: V1 → V2 → V2.1 (`msd_ead_3stage_duct_v2.scad`) (2026-12-26)

- **V1 Baseline (`msd_ead_3stage_duct.scad`):** Modeled a `100 mm` ID × `240 mm` duct with 18 radial holes (`Ø 5 mm` top HV+ feeds, bottom Ground returns, and 120° standoff sockets) and exported a watertight binary STL (`11,016` triangles, `0` non-manifold edges).
- **V2 Aerodynamic & Retention Upgrade:** Replaced separate loose collector standoffs with **360° carved collector C-grooves** (`4.4 mm` wide × `2.6 mm` deep at `z = 54, 126, 198 mm`) so `4 mm` smooth aluminum Ground rings lock flush inside the duct wall with minimal drag. Added a quarter-ellipse bellmouth intake (`z = 0–22 mm`), a converging exhaust nozzle (`R = 50 → 46 mm`), and **360° HV creepage barrier ribs** (`z = 43, 115, 187 mm`) to extend surface creepage distance by ~45%. Verified watertight V2 STL (`20,544` triangles, `0` non-manifold edges).
- **V2.1 Printability Fix (OpenSCAD Visual Review):** After inspecting the `top_half` render in OpenSCAD, the initial `2.0–2.6 mm` emitter pylons looked too narrow and fragile for reliable PETG printing. Broadened all 9 integral emitter pylons to a **6.5–7.0 mm wide root gusset tapering to a 5.0–5.4 mm rounded saddle head** with a `1.4 mm` carved wire-capture slot at `R = 36.0 mm` (`Ø 72 mm` wire ring).
- **Next Step:** Export `top_half` and `bottom_half` STLs from OpenSCAD, order BOM components (PETG filament, M3 nylon screws, 4 mm aluminum wire, 35–36 AWG stainless/nichrome wire, 1 MΩ through-hole resistors, YZC-131 + HX711), and begin fabrication.

## Entry 4 — 3D Printing & Clamshell Dry-Fit ([Pending])

- **Print Settings:** PETG, `0.2 mm` layer height, 4 perimeters, 25–30% gyroid infill, printed upright on the flat exhaust rim.
- **Log Notes:** `[Add photos of printed top_half and bottom_half, measured inner diameter, and M3 nylon bolt alignment check here.]`

## Entry 5 — Ring Fabrication, Wiring & Load-Cell Stand Assembly ([Pending])

- **Tasks:** Form 3× `Ø 100.8 mm` smooth `4 mm` aluminum Ground rings into carved C-grooves; tension 3× `Ø 72 mm` `0.15 mm` emitter wires into broad pylon saddles; pot `5 MΩ` ballast networks on top HV+ bus; calibrate `YZC-131` + `HX711` load cell on wooden/acrylic stand.
- **Log Notes:** `[Add close-up assembly photos and load-cell calibration offset here.]`

## Entry 6 — Benchtop Thrust Testing & Model Validation ([Pending])

- **Test Plan:** Sweep current-limited (`≤ 1–2 mA`) DC supply from `6 kV` to `18.5 kV` inside clear acrylic safety shield; record load-cell thrust (`gf` / `mN`) and supply current (`mA`) at 1 kV steps; overlay experimental curve against `msd_ead_thruster_sim.py`.
- **Log Notes:** `[Add measured thrust-vs-voltage table, error bars, and comparison plot here.]`
