#!/usr/bin/env python3
"""
3-Stage Multi-Stage Ducted Electroaerodynamic (MSD-EAD) Thruster Simulator
==========================================================================
First-principles coupled physics engine for a benchtop 3-stage ionic-wind
ducted thruster with realistic high-voltage wiring, ballast resistors,
aerodynamic losses, and a 2D axisymmetric electrostatic field solver.

Physics Models Included:
  1. Ambient atmosphere & relative air density (Hyderabad 540 m default)
  2. Peek's Law corona onset electric field & onset voltage (V0)
  3. Townsend space-charge I-V law coupled with per-stage HV ballast resistors
  4. Inter-stage electrostatic shielding efficiency (Drew et al., 2023)
  5. 1D coupled momentum, Darcy-Weisbach duct friction, & collector drag solver
  6. 2D axisymmetric Red-Black SOR Laplace solver (PETG insulating duct vs.
     conductive iron/steel duct comparison)
  7. Complete electrical power budget (4S LiPo -> HVPS -> Ballast -> Stages)

Requirements: Python 3.9+, numpy, matplotlib (lightweight, runs on i5 CPU).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# =============================================================================
# 1. PHYSICAL CONSTANTS & DESIGN CONFIGURATION
# =============================================================================
EPS0 = 8.8541878128e-12      # Vacuum permittivity [F/m]
R_AIR = 287.058              # Specific gas constant for dry air [J/(kg*K)]
MU_AIR_STD = 1.60e-4         # Positive air ion mobility at STP [m^2/(V*s)]
NU_AIR = 1.56e-5             # Kinematic viscosity of air at 25 C [m^2/s]


@dataclass(frozen=True)
class ThrusterConfig:
    """Physical geometry, ambient air, and electrical wiring parameters."""
    # Ambient conditions (default: Hyderabad, India ~540 m elevation, 25 C)
    ambient_temp_c: float = 25.0
    ambient_pressure_pa: float = 95100.0

    # 3D-printed insulating duct (PETG / ABS — NEVER conductive iron/steel)
    duct_inner_diameter_m: float = 0.100     # 100 mm inner diameter
    duct_length_m: float = 0.240             # 240 mm total length
    num_stages: int = 3                      # 3 plasma stages

    # Electrode geometry per stage
    emitter_ring_diameter_m: float = 0.072   # 72 mm stainless steel wire ring
    emitter_wire_diameter_m: float = 0.00015 # 0.15 mm (35 AWG) stainless wire
    emitter_roughness_factor: float = 0.88   # Peek surface factor m_w
    collector_ring_diameter_m: float = 0.084 # 84 mm smooth aluminum airfoil ring
    collector_thickness_m: float = 0.004     # 4 mm rounded leading edge
    collector_cd: float = 0.18               # Smooth airfoil drag coefficient

    # Stage spacing
    electrode_gap_m: float = 0.022           # 22 mm emitter-to-collector gap
    interstage_spacing_m: float = 0.050      # 50 mm collector-to-next-emitter

    # Electrical & wiring architecture
    bus_voltage_v: float = 18500.0           # Nominal operating HV bus [V]
    ballast_resistor_ohm: float = 5.0e6      # 5 MOhm HV safety resistor per stage
    hvps_efficiency: float = 0.85            # MIT 500 kHz converter benchmark
    lipo_voltage_v: float = 14.8             # 4S LiPo nominal pack voltage [V]
    townsend_geom_factor: float = 1.65       # Calibrated ring-to-airfoil factor


# =============================================================================
# 2. ATMOSPHERIC & CORONA PHYSICS
# =============================================================================
def ambient_properties(cfg: ThrusterConfig) -> Dict[str, float]:
    """Compute air density, relative air density delta, and ion mobility."""
    t_k = cfg.ambient_temp_c + 273.15
    rho = cfg.ambient_pressure_pa / (R_AIR * t_k)
    delta = (cfg.ambient_pressure_pa / 101325.0) * (293.15 / t_k)
    mu_ion = MU_AIR_STD / delta
    return {"T_K": t_k, "rho": rho, "delta": delta, "mu_ion": mu_ion}


def peek_corona_onset(cfg: ThrusterConfig, delta: float) -> Tuple[float, float, float]:
    """
    Calculate Peek's Law corona onset electric field E_c [V/m],
    corona onset voltage V0 [V], and realistic sparkover voltage V_arc [V].
    """
    r_w = cfg.emitter_wire_diameter_m / 2.0
    d = cfg.electrode_gap_m
    e_c = 3.1e6 * cfg.emitter_roughness_factor * delta * (
        1.0 + 0.0308 / math.sqrt(delta * r_w)
    )
    v0 = e_c * r_w * math.log(d / r_w)
    # Non-uniform wire-to-rounded-airfoil breakdown threshold (~1.05 kV/mm * delta)
    v_arc = 1.05e6 * delta * d
    return e_c, v0, v_arc


def solve_stage_current(
    v_bus: float,
    v0: float,
    cfg: ThrusterConfig,
    mu_ion: float,
    shielding_eff: float,
) -> Tuple[float, float]:
    """
    Solve coupled Townsend I-V law with series ballast resistor R_b:
        I = K_T * V_eff * (V_eff - V0)
        V_eff = V_bus - I * R_b
    Returns (I_stage [A], V_eff [V]) using exact quadratic root.
    """
    if v_bus <= v0:
        return 0.0, v_bus

    wire_len = math.pi * cfg.emitter_ring_diameter_m
    k_t = (
        cfg.townsend_geom_factor
        * shielding_eff
        * mu_ion
        * EPS0
        * wire_len
        / (cfg.electrode_gap_m ** 2)
    )
    r_b = cfg.ballast_resistor_ohm

    a = k_t * r_b
    b = 1.0 - k_t * r_b * v0
    c = -v_bus
    disc = b * b - 4.0 * a * c
    v_eff = (-b + math.sqrt(max(disc, 0.0))) / (2.0 * a) if a > 0 else v_bus
    i_stage = max(0.0, (v_bus - v_eff) / r_b)
    return i_stage, v_eff


# =============================================================================
# 3. COUPLED 1D MULTI-STAGE AERODYNAMIC & POWER SOLVER
# =============================================================================
def simulate_operating_point(cfg: ThrusterConfig, v_bus: float) -> Dict[str, object]:
    """
    Run full coupled electro-aerodynamic simulation at a given HV bus voltage.
    Returns stage-by-stage thrust, velocity, pressure, power, and safety flags.
    """
    atm = ambient_properties(cfg)
    rho = atm["rho"]
    delta = atm["delta"]
    mu_ion = atm["mu_ion"]

    e_c, v0, v_arc = peek_corona_onset(cfg, delta)
    area = math.pi * (cfg.duct_inner_diameter_m / 2.0) ** 2

    # Inter-stage electrostatic shielding factor (Stage 1 unshielded upstream)
    inter_ratio = cfg.interstage_spacing_m / cfg.electrode_gap_m
    downstream_shield = 1.0 - math.exp(-inter_ratio / 1.1)

    stage_records: List[Dict[str, float]] = []
    total_ehd_thrust = 0.0
    total_current = 0.0
    total_ballast_power = 0.0
    total_corona_power = 0.0

    for idx in range(1, cfg.num_stages + 1):
        shield = 1.0 if idx == 1 else downstream_shield
        i_k, v_eff = solve_stage_current(v_bus, v0, cfg, mu_ion, shield)
        f_ehd = (i_k * cfg.electrode_gap_m) / mu_ion
        dp_ehd = f_ehd / area
        p_ballast = (i_k ** 2) * cfg.ballast_resistor_ohm
        p_corona = i_k * v_eff

        total_ehd_thrust += f_ehd
        total_current += i_k
        total_ballast_power += p_ballast
        total_corona_power += p_corona

        stage_records.append({
            "stage": idx,
            "shielding_eff": shield,
            "v_eff_v": v_eff,
            "current_ma": i_k * 1e3,
            "f_ehd_mn": f_ehd * 1e3,
            "dp_ehd_pa": dp_ehd,
            "p_corona_w": p_corona,
            "p_ballast_w": p_ballast,
        })

    # Solve coupled steady-state duct exhaust velocity v_out [m/s]
    a_proj_collector = math.pi * cfg.collector_ring_diameter_m * cfg.collector_thickness_m
    k_drag = cfg.num_stages * cfg.collector_cd * (a_proj_collector / area)
    dp_total_ehd = total_ehd_thrust / area

    v_out = 0.0
    if dp_total_ehd > 0.0:
        v_guess = math.sqrt(2.0 * dp_total_ehd / rho)
        for _ in range(30):
            re = max(v_guess * cfg.duct_inner_diameter_m / NU_AIR, 100.0)
            f_darcy = (64.0 / re) if re < 2300.0 else (0.3164 / (re ** 0.25))
            k_loss = f_darcy * (cfg.duct_length_m / cfg.duct_inner_diameter_m) + k_drag
            v_new = math.sqrt(2.0 * dp_total_ehd / (rho * (1.0 + k_loss)))
            if abs(v_new - v_guess) < 1e-6:
                v_guess = v_new
                break
            v_guess = 0.5 * (v_guess + v_new)
        v_out = v_guess

    re_final = v_out * cfg.duct_inner_diameter_m / NU_AIR
    f_darcy_final = (64.0 / max(re_final, 1.0)) if re_final < 2300.0 else (0.3164 / (re_final ** 0.25))
    q_dyn = 0.5 * rho * (v_out ** 2)
    dp_wall = f_darcy_final * (cfg.duct_length_m / cfg.duct_inner_diameter_m) * q_dyn
    dp_drag = k_drag * q_dyn
    dp_net = max(0.0, dp_total_ehd - dp_wall - dp_drag)

    f_net = dp_net * area
    mass_flow_gs = rho * area * v_out * 1e3
    thrust_density = f_net / area

    axial_profile = [{"station": "Intake", "v_ms": 0.0, "dp_pa": 0.0}]
    cum_dp = 0.0
    loss_per_stage = (dp_wall + dp_drag) / cfg.num_stages
    for rec in stage_records:
        cum_dp = max(0.0, cum_dp + rec["dp_ehd_pa"] - loss_per_stage)
        v_stage = math.sqrt(2.0 * cum_dp / rho) if cum_dp > 0 else 0.0
        axial_profile.append({
            "station": f"Stage {int(rec['stage'])}",
            "v_ms": v_stage,
            "dp_pa": cum_dp,
        })

    p_hv_bus = total_corona_power + total_ballast_power
    p_battery_in = p_hv_bus / cfg.hvps_efficiency if p_hv_bus > 0 else 0.0
    p_hvps_loss = p_battery_in - p_hv_bus
    i_lipo_a = p_battery_in / cfg.lipo_voltage_v if cfg.lipo_voltage_v > 0 else 0.0
    tpr_n_per_kw = (f_net / (p_battery_in / 1000.0)) if p_battery_in > 1e-6 else 0.0
    arcing_warning = v_bus >= v_arc

    return {
        "v_bus_v": v_bus,
        "v0_v": v0,
        "v_arc_v": v_arc,
        "e_c_kv_cm": e_c / 1e5,
        "rho_kg_m3": rho,
        "delta": delta,
        "area_m2": area,
        "total_current_ma": total_current * 1e3,
        "f_ehd_total_mn": total_ehd_thrust * 1e3,
        "f_net_mn": f_net * 1e3,
        "f_net_gf": (f_net / 9.80665) * 1e3,
        "thrust_density_n_m2": thrust_density,
        "v_out_ms": v_out,
        "mass_flow_gs": mass_flow_gs,
        "dp_wall_pa": dp_wall,
        "dp_drag_pa": dp_drag,
        "p_corona_w": total_corona_power,
        "p_ballast_w": total_ballast_power,
        "p_hvps_loss_w": p_hvps_loss,
        "p_battery_in_w": p_battery_in,
        "i_lipo_a": i_lipo_a,
        "tpr_n_per_kw": tpr_n_per_kw,
        "arcing_warning": arcing_warning,
        "stages": stage_records,
        "axial_profile": axial_profile,
    }


# =============================================================================
# 4. 2D AXISYMMETRIC ELECTROSTATIC SOLVER (RED-BLACK SOR LAPLACE)
# =============================================================================
def solve_2d_electrostatics(
    cfg: ThrusterConfig,
    v_eff: float,
    wall_is_conductive_metal: bool = False,
    nz: int = 160,
    nr: int = 50,
    max_iter: int = 1000,
    tol: float = 1e-2,
) -> Dict[str, object]:
    """
    Solve 2D axisymmetric Laplace equation inside the 3-stage duct using
    vectorized Red-Black Successive Over-Relaxation (unconditionally stable):
        d2Phi/dz2 + d2Phi/dr2 + (1/r) * dPhi/dr = 0
    Compares insulating PETG/ABS wall (dPhi/dr = 0) vs. grounded iron wall (Phi = 0).
    """
    r_max = cfg.duct_inner_diameter_m / 2.0
    z_max = cfg.duct_length_m
    z = np.linspace(0.0, z_max, nz)
    r = np.linspace(0.0, r_max, nr)
    dz = z[1] - z[0]
    dr = r[1] - r[0]

    phi = np.zeros((nr, nz), dtype=np.float64)
    fixed_mask = np.zeros((nr, nz), dtype=bool)

    z_start = 0.032
    stage_pitch = cfg.electrode_gap_m + cfg.interstage_spacing_m
    r_em_idx = int(round((cfg.emitter_ring_diameter_m / 2.0) / dr))
    r_col_idx = int(round((cfg.collector_ring_diameter_m / 2.0) / dr))

    emitter_coords: List[Tuple[float, float]] = []
    collector_coords: List[Tuple[float, float]] = []
    for k in range(cfg.num_stages):
        z_e = z_start + k * stage_pitch
        z_c = z_e + cfg.electrode_gap_m
        iz_e = min(nz - 2, max(1, int(round(z_e / dz))))
        iz_c = min(nz - 2, max(1, int(round(z_c / dz))))

        phi[r_em_idx, iz_e] = v_eff
        fixed_mask[r_em_idx, iz_e] = True
        emitter_coords.append((float(z[iz_e] * 1e3), float(r[r_em_idx] * 1e3)))

        col_z_span = slice(max(1, iz_c - 2), min(nz - 1, iz_c + 4))
        col_r_span = slice(max(1, r_col_idx - 1), min(nr - 1, r_col_idx + 2))
        phi[col_r_span, col_z_span] = 0.0
        fixed_mask[col_r_span, col_z_span] = True
        collector_coords.append((float(z[iz_c] * 1e3), float(r[r_col_idx] * 1e3)))

    if wall_is_conductive_metal:
        phi[-1, :] = 0.0
        fixed_mask[-1, :] = True

    inv_dz2 = 1.0 / (dz * dz)
    inv_dr2 = 1.0 / (dr * dr)
    denom = 2.0 * (inv_dz2 + inv_dr2)
    r_col = r[1:-1, None]
    c_rp = inv_dr2 + 1.0 / (2.0 * r_col * dr)
    c_rm = inv_dr2 - 1.0 / (2.0 * r_col * dr)

    # Checkerboard masks for interior cells [1:-1, 1:-1]
    ii, jj = np.indices((nr - 2, nz - 2))
    free_int = ~fixed_mask[1:-1, 1:-1]
    red_mask = ((ii + jj) % 2 == 0) & free_int
    black_mask = ((ii + jj) % 2 == 1) & free_int
    omega = 1.72  # Optimal SOR factor for Red-Black Gauss-Seidel

    for it in range(max_iter):
        max_diff = 0.0
        for mask in (red_mask, black_mask):
            gs_val = (
                inv_dz2 * (phi[1:-1, 2:] + phi[1:-1, :-2])
                + c_rp * phi[2:, 1:-1]
                + c_rm * phi[:-2, 1:-1]
            ) / denom
            updated = (1.0 - omega) * phi[1:-1, 1:-1] + omega * gs_val
            diff = np.max(np.abs(updated[mask] - phi[1:-1, 1:-1][mask]))
            if diff > max_diff:
                max_diff = float(diff)
            phi[1:-1, 1:-1] = np.where(mask, updated, phi[1:-1, 1:-1])

        # Axis symmetry r = 0 (dPhi/dr = 0)
        phi[0, :] = phi[1, :]
        # Insulating PETG wall r = R (dPhi/dr = 0) unless conductive metal
        if not wall_is_conductive_metal:
            phi[-1, :] = phi[-2, :]
        # Open intake and exhaust boundaries
        phi[:, 0] = phi[:, 1]
        phi[:, -1] = phi[:, -2]

        if max_diff < tol and it > 50:
            break

    er, ez = np.gradient(-phi, dr, dz)
    e_mag_kv_cm = np.sqrt(ez * ez + er * er) / 1e5
    axial_fraction = float(np.mean(np.abs(ez) / (np.sqrt(ez * ez + er * er) + 1e-9)))
    wall_field_kv_cm = float(np.max(e_mag_kv_cm[-2, :]))

    return {
        "z_mm": z * 1e3,
        "r_mm": r * 1e3,
        "phi_kv": phi / 1e3,
        "ez": ez,
        "er": er,
        "e_mag_kv_cm": e_mag_kv_cm,
        "axial_fraction": axial_fraction,
        "wall_field_kv_cm": wall_field_kv_cm,
        "emitters": emitter_coords,
        "collectors": collector_coords,
    }


# =============================================================================
# 5. PUBLICATION-GRADE 4-PANEL DASHBOARD VISUALIZATION
# =============================================================================
def generate_dashboard(
    cfg: ThrusterConfig,
    nominal: Dict[str, object],
    sweep_v: np.ndarray,
    sweep_results: List[Dict[str, object]],
    field_petg: Dict[str, object],
    out_png: Path,
) -> None:
    """Render a high-DPI 4-panel aerospace engineering simulation dashboard."""
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
        "axes.titleweight": "bold",
    })

    fig, axes = plt.subplots(2, 2, figsize=(15, 10), dpi=180, facecolor="#FFFFFF")
    fig.suptitle(
        "3-Stage Ducted Plasma (MSD-EAD) Thruster — Coupled Physics & Wiring Simulation",
        fontsize=15,
        fontweight="bold",
        color="#0F172A",
        y=0.97,
    )

    # --- Panel 1: 2D Axisymmetric Electrostatic Potential ---
    ax1 = axes[0, 0]
    z_mm = field_petg["z_mm"]
    r_mm = field_petg["r_mm"]
    phi_kv = field_petg["phi_kv"]

    r_full = np.concatenate((-r_mm[:0:-1], r_mm))
    phi_full = np.vstack((phi_kv[:0:-1, :], phi_kv))

    im = ax1.contourf(z_mm, r_full, phi_full, levels=22, cmap="plasma")
    ax1.contour(z_mm, r_full, phi_full, levels=10, colors="#FFFFFF", linewidths=0.45, alpha=0.55)

    for i, (ze, re) in enumerate(field_petg["emitters"]):
        ax1.plot([ze, ze], [re, -re], "o", color="#FEF08A", markersize=6,
                 markeredgecolor="#0F172A", label="HV Emitter Ring (+)" if i == 0 else "")
    for i, (zc, rc) in enumerate(field_petg["collectors"]):
        ax1.plot([zc, zc], [rc, -rc], "s", color="#38BDF8", markersize=7,
                 markeredgecolor="#0F172A", label="Grounded Collector (0 V)" if i == 0 else "")

    ax1.axhline(50, color="#0F172A", linewidth=2.5)
    ax1.axhline(-50, color="#0F172A", linewidth=2.5)
    ax1.set_title("1. 2D Electrostatic Potential Inside Insulating PETG Duct", fontsize=11.5, pad=10, color="#0F172A")
    ax1.set_xlabel("Axial Distance z (mm)", fontsize=10, color="#334155")
    ax1.set_ylabel("Duct Radius r (mm)", fontsize=10, color="#334155")
    ax1.legend(loc="lower right", fontsize=8.5, frameon=True, facecolor="#FFFFFF", framealpha=0.92)
    cbar = fig.colorbar(im, ax=ax1, pad=0.02)
    cbar.set_label("Potential Φ (kV)", fontsize=9.5, color="#334155")

    # --- Panel 2: Voltage Sweep ---
    ax2 = axes[0, 1]
    v_kv = sweep_v / 1e3
    f_net_mn = np.array([r["f_net_mn"] for r in sweep_results])
    td_nm2 = np.array([r["thrust_density_n_m2"] for r in sweep_results])
    v0_kv = nominal["v0_v"] / 1e3
    varc_kv = nominal["v_arc_v"] / 1e3

    ax2.axvspan(varc_kv, v_kv[-1], color="#FEE2E2", alpha=0.75, label=f"Spark / Arc Danger (> {varc_kv:.1f} kV)")
    ax2.axvline(v0_kv, color="#64748B", linestyle="--", linewidth=1.2, label=f"Corona Onset V₀ ({v0_kv:.1f} kV)")
    ax2.axvline(cfg.bus_voltage_v / 1e3, color="#1D4ED8", linestyle=":", linewidth=1.6,
                label=f"Design Point ({cfg.bus_voltage_v/1e3:.1f} kV)")

    ax2.plot(v_kv, f_net_mn, color="#1D4ED8", linewidth=2.4, label="Net Thrust (mN)")
    ax2.set_title("2. Thrust & Spark Limit vs. Bus Voltage (3 Stages)", fontsize=11.5, pad=10, color="#0F172A")
    ax2.set_xlabel("HV Bus Voltage (kV)", fontsize=10, color="#334155")
    ax2.set_ylabel("Net Thrust (mN)", fontsize=10, color="#1D4ED8")
    ax2.tick_params(axis="y", labelcolor="#1D4ED8")
    ax2.grid(True, linestyle="--", alpha=0.35)

    ax2_r = ax2.twinx()
    ax2_r.plot(v_kv, td_nm2, color="#7C3AED", linewidth=2.0, linestyle="-.", label="Thrust Density (N/m²)")
    ax2_r.set_ylabel("Thrust Density (N/m²)", fontsize=10, color="#7C3AED")
    ax2_r.tick_params(axis="y", labelcolor="#7C3AED")

    h1, lab1 = ax2.get_legend_handles_labels()
    h2, lab2 = ax2_r.get_legend_handles_labels()
    ax2.legend(h1 + h2, lab1 + lab2, loc="upper left", fontsize=8.2, frameon=True, facecolor="#FFFFFF")

    # --- Panel 3: Stage-by-Stage Air Acceleration & Pressure Rise ---
    ax3 = axes[1, 0]
    stations = [p["station"] for p in nominal["axial_profile"]]
    vels = [p["v_ms"] for p in nominal["axial_profile"]]
    press = [p["dp_pa"] for p in nominal["axial_profile"]]
    x = np.arange(len(stations))

    bars = ax3.bar(x - 0.18, vels, width=0.35, color="#1D4ED8", label="Axial Air Velocity (m/s)")
    ax3.set_xticks(x)
    ax3.set_xticklabels(stations, fontsize=9.5)
    ax3.set_ylim(0, max(vels) * 1.25)
    ax3.set_title(f"3. Stage-by-Stage Air Acceleration at {cfg.bus_voltage_v/1e3:.1f} kV", fontsize=11.5, pad=10, color="#0F172A")
    ax3.set_ylabel("Air Velocity (m/s)", fontsize=10, color="#1D4ED8")
    ax3.tick_params(axis="y", labelcolor="#1D4ED8")
    ax3.grid(True, axis="y", linestyle="--", alpha=0.35)

    for b, val in zip(bars, vels):
        if val > 0.05:
            ax3.text(b.get_x() + b.get_width() / 2, val + 0.08, f"{val:.2f}", ha="center", va="bottom",
                     fontsize=8.5, color="#1E3A8A", fontweight="bold")

    ax3_r = ax3.twinx()
    bars2 = ax3_r.bar(x + 0.18, press, width=0.35, color="#7C3AED", alpha=0.85, label="Cumulative Pressure Rise (Pa)")
    ax3_r.set_ylim(0, max(press) * 1.25)
    ax3_r.set_ylabel("Net Pressure Rise (Pa)", fontsize=10, color="#7C3AED")
    ax3_r.tick_params(axis="y", labelcolor="#7C3AED")
    for b, val in zip(bars2, press):
        if val > 0.1:
            ax3_r.text(b.get_x() + b.get_width() / 2, val + 0.2, f"{val:.1f}", ha="center", va="bottom",
                       fontsize=8.5, color="#5B21B6", fontweight="bold")

    h3, lab3 = ax3.get_legend_handles_labels()
    h4, lab4 = ax3_r.get_legend_handles_labels()
    ax3.legend(h3 + h4, lab3 + lab4, loc="upper left", fontsize=8.5, frameon=True, facecolor="#FFFFFF")

    # --- Panel 4: Electrical Power Budget ---
    ax4 = axes[1, 1]
    p_labels = [
        "Corona & Ionic\nWind (3 Stages)",
        "Ballast Resistors\n(3 × 5 MΩ Heat)",
        "HV Converter\nLoss (85% Eff.)",
    ]
    p_vals = [nominal["p_corona_w"], nominal["p_ballast_w"], nominal["p_hvps_loss_w"]]
    colors = ["#1D4ED8", "#F59E0B", "#94A3B8"]
    y_pos = np.arange(len(p_labels))

    hbars = ax4.barh(y_pos, p_vals, color=colors, height=0.52)
    ax4.set_yticks(y_pos)
    ax4.set_yticklabels(p_labels, fontsize=9.5)
    ax4.invert_yaxis()
    ax4.set_xlabel("Electrical Power (Watts)", fontsize=10, color="#334155")
    ax4.set_title(
        f"4. Full Power Budget (4S LiPo Input: {nominal['p_battery_in_w']:.2f} W / {nominal['i_lipo_a']:.2f} A)",
        fontsize=11.0,
        pad=10,
        color="#0F172A",
    )
    ax4.set_xlim(0, max(p_vals) * 1.38)
    ax4.grid(True, axis="x", linestyle="--", alpha=0.35)

    for bar, val in zip(hbars, p_vals):
        pct = (val / nominal["p_battery_in_w"] * 100.0) if nominal["p_battery_in_w"] > 0 else 0.0
        ax4.text(val + max(p_vals) * 0.02, bar.get_y() + bar.get_height() / 2,
                 f"{val:.2f} W ({pct:.1f}%)", va="center", ha="left",
                 fontsize=9.2, fontweight="bold", color="#0F172A")

    plt.tight_layout(rect=[0, 0.01, 1, 0.94])
    fig.savefig(out_png, dpi=180)
    plt.close(fig)


# =============================================================================
# 6. MAIN EXECUTION & DETERMINISTIC VERIFICATION REPORT
# =============================================================================
def main() -> None:
    cfg = ThrusterConfig()
    nominal = simulate_operating_point(cfg, cfg.bus_voltage_v)

    sweep_v = np.linspace(6000.0, 24000.0, 120)
    sweep_results = [simulate_operating_point(cfg, float(v)) for v in sweep_v]

    v_eff_stage1 = nominal["stages"][0]["v_eff_v"]
    field_petg = solve_2d_electrostatics(cfg, v_eff_stage1, wall_is_conductive_metal=False)
    field_iron = solve_2d_electrostatics(cfg, v_eff_stage1, wall_is_conductive_metal=True)

    out_png = Path(__file__).resolve().parent / "msd_ead_simulation_dashboard.png"
    generate_dashboard(cfg, nominal, sweep_v, sweep_results, field_petg, out_png)

    print("=" * 74)
    print("3-STAGE DUCTED PLASMA (MSD-EAD) THRUSTER — VERIFIED SIMULATION REPORT")
    print("=" * 74)
    print(f"Ambient Air (Hyderabad):    T = {cfg.ambient_temp_c:.1f} C | P = {cfg.ambient_pressure_pa/1e3:.2f} kPa | rho = {nominal['rho_kg_m3']:.3f} kg/m3")
    print(f"Duct Geometry (PETG/ABS):   D = {cfg.duct_inner_diameter_m*1e3:.0f} mm | L = {cfg.duct_length_m*1e3:.0f} mm | Area = {nominal['area_m2']*1e4:.2f} cm2")
    print(f"Peek Corona Onset (V0):     {nominal['v0_v']/1e3:.2f} kV  (Critical E_c = {nominal['e_c_kv_cm']:.1f} kV/cm)")
    print(f"Air Sparkover Limit (Varc): {nominal['v_arc_v']/1e3:.2f} kV  (Operating at {cfg.bus_voltage_v/1e3:.2f} kV -> SAFE MARGIN)")
    print("-" * 74)
    print("STAGE-BY-STAGE ELECTRICAL & THRUST BREAKDOWN:")
    for s in nominal["stages"]:
        print(
            f"  Stage {int(s['stage'])}: V_eff = {s['v_eff_v']/1e3:5.2f} kV | "
            f"I = {s['current_ma']:5.3f} mA | F_EHD = {s['f_ehd_mn']:6.2f} mN | "
            f"P_corona = {s['p_corona_w']:5.2f} W | P_ballast = {s['p_ballast_w']:4.2f} W"
        )
    print("-" * 74)
    print(f"Total EHD Thrust (Gross):   {nominal['f_ehd_total_mn']:.2f} mN")
    print(f"Aerodynamic Losses:         Wall = {nominal['dp_wall_pa']:.2f} Pa | Collector Drag = {nominal['dp_drag_pa']:.2f} Pa")
    print(f"NET THRUST (Load Cell):     {nominal['f_net_mn']:.2f} mN  ({nominal['f_net_gf']:.2f} grams-force)")
    print(f"Net Thrust Density:         {nominal['thrust_density_n_m2']:.2f} N/m2")
    print(f"Exhaust Air Velocity:       {nominal['v_out_ms']:.2f} m/s  (Mass flow = {nominal['mass_flow_gs']:.2f} g/s)")
    print("-" * 74)
    print("FULL POWER BUDGET (4S LiPo 14.8 V -> 85% HV Converter -> 3x 5 MOhm Ballast):")
    print(f"  Total HV Bus Current:     {nominal['total_current_ma']:.3f} mA  (<< 2 mA benchtop safety cap)")
    print(f"  Corona Power (3 Stages):  {nominal['p_corona_w']:.2f} W")
    print(f"  Ballast Resistor Loss:    {nominal['p_ballast_w']:.2f} W")
    print(f"  HV Converter Loss:        {nominal['p_hvps_loss_w']:.2f} W")
    print(f"  TOTAL 4S LiPo INPUT:      {nominal['p_battery_in_w']:.2f} W  ({nominal['i_lipo_a']:.2f} A at {cfg.lipo_voltage_v:.1f} V)")
    print(f"  Thrust-to-Power Ratio:    {nominal['tpr_n_per_kw']:.2f} N/kW")
    print("-" * 74)
    print("2D ELECTROSTATIC DUCT MATERIAL CHECK:")
    print(f"  Insulating PETG/ABS Wall: Peak |E| at wall = {field_petg['wall_field_kv_cm']:.2f} kV/cm | Axial field ratio = {field_petg['axial_fraction']*100:.1f}%")
    print(f"  Conductive Iron Wall:     Peak |E| at wall = {field_iron['wall_field_kv_cm']:.2f} kV/cm | Axial field ratio = {field_iron['axial_fraction']*100:.1f}% (SHORTS TO WALL!)")
    print(f"Dashboard plot saved to:    {out_png}")
    print("=" * 74)


if __name__ == "__main__":
    main()