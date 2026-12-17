"""Impedance tank: parameterised model and design checks.

Three printed parts and no fastener through the tank, so no leak path:
the carrier bolts to the transducer's back face and keys into a ring on
the tank floor; the cable leaves over a notch in the rim; a groove marks
the fill level and a tilted ledge carries an optional absorber disc.

Frame: origin on the tank axis at the underside of the floor, +Z up,
cable side -Y.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq
import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "siansonic-tq20" / "cad"))
import tq20  # noqa: E402


def load() -> dict:
    with open(ROOT / "params" / "tank.yaml") as f:
        return yaml.safe_load(f)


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


def placed_transducer(t, p, cable_stub=4.0):
    return t.build(cable_stub=cable_stub).translate((0, 0, seat_z(p)))


def placed_carrier(t, p):
    return carrier(t, p).translate((0, 0, p["tank"]["floor"]))


# ---- checks -------------------------------------------------------------
def checks(t, p) -> list[tuple[str, float, float]]:
    """(check, value, minimum) for one transducer; ok when value ≥ minimum."""
    lim, lg, r = p["checks"], p["absorber_ledge"], p["tank"]["inner_diameter"] / 2
    face, focus, wz = seat_z(p) + t.rim_z, seat_z(p) + t.focus_z, water_z(p)
    rise = r * math.tan(math.radians(lg["tilt"]))
    lz = ledge_z(p)
    return [
        ("water above face (≥ 0.8 R, Siansonic)", wz - face, t.min_liquid_depth),
        ("ledge lowest point above focus", lz - rise - focus, lim["ledge_above_focus"]),
        ("water over absorber on ledge", wz - (lz + rise) - lg["absorber_thickness"], lim["water_over_absorber"]),
        ("rim notch above water", outer_h(p) - p["cable_notch"]["depth"] - wz, lim["rim_above_water"]),
        ("room for the cable to bend up", r - t.radial_envelope, lim["cable_bend_room"]),
        ("gland above carrier collar",
         t.cable_exit["axis_height"] - t.cable_exit["gland_flange_diameter"] / 2 - p["carrier"]["collar_height"],
         lim["gland_over_collar"]),
    ]
