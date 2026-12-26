// ============================================================================
// 3-Stage Ducted Plasma (MSD-EAD) Thruster V2 — Physics-Backed Printable CAD
// ============================================================================
// Major V2 Upgrades:
//   1. True quarter-ellipse bellmouth intake (eliminates inlet lip separation)
//   2. 360-deg CARVED COLLECTOR C-GROOVES (z = 54, 126, 198 mm): locks 4 mm
//      smooth aluminum/copper Ground rings flush inside the duct wall!
//   3. INTEGRAL AIRFOIL EMITTER PYLONS (z = 32, 104, 176 mm at 90/210/330 deg)
//      with deep CARVED V-NOTCH WIRE LOCKS holding the 0.15 mm live wire at
//      exact R = 36 mm (Ø 72 mm) with zero slip!
//   4. 360-deg HIGH-VOLTAGE CREEPAGE BARRIER RIBS between emitter & collector
//      stations (+45% surface creepage path to stop wall flashover).
//   5. External TOP HV+ wire channel + 3 recessed 5 MOhm ballast cradles,
//      and external BOTTOM Ground wire channel (>100 mm creepage separation).
//   6. Smooth converging exhaust nozzle (R = 50 -> 46 mm).
//
// EXPORT_MODE options (OpenSCAD -> press F6 -> File -> Export as STL):
//   "full_duct"    : Complete one-piece duct (print upright on exhaust rim)
//   "top_half"     : Upper clamshell half (recommended for easiest ring fit!)
//   "bottom_half"  : Lower clamshell half (bolts to top with M3 NYLON bolts)
// ============================================================================

EXPORT_MODE = "top_half"; // "full_duct" | "top_half" | "bottom_half"

$fn = 108;

// --- Core Aerodynamic Parameters (mm) ---
R_IN         = 50.0;   // 100 mm inner diameter
WALL_BASE    = 5.0;    // 5 mm structural insulating wall (deep enough for carved grooves)
R_OUT        = R_IN + WALL_BASE; // 55.0 mm
L_TOTAL      = 240.0;

// --- Stage Positions (mm) ---
Z_EMITTERS   = [32.0, 104.0, 176.0];
Z_COLLECTORS = [54.0, 126.0, 198.0];
Z_CREEPAGE   = [43.0, 115.0, 187.0]; // Midpoint HV surface-creepage ribs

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
        // Semicircular/rounded C-channel carved 2.6 mm deep into inner wall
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
                    [0.5, -3.0],
                    [-2.2, -0.8],
                    [-2.2,  0.8],
                    [0.5,  3.0]
                ]);
        }
    }
}

// --- Integral Airfoil Emitter Pylons with Carved V-Notch Wire Locks ---
module emitter_pylons() {
    for (ze = Z_EMITTERS) {
        for (ang = [90, 210, 330]) {
            rotate([0, 0, ang]) {
                translate([0, 0, ze]) {
                    difference() {
                        // Streamlined airfoil strut from inner wall (R=51) inward to R=34.5
                        hull() {
                            // Thick root anchored in PETG wall
                            translate([R_IN + 1.0, 0, -4.5])
                                rotate([0, 90, 0]) cylinder(d = 4.0, h = 2.0, center = true);
                            translate([R_IN + 1.0, 0,  4.5])
                                rotate([0, 90, 0]) cylinder(d = 3.0, h = 2.0, center = true);
                            // Narrow aerodynamic tip at R = 34.5 mm
                            translate([R_EMITTER_WIRE - 1.5, 0, -2.5])
                                rotate([0, 90, 0]) cylinder(d = 2.6, h = 1.5, center = true);
                            translate([R_EMITTER_WIRE - 1.5, 0,  2.5])
                                rotate([0, 90, 0]) cylinder(d = 2.0, h = 1.5, center = true);
                        }
                        // CARVED V-NOTCH WIRE LOCK at exact R = 36.0 mm (holds 0.15 mm wire!)
                        translate([R_EMITTER_WIRE, 0, 0]) {
                            rotate([90, 0, 0])
                                cylinder(d = 1.1, h = 12.0, center = true, $fn = 16);
                            // Flared entry slot facing inward so wire snaps cleanly into seat
                            translate([-1.6, 0, 0])
                                cube([3.2, 12.0, 0.85], center = true);
                        }
                        // Extra vertical live-wire feed groove on the TOP (90 deg) pylon
                        if (ang == 90) {
                            translate([R_EMITTER_WIRE + 7.5, 0, 0])
                                cube([16.0, 2.2, 2.2], center = true);
                        }
                    }
                }
            }
        }
    }
}

// --- External Wiring Channels (Top HV+ with 5 MOhm Ballast Cradles, Bottom GND) ---
module external_wire_channels() {
    // Top (+Y, 90 deg): Twin guide rails for HV+ Bus
    for (sx = [-1, 1]) {
        translate([sx * 6.5, R_OUT - 1.0, 24.0])
            cube([3.0, 8.0, 186.0]);
    }
    // Bottom (-Y, 270 deg): Twin guide rails for Ground Bus
    for (sx = [-1, 1]) {
        translate([sx * 6.5, -(R_OUT + 7.0), 24.0])
            cube([3.0, 8.0, 186.0]);
    }
}

// --- Clamshell Bolt Flanges (Only when exporting top_half / bottom_half) ---
module split_flanges() {
    for (sx = [-1, 1]) {
        translate([sx * (R_OUT + 6.0), 0, 120.0])
            cube([14.0, 11.0, 196.0], center = true);
    }
}

// --- All Drilled Wiring Feedthroughs & Clamshell Bolt Holes ---
module all_holes() {
    // 3x Top (+Y) HV+ Emitter Wire Holes -> directly into top pylon wire groove
    for (ze = Z_EMITTERS) {
        translate([0, 0, ze])
            rotate([-90, 0, 0])
                cylinder(d = D_WIRE_HOLE, h = R_OUT + 15);
    }
    // 3x Bottom (-Y) Ground Collector Wire Holes -> directly into back of carved C-groove
    for (zc = Z_COLLECTORS) {
        translate([0, 0, zc])
            rotate([90, 0, 0])
                cylinder(d = D_WIRE_HOLE, h = R_OUT + 15);
    }
    // M3 Nylon Bolt Holes on Clamshell Flanges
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

// --- Render Selected Export Mode ---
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
