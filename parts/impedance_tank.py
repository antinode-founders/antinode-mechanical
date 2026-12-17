"""Impedance-measurement tank for the Siansonic TQ20 transducers.

The transducer stands face-up on the tank floor so its electrical
impedance can be measured in air (tank empty) and loaded by water (tank
filled), for designing its matching network.

Three printed parts, no fasteners through the tank, so it has no
leak paths:

  carrier  bolts to the transducer's back face (2 × M3 × 6, A4 stainless)
           and centres it; a key lines the cable up with the rim notch.
  tank     a printed cup; a keyed ring on the floor locates the carrier,
           a notch at the rim lets the cable out, a fill groove marks the
           water level and a tilted ledge carries an optional acoustic
           absorber disc above the focus.

Frame: origin on the tank axis at the underside of the floor, +Z up.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cadquery as cq

from .transducer_tq20 import TQ20, VARIANTS


@dataclass(frozen=True)
class TankParams:
    # Tank
    inner_d: float = 120.0
    wall: float = 3.0
    floor: float = 4.0
    inner_h: float = 112.0          # floor top to rim
    # Carrier
    fit_clearance: float = 0.25     # radial, printed bore on a turned part
    carrier_base: float = 6.0
    carrier_collar_h: float = 6.0   # stays below the cable gland
    carrier_collar_wall: float = 2.5
    screw_clearance_d: float = 3.4
    screw_head_d: float = 6.0       # M3 socket head 5.5 + clearance
    screw_head_depth: float = 3.5   # leaves 2.5 mm clamped; M3 × 6 engages 3.5 mm
    key_w: float = 6.0
    key_l: float = 4.0
    # Locating ring on the floor
    ring_h: float = 4.0
    ring_wall: float = 3.0
    slip_clearance: float = 0.3     # carrier into ring
    # Cable exit
    notch_w: float = 7.0
    notch_depth: float = 10.0
    # Water level and absorber
    water_above_face: float = 70.0
    groove_w: float = 1.0
    groove_depth: float = 0.6
    ledge_w: float = 5.0
    ledge_t: float = 4.0
    ledge_tilt_deg: float = 10.0
    ledge_above_focus: float = 15.0   # at the ledge's lowest point, worst-case variant
    ledge_gap_w: float = 14.0         # gap over the cable
    absorber_t: float = 10.0          # TBD: absorber material and thickness not chosen
    fillet: float = 1.0

    @property
    def outer_d(self) -> float:
        return self.inner_d + 2 * self.wall

    @property
    def outer_h(self) -> float:
        return self.floor + self.inner_h


def carrier(t: TQ20, p: TankParams = TankParams()) -> cq.Workplane:
    bore_d = t.body_d + 2 * p.fit_clearance
    od = bore_d + 2 * p.carrier_collar_wall
    c = cq.Workplane("XY").circle(od / 2).extrude(p.carrier_base + p.carrier_collar_h)
    c = c.cut(cq.Workplane("XY").workplane(offset=p.carrier_base)
              .circle(bore_d / 2).extrude(p.carrier_collar_h + 1))
    # Key, on the cable side (-Y)
    key = (cq.Workplane("XY").center(0, -(od / 2 + p.key_l / 2 - 1))
           .rect(p.key_w, p.key_l + 2).extrude(p.carrier_base))
    c = c.union(key)
    # Counterbored M3 clearance holes from below
    pts = [(-t.mount_hole_spacing / 2, 0), (t.mount_hole_spacing / 2, 0)]
    c = c.cut(cq.Workplane("XY").pushPoints(pts).circle(p.screw_clearance_d / 2)
              .extrude(p.carrier_base + 1))
    c = c.cut(cq.Workplane("XY").pushPoints(pts).circle(p.screw_head_d / 2)
              .extrude(p.screw_head_depth))
    # Lead-in chamfer on the bore
    c = c.faces(">Z").edges("not(%LINE)").edges(cq.selectors.RadiusNthSelector(0)).chamfer(0.8)
    return c


def carrier_od(t: TQ20, p: TankParams) -> float:
    return t.body_d + 2 * p.fit_clearance + 2 * p.carrier_collar_wall


def ledge_z(p: TankParams, variants=VARIANTS.values()) -> float:
    """Height of the ledge's tilted top plane at the tank axis."""
    face_z = p.floor + p.carrier_base + max(v.body_h for v in variants)
    focus = max(p.floor + p.carrier_base + v.focus_z for v in variants)
    r = p.inner_d / 2
    return focus + p.ledge_above_focus + r * math.tan(math.radians(p.ledge_tilt_deg))


def water_z(t: TQ20, p: TankParams) -> float:
    return p.floor + p.carrier_base + t.rim_z + p.water_above_face


def tank(p: TankParams = TankParams(), t: TQ20 = VARIANTS["TQ20-0820"]) -> cq.Workplane:
    ri, ro = p.inner_d / 2, p.outer_d / 2
    shell = (cq.Workplane("XY").circle(ro).extrude(p.outer_h)
             .faces(">Z").workplane().circle(ri).cutBlind(-p.inner_h))
    shell = shell.edges("<Z").fillet(p.fillet * 2)

    # Locating ring with key slot
    cod = carrier_od(t, p)
    ring_id = cod + 2 * p.slip_clearance
    ring = (cq.Workplane("XY").workplane(offset=p.floor)
            .circle(ring_id / 2 + p.ring_wall).circle(ring_id / 2).extrude(p.ring_h))
    slot = (cq.Workplane("XY").workplane(offset=p.floor).center(0, -(ring_id / 2 + p.ring_wall / 2))
            .rect(p.key_w + 2 * p.slip_clearance, p.ring_wall + 2).extrude(p.ring_h + 1))
    ring = ring.cut(slot)
    shell = shell.union(ring)

    # Cable notch at the rim, on -Y
    notch = (cq.Workplane("XZ", origin=(0, -ri + 1, p.outer_h - p.notch_depth))
             .center(0, p.notch_depth / 2 + 0.5).rect(p.notch_w, p.notch_depth + 1)
             .extrude(p.wall + 2))
    notch = notch.union(
        cq.Workplane("XZ", origin=(0, -ri + 1, p.outer_h - p.notch_depth))
        .circle(p.notch_w / 2).extrude(p.wall + 2))
    shell = shell.cut(notch)

    # Fill groove on the inside wall
    wz = water_z(t, p)
    groove = (cq.Workplane("XY").workplane(offset=wz - p.groove_w / 2)
              .circle(ri + p.groove_depth).circle(ri - 0.1).extrude(p.groove_w))
    shell = shell.cut(groove)

    # Tilted absorber ledge: ring with a 45° chamfer underneath (prints without support)
    lz = ledge_z(p)
    prof = (cq.Workplane("XZ")
            .polyline([(ri - p.ledge_w, 0), (ri + 1.5, 0),
                       (ri + 1.5, -(p.ledge_w + p.ledge_t + 1.5)), (ri - p.ledge_w, -p.ledge_t)])
            .close().revolve(360, (0, 0, 0), (0, 1, 0)))
    gap = (cq.Workplane("XY").center(0, -ri).rect(p.ledge_gap_w, 2 * p.ledge_w + 6)
           .extrude(40, both=True))
    ledge = prof.cut(gap).rotate((0, 0, 0), (1, 0, 0), p.ledge_tilt_deg).translate((0, 0, lz))
    ledge = ledge.intersect(cq.Workplane("XY").circle(ro - 0.5).extrude(p.outer_h))
    shell = shell.union(ledge)
    return shell


def absorber_d(p: TankParams = TankParams()) -> float:
    """Largest absorber disc that drops past the rim and rests on the ledge."""
    return p.inner_d - 2.0


def checks(t: TQ20, p: TankParams = TankParams()) -> list[tuple[str, float, float, bool]]:
    """(check, value, limit, ok) for one variant."""
    face = p.floor + p.carrier_base + t.rim_z
    focus = p.floor + p.carrier_base + t.focus_z
    lz = ledge_z(p)
    r = p.inner_d / 2
    ledge_low = lz - r * math.tan(math.radians(p.ledge_tilt_deg))
    ledge_high = lz + r * math.tan(math.radians(p.ledge_tilt_deg))
    wz = water_z(t, p)
    return [
        ("water above face ≥ 0.8 R (Siansonic note 5)", wz - face, t.min_liquid_depth, wz - face >= t.min_liquid_depth),
        ("ledge lowest point above focus", ledge_low - focus, 10.0, ledge_low - focus >= 10.0),
        ("water covers absorber on ledge", wz - ledge_high - p.absorber_t, 3.0, wz - ledge_high - p.absorber_t >= 3.0),
        ("rim above water", p.outer_h - p.notch_depth - wz, 5.0, p.outer_h - p.notch_depth - wz >= 5.0),
        ("radial room for gland + tube to bend cable", r - t.radial_envelope, 15.0, r - t.radial_envelope >= 15.0),
        ("gland clears carrier collar", t.gland_axis_z - t.gland_flange_d / 2 - p.carrier_collar_h, 1.0,
         t.gland_axis_z - t.gland_flange_d / 2 - p.carrier_collar_h >= 1.0),
    ]


def assembly(t: TQ20, p: TankParams = TankParams()) -> cq.Assembly:
    a = cq.Assembly(name=f"impedance_tank_{t.part_no}")
    a.add(tank(p, t), name="tank", color=cq.Color(0.85, 0.85, 0.9, 0.6))
    a.add(carrier(t, p).translate((0, 0, p.floor)), name="carrier", color=cq.Color(0.2, 0.5, 0.8))
    a.add(t.build(cable_stub_l=4).translate((0, 0, p.floor + p.carrier_base)), name=t.part_no,
          color=cq.Color(0.7, 0.7, 0.72))
    return a
