// ============================================================================
// 3-Stage Ducted Plasma (MSD-EAD) Thruster V2.1 — Broad Pylon Saddles + Grooves
// ============================================================================
// Updated per user feedback:
//   - BROAD, STURDY Emitter Pylon Saddles (6.5 mm root -> 5.0 mm broad tip)
//     so they print rock-solid in PETG and grip the 0.15 mm live wire securely.
//   - 360-deg CARVED COLLECTOR C-GROOVES (z = 54, 126, 198 mm) locking 4 mm
//     smooth aluminum/copper Ground rings flush in the duct wall.
//   - 360-deg HV SURFACE CREEPAGE BARRIER RIBS (z = 43, 115, 187 mm).
//   - True quarter-ellipse bellmouth intake + converging exhaust nozzle.
//
// EXPORT_MODE options (OpenSCAD -> press F6 -> File -> Export as STL):
//   "top_half"     : Upper clamshell half (recommended for easiest ring fit!)
//   "bottom_half"  : Lower clamshell half (bolts to top with M3 NYLON bolts)
//   "full_duct"    : Complete one-piece duct (print upright on exhaust rim)
// ============================================================================

EXPORT_MODE = "top_half"; // "top_half" | "bottom_half" | "full_duct"

$fn = 108;

// --- Core Aerodynamic Parameters (mm) ---
R_IN         = 50.0;   // 100 mm inner diameter
WALL_BASE    = 5.0;    // 5 mm structural insulating wall
R_OUT        = R_IN + WALL_BASE; // 55.0 mm
L_TOTAL      = 240.0;

// --- Stage Positions (mm from intake z=0) ---
Z_EMITTERS   = [32.0, 104.0, 176.0];
Z_CREEPAGE   = [43.0, 115.0, 187.0]; // Raised plastic barrier ribs (stop wall sparks)
Z_COLLECTORS = [54.0, 126.0, 198.0]; // Carved C-grooves for 4 mm Ground rings

// --- Carved Ring & Wire Retention Specs (mm) ---
R_EMITTER_WIRE  = 36.0;  // Ø 72 mm stainless steel live wire ring
COL_GROOVE_W    = 4.4;   // Holds 4.0 mm smooth aluminum/copper Ground ring snugly
COL_GROOVE_D    = 2.6;   // Carved 2.6 mm deep into inner PETG wall
D_WIRE_HOLE     = 5.0;   // Ø 5 mm silicone HV / GND wire feedthrough
D_FLANGE_M3     = 3.4;   // M3 NYLON bolt clearance for clamshell halves

// --- 2D Axisymmetric Duct Profile (Elliptical Bellmouth + Nozzle) ---
function ellipse_flare(z) =
    (z < 22.0) ? 9.0 * (1.0 - sqrt(1.0 - pow((22.0 - z) / 22.0, 2))) : 0.0;

function nozzle_taper(z) =
    (z > 216.0) ? 4.0 * pow((z - 216.0) / 24.0, 2) : 0.0;

module base_duct_shell() {
    steps = 96;
    outer_pts = [
        for (i = [0:steps])
            let(z = i * L_TOTAL / steps)
            [R_OUT + ellipse_flare(z) * 0.85 - nozzle_taper(z) * 0.75, z]
    ];
    inner_pts = [
        for (i = [steps:-1:0])
            let(z = i * L_TOTAL / steps)
            [R_IN + ellipse_flare(z) - nozzle_taper(z), z]
    ];
    rotate_extrude(angle = 360) {
        polygon(points = concat(outer_pts, inner_pts));
    }
}

// --- 360-deg Carved Collector Ground Ring C-Grooves (Subtracted) ---
module carved_collector_grooves() {
    for (zc = Z_COLLECTORS) {
        rotate_extrude(angle = 360) {
            translate([R_IN + 0.4, zc, 0])
                hull() {
                    translate([0, -0.4, 0]) circle(r = COL_GROOVE_W / 2.0, $fn = 24);
                    translate([COL_GROOVE_D - 1.2, 0, 0]) circle(r = COL_GROOVE_W / 2.0, $fn = 24);
                    translate([0, 0.4, 0]) circle(r = COL_GROOVE_W / 2.0, $fn = 24);
                }
        }
    }
}

// --- 360-deg HV Surface Creepage Barrier Ribs (Added on inner wall) ---
module creepage_barrier_ribs() {
    for (zcr = Z_CREEPAGE) {
        rotate_extrude(angle = 360) {
            translate([R_IN, zcr, 0])
                polygon(points = [
                    [0.5, -3.2],
                    [-2.2, -0.9],
                    [-2.2,  0.9],
                    [0.5,  3.2]
                ]);
        }
    }
}

// --- BROAD, STURDY Integral Emitter Pylon Saddles with Carved Wire Locks ---
module emitter_pylons() {
    for (ze = Z_EMITTERS) {
        for (ang = [90, 210, 330]) {
            rotate([0, 0, ang]) {
                translate([0, 0, ze]) {
                    difference() {
                        // Broad, sturdy streamlined saddle: 8.5 mm axial root -> 5.6 mm broad tip,
                        // and 6.5 mm wide circumferentially so it prints strong & holds wire tightly!
                        hull() {
                            // Wide root gusset anchored firmly in PETG wall
                            translate([R_IN + 1.0, 0, -4.5])
                                rotate([0, 90, 0]) cylinder(d = 7.0, h = 2.0, center = true);
                            translate([R_IN + 1.0, 0,  4.5])
                                rotate([0, 90, 0]) cylinder(d = 6.5, h = 2.0, center = true);
                            // Broad rounded saddle head at R = 34.5 mm
                            translate([R_EMITTER_WIRE - 1.5, 0, -2.8])
                                rotate([0, 90, 0]) cylinder(d = 5.4, h = 2.0, center = true);
                            translate([R_EMITTER_WIRE - 1.5, 0,  2.8])
                                rotate([0, 90, 0]) cylinder(d = 5.0, h = 2.0, center = true);
                        }
                        // CARVED WIRE-LOCK SADDLE SLOT at exact R = 36.0 mm
                        translate([R_EMITTER_WIRE, 0, 0]) {
                            rotate([90, 0, 0])
                                cylinder(d = 1.4, h = 14.0, center = true, $fn = 18);
                            // Flared V-entry slot from inner bore so live wire drops in & locks
                            translate([-1.8, 0, 0])
                                cube([3.6, 14.0, 1.0], center = true);
                        }
                        // Internal live-wire feed channel on the TOP (90 deg) pylon
                        if (ang == 90) {
                            translate([R_EMITTER_WIRE + 7.5, 0, 0])
                                cube([16.0, 2.8, 2.8], center = true);
                        }
                    }
                }
            }
        }
    }
}

// --- External Wiring Channels (Top HV+ Bus, Bottom GND Bus) ---
module external_wire_channels() {
    for (sx = [-1, 1]) {
        translate([sx * 6.5, R_OUT - 1.0, 24.0])
            cube([3.0, 8.0, 186.0]);
    }
    for (sx = [-1, 1]) {
        translate([sx * 6.5, -(R_OUT + 7.0), 24.0])
            cube([3.0, 8.0, 186.0]);
    }
}

// --- Clamshell Bolt Flanges (For top_half / bottom_half) ---
module split_flanges() {
    for (sx = [-1, 1]) {
        translate([sx * (R_OUT + 6.0), 0, 120.0])
            cube([14.0, 11.0, 196.0], center = true);
    }
}

// --- All Drilled Wiring Feedthroughs & Clamshell Bolt Holes ---
module all_holes() {
    for (ze = Z_EMITTERS) {
        translate([0, 0, ze])
            rotate([-90, 0, 0])
                cylinder(d = D_WIRE_HOLE, h = R_OUT + 15);
    }
    for (zc = Z_COLLECTORS) {
        translate([0, 0, zc])
            rotate([90, 0, 0])
                cylinder(d = D_WIRE_HOLE, h = R_OUT + 15);
    }
    if (EXPORT_MODE == "top_half" || EXPORT_MODE == "bottom_half") {
        for (sx = [-1, 1]) {
            for (zb = [36, 78, 120, 162, 204]) {
                translate([sx * (R_OUT + 7.0), 0, zb])
                    rotate([90, 0, 0])
                        cylinder(d = D_FLANGE_M3, h = 22, center = true);
            }
        }
    }
}

module complete_v2_duct() {
    difference() {
        union() {
            base_duct_shell();
            creepage_barrier_ribs();
            emitter_pylons();
            external_wire_channels();
            if (EXPORT_MODE == "top_half" || EXPORT_MODE == "bottom_half") {
                split_flanges();
            }
        }
        carved_collector_grooves();
        all_holes();
    }
}

if (EXPORT_MODE == "full_duct") {
    complete_v2_duct();
} else if (EXPORT_MODE == "top_half") {
    intersection() {
        complete_v2_duct();
        translate([-100, 0, -5]) cube([200, 100, L_TOTAL + 10]);
    }
} else if (EXPORT_MODE == "bottom_half") {
    intersection() {
        complete_v2_duct();
        translate([-100, -100, -5]) cube([200, 100, L_TOTAL + 10]);
    }
}
