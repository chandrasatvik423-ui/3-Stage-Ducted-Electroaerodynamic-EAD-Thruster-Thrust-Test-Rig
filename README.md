# 3-Stage Ducted Electroaerodynamic (MSD-EAD) Thruster & Test Rig

A 3D-printed, 3-stage ducted electroaerodynamic (ionic wind) benchtop thruster paired with an HX711 digital load-cell measurement stand and a coupled first-principles Python physics simulator.

## Why I'm Building This

Conventional drones rely on loud spinning propellers, while single-stage atmospheric ionic-wind thrusters (like MIT AeroAstro's 2018 solid-state aircraft) produce low static thrust density (~3 N/m²). Recent aerospace research shows that cascading multiple emitter-collector stages inside an insulating aerodynamic duct significantly increases static thrust density without moving parts.

This project builds a modular, 3D-printed PETG 3-stage ducted thruster to experimentally measure static thrust, exhaust velocity, and power efficiency against a coupled 1D/2D electrostatic physics model for a student aerospace research paper.

## System Architecture

- **Insulating 3D-Printed Duct (PETG / ABS):** `100 mm` inner diameter (`78.54 cm²` area), `240 mm` total length, quarter-ellipse bellmouth intake, and converging exhaust nozzle (`R = 50 mm → 46 mm`). Split into bolt-together clamshell halves using M3 nylon fasteners.
- **3 Cascaded Plasma Stages (`22 mm` gap, `50 mm` inter-stage spacing):**
  - **Emitters (`z = 32, 104, 176 mm`):** `Ø 72 mm` rings of `0.15 mm` (35 AWG) bare stainless steel wire locked inside broad 3D-printed insulating pylon saddles.
  - **Collectors (`z = 54, 126, 198 mm`):** `4 mm` smooth rounded aluminum rings (`Ø 100.8 mm` center diameter) seated flush inside carved 360° C-grooves in the inner duct wall.
  - **HV Creepage Barrier Ribs (`z = 43, 115, 187 mm`):** Raised internal PETG ribs lengthening the surface creepage path between live and ground electrodes.
- **Thrust Measurement Stand:** Dry wooden/acrylic benchtop rig mounted on a 1 kg straight-bar load cell (`YZC-131`) + 24-bit `HX711` amplifier for microcontroller data logging.

## Simulated Performance (Design Point: 18.5 kV Bus, Ambient 25 °C / 95.1 kPa)

| Metric | Simulated Value |
| :--- | :--- |
| Corona Onset Voltage ($V_0$) | `5.04 kV` |
| Air Sparkover Limit ($V_{\text{arc}}$) | `21.32 kV` |
| Total HV Bus Current (3 stages) | `0.693 mA` |
| Gross EHD Thrust | `87.97 mN` |
| **Net Thrust (after wall & drag losses)** | **`77.73 mN` (`7.93 gf`)** |
| **Net Thrust Density** | **`9.90 N/m²`** |
| **Exhaust Air Velocity** | **`4.22 m/s`** (`36.83 g/s` mass flow) |
| Total 4S LiPo Input Power (85% HVPS + 3× 5 MΩ ballasts) | `15.09 W` (`1.02 A` at `14.8 V`) |
| System Thrust-to-Power Ratio | `5.15 N/kW` |

## Repository Files

- `msd_ead_3stage_duct_v2.scad` — Parametric OpenSCAD source (`top_half`, `bottom_half`, and `full_duct` export modes).
- `msd_ead_3stage_duct_v2_printable.stl` — Watertight 3D-printable binary STL (`0` non-manifold edges).
- `msd_ead_thruster_sim.py` — Coupled Python simulator (Peek's Law, Townsend I-V + ballast resistors, 1D momentum/drag solver, and 2D axisymmetric Red-Black SOR Laplace field solver).
- `JOURNAL.md` — Build log, CAD iterations, 3D-print photos, and load-cell test runs.

## Running the Simulation

```bash
pip install numpy matplotlib
python msd_ead_thruster_sim.py
