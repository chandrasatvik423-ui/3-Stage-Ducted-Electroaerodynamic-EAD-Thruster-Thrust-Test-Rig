# 3-Stage Ducted Electroaerodynamic (EAD) Thruster & Thrust Test Rig

![Project Banner](images/06_fabricate_project_banner.png)

A 3D-printed, 3-stage ducted electroaerodynamic (ionic wind) benchtop thruster paired with an Arduino Nano + HX711 1 kg digital load-cell measurement stand and a custom coupled 1D/2D Python physics simulator.

## 3D Model & Assembly Render

![Realistic PETG Clamshell Assembly Render](images/03_msd_ead_assembly_render.png)

The thruster duct (`cad/msd_ead_3stage_duct_v2.scad`, V2.1) is a parametric 240 mm x 100 mm ID split-clamshell PETG enclosure with:
- Elliptical bellmouth intake (`z = 0..22 mm`) and converging exhaust nozzle (`z = 216..240 mm`, radius `50 mm -> 46 mm`).
- Three 360-degree carved collector C-grooves (`z = 54, 126, 198 mm`) that self-lock 4 mm smooth aluminum Ground rings.
- Three broadened 6.5 mm emitter pylon saddles (`z = 32, 104, 176 mm`) suspending 72 mm corona emitter wire rings.
- Raised 2.2 mm internal HV creepage barrier ribs (`z = 43, 115, 187 mm`) and 100% M3 nylon fasteners to eliminate radial flashover.

## Mechanical Cutaway & High-Voltage Wiring Diagram

![V2 Mechanical Cutaway and Carved Grooves Blueprint](images/01_msd_ead_v2_carved_grooves_blueprint.png)

![High-Voltage Wiring and Stage Layout Blueprint](images/05_msd_ead_cad_wiring_blueprint.png)

![3-Stage Ducted Electroaerodynamic Cutaway Concept](images/04_msd_ead_3stage_cutaway_diagram.png)

### Electrical Architecture (No Custom PCB)
- **High-Voltage Stage:** Commercial 12V-to-15–20 kV DC current-limited electrostatic generator (5 W max, <= 0.33 mA) feeding three independent emitter stages through three hand-wired **5 MOhm ballast resistor chains** (5 x 1 MOhm 0.5 W metal-film resistors in series per stage).
- **Thrust Telemetry:** YZC-131 1 kg load cell -> HX711 24-bit ADC -> Arduino Nano R3 over USB serial to log static thrust vs. applied voltage.

## Coupled 1D/2D Physics Simulation (`software/msd_ead_thruster_sim.py`)

![MSD-EAD 4-Panel Physics Simulation Dashboard](images/02_msd_ead_simulation_dashboard.png)

At the 18.50 kV design point (Hyderabad ambient: 25.0 C, 95.10 kPa), the coupled solver predicts:
- **Net Static Thrust:** 77.73 mN (7.93 gf)
- **Net Thrust Density:** 9.90 N/m^2
- **Exhaust Velocity:** 4.22 m/s
- **Total HV Current:** 0.693 mA (well below 2 mA safety limit)
- **Insulating Wall Advantage (2D Laplace SOR):** 76.3% axial field retention with PETG vs. 63.5% with a conductive metal shell.

## Repository Structure
- `cad/` — Parametric OpenSCAD V2.1 source (`msd_ead_3stage_duct_v2.scad`) and watertight printable STL (`msd_ead_3stage_duct_v2_printable.stl`)
- `software/` — Coupled 1D/2D electrostatic & aerodynamic Python simulator (`msd_ead_thruster_sim.py`)
- `images/` — Assembly render, mechanical cutaway blueprints, wiring diagram, and simulation dashboard
- `BOM.csv` — Complete Bill of Materials with verified Indian supplier links and USD/INR pricing
- `JOURNAL.md` — Synced build journal from Hack Club Fabricate
