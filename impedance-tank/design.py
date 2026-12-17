"""Impedance tank: holds any Siansonic TQ20 face-up so its electrical
impedance can be measured in air (empty) and in water (filled).

Printed tank and carrier, no fastener through the tank, so no leak path:
the carrier bolts to the transducer's back face and keys into a ring on
the tank floor; the cable leaves over a notch in the rim; a groove marks
the fill level and a tilted ledge carries an optional absorber disc.

Frame: origin on the tank axis at the underside of the floor, +Z up,
cable side -Y.
"""
from __future__ import annotations

import math

import cadquery as cq

from antinode_cad import Assembly, Build, Check, Figure, Part, Render, figure, params, use

tq20 = use("siansonic-tq20")


def load() -> dict:
    return params(__file__, "tank")


def transducers(p: dict) -> list:
    return [tq20.load(n) for n in p["fits"]]


# ---- derived ------------------------------------------------------------
def outer_d(p): return p["tank"]["inner_diameter"] + 2 * p["tank"]["wall"]
def outer_h(p): return p["tank"]["floor"] + p["tank"]["inner_height"]
def seat_z(p): return p["tank"]["floor"] + p["carrier"]["base"]  # transducer back face


def carrier_od(t, p):
    c = p["carrier"]
    return t.body_diameter + 2 * c["fit_clearance"] + 2 * c["collar_wall"]


def water_z(p):
    return seat_z(p) + max(t.rim_z for t in transducers(p)) + p["water"]["above_face"]


def ledge_z(p):
    """Height of the ledge's tilted top plane on the tank axis."""
    lg, r = p["absorber_ledge"], p["tank"]["inner_diameter"] / 2
    focus = max(seat_z(p) + t.focus_z for t in transducers(p))
    return focus + lg["above_focus"] + r * math.tan(math.radians(lg["tilt"]))


# ---- parts --------------------------------------------------------------
def carrier(t, p) -> cq.Workplane:
    c = p["carrier"]
    bore = t.body_diameter + 2 * c["fit_clearance"]
    od = carrier_od(t, p)
    w = cq.Workplane("XY").circle(od / 2).extrude(c["base"] + c["collar_height"])
    w = w.cut(cq.Workplane("XY").workplane(offset=c["base"]).circle(bore / 2).extrude(c["collar_height"] + 1))
    w = w.union(cq.Workplane("XY").center(0, -(od / 2 + c["key_length"] / 2 - 1))
                .rect(c["key_width"], c["key_length"] + 2).extrude(c["base"]))
    holes = [(-t.mount["spacing"] / 2, 0), (t.mount["spacing"] / 2, 0)]
    w = w.cut(cq.Workplane("XY").pushPoints(holes).circle(c["screw_clearance"] / 2).extrude(c["base"] + 1))
    w = w.cut(cq.Workplane("XY").pushPoints(holes).circle(c["head_diameter"] / 2).extrude(c["head_depth"]))
    return w.faces(">Z").edges("not(%LINE)").edges(cq.selectors.RadiusNthSelector(0)).chamfer(c["bore_chamfer"])


def tank(p) -> cq.Workplane:
    tk, rg, nt, wa, lg = p["tank"], p["locating_ring"], p["cable_notch"], p["water"], p["absorber_ledge"]
    ri, ro, H = tk["inner_diameter"] / 2, outer_d(p) / 2, outer_h(p)
    w = (cq.Workplane("XY").circle(ro).extrude(H)
         .faces(">Z").workplane().circle(ri).cutBlind(-tk["inner_height"]))
    w = w.edges("<Z").fillet(tk["base_fillet"])

    # Locating ring with key slot; sized for the largest carrier
    key_w = p["carrier"]["key_width"]
    rid = max(carrier_od(t, p) for t in transducers(p)) + 2 * rg["slip_clearance"]
    ring = (cq.Workplane("XY").workplane(offset=tk["floor"])
            .circle(rid / 2 + rg["wall"]).circle(rid / 2).extrude(rg["height"]))
    ring = ring.cut(cq.Workplane("XY").workplane(offset=tk["floor"])
                    .center(0, -(rid / 2 + rg["wall"] / 2))
                    .rect(key_w + 2 * rg["slip_clearance"], rg["wall"] + 2).extrude(rg["height"] + 1))
    w = w.union(ring)

    # Cable notch, round-bottomed
    o = (0, -ri + 1, H - nt["depth"])
    notch = (cq.Workplane("XZ", origin=o).center(0, nt["depth"] / 2 + 0.5)
             .rect(nt["width"], nt["depth"] + 1).extrude(tk["wall"] + 2))
    notch = notch.union(cq.Workplane("XZ", origin=o).circle(nt["width"] / 2).extrude(tk["wall"] + 2))
    w = w.cut(notch)

    # Fill groove
    wz = water_z(p)
    w = w.cut(cq.Workplane("XY").workplane(offset=wz - wa["groove_width"] / 2)
              .circle(ri + wa["groove_depth"]).circle(ri - 0.1).extrude(wa["groove_width"]))

    # Tilted absorber ledge, 45° underneath so it prints without support
    prof = (cq.Workplane("XZ")
            .polyline([(ri - lg["width"], 0), (ri + 1.5, 0),
                       (ri + 1.5, -(lg["width"] + lg["thickness"] + 1.5)), (ri - lg["width"], -lg["thickness"])])
            .close().revolve(360, (0, 0, 0), (0, 1, 0)))
    gap = cq.Workplane("XY").center(0, -ri).rect(lg["gap_width"], 2 * lg["width"] + 6).extrude(40, both=True)
    ledge = prof.cut(gap).rotate((0, 0, 0), (1, 0, 0), lg["tilt"]).translate((0, 0, ledge_z(p)))
    ledge = ledge.intersect(cq.Workplane("XY").circle(ro - 0.5).extrude(H))
    return w.union(ledge)


# ---- checks -------------------------------------------------------------
def checks(t, p) -> list[Check]:
    lim, lg, r = p["checks"], p["absorber_ledge"], p["tank"]["inner_diameter"] / 2
    face, focus, wz = seat_z(p) + t.rim_z, seat_z(p) + t.focus_z, water_z(p)
    rise = r * math.tan(math.radians(lg["tilt"]))
    lz = ledge_z(p)
    rows = [
        ("water above face (≥ 0.8 R, Siansonic)", wz - face, t.min_liquid_depth),
        ("ledge lowest point above focus", lz - rise - focus, lim["ledge_above_focus"]),
        ("water over absorber on ledge", wz - (lz + rise) - lg["absorber_thickness"], lim["water_over_absorber"]),
        ("rim notch above water", outer_h(p) - p["cable_notch"]["depth"] - wz, lim["rim_above_water"]),
        ("room for the cable to bend up", r - t.radial_envelope, lim["cable_bend_room"]),
        ("gland above carrier collar",
         t.cable_exit["axis_height"] - t.cable_exit["gland_flange_diameter"] / 2 - p["carrier"]["collar_height"],
         lim["gland_over_collar"]),
    ]
    return [Check(t.name, n, v, m) for n, v, m in rows]


# ---- build ----------------------------------------------------------------
def build() -> Build:
    p = load()
    ts = transducers(p)
    # The TQ20 bodies are identical, so one carrier fits all of them.
    assert len({(carrier_od(t, p), t.mount["spacing"]) for t in ts}) == 1
    tank_part = Part("impedance_tank", tank(p), "petg_natural",
                     process="FDM, 100 % infill or ≥ 5 perimeters, no supports; leak-test", drawing_sheet="A3")
    carrier_part = Part("transducer_carrier", carrier(ts[0], p), "petg",
                        process="FDM, base down; fix with 2 × M3 × 6 A4 socket head")
    b = Build(parts=[tank_part, carrier_part])
    floor = p["tank"]["floor"]
    for t in ts:
        td = Part(t.name.lower(), t.build(), "stainless_316l", made=False)
        stack = [tank_part.at(), carrier_part.at(z=floor), td.at(z=seat_z(p))]
        b.assemblies.append(Assembly(f"assembly_{t.name.lower()}", stack))
        b.checks += checks(t, p)
    t = max(ts, key=lambda t: t.radius_of_curvature)
    stack = b.assemblies[ts.index(t)]
    b.renders += [Render("cutaway", stack, camera="iso_low", section_x=0),
                  Render("carrier", [carrier_part.at()], camera="underside")]
    b.figures.append(Figure("section", lambda ax: section_figure(ax, p, t, stack.items)))
    b.notes.append(f"Water to z = {water_z(p):.1f} mm (≈ {math.pi * (p['tank']['inner_diameter'] / 2) ** 2 * (water_z(p) - floor) / 1e6:.2f} L "
                   f"less the parts); ledge plane at z = {ledge_z(p):.1f} mm on the axis.")
    return b


def section_figure(ax, p, t, items):
    ri, wz, floor = p["tank"]["inner_diameter"] / 2, water_z(p), p["tank"]["floor"]
    figure.water(ax, -ri, ri, floor, wz)
    figure.section(ax, items)
    focus = seat_z(p) + t.focus_z
    ax.plot(0, focus, "+", color="#1B8B87", ms=12, mew=2, zorder=5)
    xr = outer_d(p) / 2 + 4
    for z, label in [(seat_z(p) + t.rim_z, "transducer rim"),
                     (focus, f"geometric focus (R{t.radius_of_curvature:g})"), (wz, "fill groove")]:
        ax.axhline(z, color="0.5", lw=0.5, ls="--", zorder=3)
        ax.text(xr, z, f"{label}  z = {z:.1f}", va="center", fontsize=7)
    lg = p["absorber_ledge"]
    ax.text(xr, ledge_z(p), f"absorber ledge, {lg['tilt']:g}° tilt\n(absorber TBD)", va="center", fontsize=7)
    ax.annotate("cable out over rim notch", (-ri, outer_h(p) - p["cable_notch"]["depth"]),
                (-ri - 5, outer_h(p) + 8), fontsize=7, ha="right", arrowprops=dict(arrowstyle="->", lw=0.5))
    ax.annotate(f"printed carrier, keyed into floor ring\n(2 × {p['carrier']['screw']}, out of plane)",
                (-14, floor + 3), (-ri + 2, floor - 14), fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.5))
    ax.set_xlim(-outer_d(p) / 2 - 30, outer_d(p) / 2 + 75); ax.set_ylim(-20, outer_h(p) + 15)
    figure.tidy(ax, f"Impedance tank, mid-plane section, with {t.name}")
