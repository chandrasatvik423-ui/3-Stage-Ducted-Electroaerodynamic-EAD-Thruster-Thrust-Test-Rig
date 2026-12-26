---
title: "3-Stage Ducted Electroaerodynamic (EAD) Thruster \u0026 Thrust Test Rig"
github: "https://github.com/chandrasatvik423-ui/3-Stage-Ducted-Electroaerodynamic-EAD-Thruster-Thrust-Test-Rig"
description: "A 3D-printed, 3-stage ducted electroaerodynamic (ionic wind) benchtop thruster paired with a digital load-cell measurement stand (HX711 + microcontroller) and a custom Python physics simulator. Inspired by MIT AeroAstro's solid-state flight research, this project investigates how cascading multiple electrode stages inside an insulating PETG aerodynamic duct with carved ring-retention grooves increases static thrust density without moving parts. I am building this benchtop rig to collect real thrust-versus-voltage data, validate my coupled 1D/2D electrostatic simulation, and publish the findings in a student aerospace research paper."
created_at: "2026-12-26"
total_time: "1h 30m"
---

# December 26, 2026: Built 1D/2D Python simulator for 3-stage ionic duct
<!-- fabricate:entry 7924 -->

Researched atmospheric electroaerodynamic (EAD) propulsion and wrote a coupled Python simulator (`msd_ead_thruster_sim.py`) before building any hardware.

The model combines Peek's Law corona onset (`V0 = 5.04 kV`), Townsend space-charge current with per-stage `5 MΩ` ballast resistors, inter-stage electrostatic shielding (`50 mm` spacing), 1D momentum/drag losses, and a 2D axisymmetric Laplace field solver. The 2D solver also confirmed why the outer duct must be insulating PETG instead of iron/steel—a metal wall drops axial field alignment from `76.3%` to `63.5%` and causes radial arcing.

At the `18.5 kV` design point (`0.693 mA` total), the 3-stage `100 mm × 240 mm` duct predicts `77.73 mN` (`7.93 gf`) net thrust, `9.90 N/m²` thrust density, and `4.22 m/s` exhaust velocity at `15.09 W` total input power.

![](https://fabricate.hackclub-assets.com/12abb94f51e7a1c8953900444128fae82d8b08c8931a4a4cc3b6fcf8f33b22b8/image-png/msd_ead_simulation_dashboard.png)

**Total time spent: 1h 30m**
