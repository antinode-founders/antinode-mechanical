"""Part geometry. Every function takes a derived Design and returns a solid.

Transducer-stack parts are in local coordinates (origin at the face centre,
+z towards the skin). Frame parts are in global coordinates (base top at
z = 0, +X along the forearm towards the hand, the target at X = Y = 0).
"""
from __future__ import annotations

import math

import cadquery as cq

from params import Design


def _cyl(r: float, z0: float, z1: float) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0).circle(r).extrude(z1 - z0)


def _ring(r0: float, r1: float, z0: float, z1: float) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0).circle(r1).circle(r0).extrude(z1 - z0)


def _slab(z0: float, z1: float, size: float = 1000) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0).rect(size, size).extrude(z1 - z0)


# ------------------------------------------------------------------ transducer stack
def transducer(d: Design) -> cq.Workplane:
    """Envelope of the transducer for fit checks (not a part)."""
    td = d.td
    body = _cyl(td["body_diameter"] / 2, -td["body_length"], 0)
    rc, a = td["radius_of_curvature"], td["aperture"]
    bowl = cq.Workplane("XY").sphere(rc).translate((0, 0, d.f_rim))
    body = body.cut(bowl.intersect(_cyl(a / 2, -d.sag - 0.01, 0.01)))
    rear = _cyl(td["rear_diameter"] / 2, -td["body_length"] - td["rear_length"], -td["body_length"])
    return body.union(rear)


def housing(d: Design) -> cq.Workplane:
    h = d.fx["housing"]
    L = d.td["body_length"]
    tube = _cyl(d.r_tube, d.z_tube_bottom, 0)
    ball = cq.Workplane("XY").sphere(d.R).intersect(_slab(d.z_ball_lo, d.z_ball_hi))
    part = tube.union(ball)
    # bore, damper shoulder, cable bay
    part = part.cut(_cyl(d.r_bore, d.z_shoulder, 0.1))
    part = part.cut(_cyl(d.r_bay, d.z_tube_bottom - 0.1, d.z_shoulder + 0.1))
    # O-ring grooves
    w = h["oring_groove_width"]
    for z in d.oring_z:
        part = part.cut(_cyl(d.r_groove, z - w / 2, z + w / 2))
    # 1 mm × 45° lead-in at the face so the glove meets no sharp edge
    cone = cq.Solid.makeCone(d.r_bore, d.r_bore + 1.0, 1.0, pnt=cq.Vector(0, 0, -1.0))
    part = part.cut(cq.Workplane("XY").add(cone))
    # three M3 heat-set inserts for the rear cap
    for i in range(3):
        a = math.radians(90 + 120 * i)
        part = part.cut(_cyl(2.0, d.z_tube_bottom - 0.1, d.z_tube_bottom + 6)
                        .translate((d.r_insert * math.cos(a), d.r_insert * math.sin(a), 0)))
    # tilt index marks: four shallow grooves down the neck
    for i in range(4):
        mark = (cq.Workplane("XY").box(1.0, 1.2, abs(d.z_ball_hi) - 1, centered=(True, True, False))
                .translate((0, 0, d.z_ball_hi + 0.5)))
        part = part.cut(mark.translate((d.r_tube, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 90 * i))
    return part


def rear_cap(d: Design) -> cq.Workplane:
    c = d.td["cable_diameter"]
    z0, z1 = d.z_cap_bottom, d.z_tube_bottom
    cap = _cyl(d.r_tube, z0, z1)
    cap = cap.cut(_cyl(c / 2 + 3, z0 - 0.1, z1 + 0.1))          # grommet seat
    slot = (cq.Workplane("XY").box(d.r_tube + 1, c + 1, z1 - z0 + 0.2, centered=(False, True, False))
            .translate((0, 0, z0 - 0.1)))                       # cable passes in sideways
    cap = cap.cut(slot)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        cap = cap.cut(_cyl(1.7, z0 - 0.1, z1 + 0.1).translate(
            (d.r_insert * math.cos(a), d.r_insert * math.sin(a), 0)))
    return cap


def damper(d: Design) -> cq.Workplane:
    return _ring(d.r_bay + 0.5, d.r_bore - 0.3, d.z_shoulder, d.z_shoulder + d.fx["housing"]["damper_thickness"])


def seat(d: Design) -> cq.Workplane:
    se, co = d.fx["seat"], d.fx["collar"]
    z_flange = d.z_floor - se["flange_thickness"]
    part = _cyl(d.r_seat, d.z_floor, d.z_seat_top)
    part = part.cut(_cyl(d.r_seat_bore, d.z_floor - 0.1, d.z_cup_lo))
    part = part.cut(cq.Workplane("XY").sphere(d.r_seat_sphere))
    part = part.cut(_cyl(d.r_spigot + co["spigot_clearance"], d.z_seat_top - co["spigot_height"], d.z_seat_top + 0.1))
    # flange: floor + drip rim + four stage screws
    rf = d.r_seat + se["flange"]
    part = part.union(_cyl(rf, z_flange, d.z_floor))
    part = part.union(_ring(rf - 3, rf, d.z_floor, d.z_floor + se["drip_rim"]))
    for hx, hy in d.fx["stage"]["holes"]:      # M6 cap screws from inside the seat
        part = part.cut(_cyl(3.3, z_flange - 0.1, d.z_floor + 0.1).translate((hx, hy, 0)))
        part = part.cut(_cyl(5.5, d.z_floor - 3.0, d.z_floor + 0.1).translate((hx, hy, 0)))
    # cable slot on −X, drain on +Y
    cs = se["cable_slot"]
    part = part.cut(cq.Workplane("XY").box(2 * d.r_seat, cs["width"], cs["height"], centered=(False, True, False))
                    .translate((-2 * d.r_seat, 0, d.z_floor)))
    part = part.cut(cq.Workplane("XZ").circle(2.5).extrude(-d.r_seat - 5).translate((0, 0, d.z_floor + 3)))
    # tilt lock: boss and M6 insert bore on +X, aimed at the ball centre height of the lock latitude
    b = se["lock_boss"]
    boss = cq.Workplane("YZ").circle(b / 2).extrude(8).translate((d.r_seat - 2, 0, d.z_lock))
    part = part.union(boss)
    part = part.cut(cq.Workplane("YZ").circle(4.0).extrude(d.r_seat + 10).translate((d.r_lock - 2, 0, d.z_lock)))
    return part


def collar(d: Design, s: float) -> cq.Workplane:
    co = d.fx["collar"]
    z_top = s - co["lip_height"]
    part = _ring(d.r_collar_in, d.r_seat, d.z_seat_top, 0)
    part = part.union(_ring(d.r_collar_in, d.r_spigot, d.z_seat_top - co["spigot_height"], d.z_seat_top))
    part = part.union(_ring(d.r_glove, d.r_seat, 0, co["shelf"]))
    if z_top > co["shelf"] + 0.01:
        part = part.union(_ring(d.r_glove, d.r_glove + co["wall"], co["shelf"], z_top))
    vent = (cq.Workplane("XY").box(co["vent_width"], co["wall"] + 4, 50, centered=(True, True, False))
            .translate((0, -(d.r_glove + co["wall"] / 2), co["shelf"])))
    part = part.cut(vent)
    label = (cq.Workplane("XY").workplane(offset=co["shelf"] - 0.6)
             .center(0, (d.r_glove + co["wall"] + d.r_seat) / 2 + 0.5)
             .text(f"s {s:g}", 6, 0.7, kind="bold"))
    return part.cut(label)


def lip(d: Design, s: float) -> cq.Workplane:
    co = d.fx["collar"]
    part = _ring(d.r_glove, d.r_glove + co["wall"], s - co["lip_height"], s)
    vent = (cq.Workplane("XY").box(co["vent_width"], co["wall"] + 4, 50, centered=(True, True, False))
            .translate((0, -(d.r_glove + co["wall"] / 2), 0)))
    return part.cut(vent)


def glove(d: Design, s: float) -> cq.Workplane:
    """Water-filled glove palm squeezed between face and skin (for the views)."""
    return _cyl(d.r_glove - 0.6, 0, s)


# ------------------------------------------------------------------ frame (global coordinates)
def base(d: Design) -> cq.Workplane:
    ba = d.fx["base"]
    part = (cq.Workplane("XY").box(d.base_length, ba["width"], ba["thickness"], centered=(True, True, False))
            .translate((0, 0, -ba["thickness"])))
    w = ba["slot_width"]
    for (x0, x1) in (d.elbow_range, d.hand_range):
        for y in (-30, 30):
            slot = (cq.Workplane("XY").slot2D(abs(x1 - x0) + w, w).extrude(ba["thickness"] + 1)
                    .translate(((x0 + x1) / 2, y, -ba["thickness"] - 0.5)))
            part = part.cut(slot)
    return part


def stage(d: Design) -> list:
    """Envelopes of the bought stack at the contact height: [(name, solid)]."""
    st = d.fx["stage"]
    j, xy = st["jack"], st["xy"]
    h = j["contact_height"]
    plates = (cq.Workplane("XY").box(j["x"], j["y"], 8, centered=(True, True, False))
              .union(cq.Workplane("XY").box(j["x"], j["y"], 8, centered=(True, True, False)).translate((0, 0, h - 8))))
    scissor = cq.Workplane("XY").box(j["x"] * 0.7, j["y"] * 0.8, h - 16, centered=(True, True, False)).translate((0, 0, 8))
    knob = cq.Workplane("XZ").circle(14).extrude(12).translate((0, -j["y"] / 2 - 18, h / 2))
    z = h
    bp = cq.Workplane("XY").box(76.2, 60, st["base_plate"], centered=(True, True, False)).translate((0, 0, z))
    z += st["base_plate"]
    def xr(along_x: bool, z0: float):
        L, W, H = xy["length"], xy["width"], xy["height_each"]
        body = cq.Workplane("XY").box(L if along_x else W, W if along_x else L, H, centered=(True, True, False))
        mic = (cq.Workplane("YZ").circle(4.75).extrude(30).translate((L / 2, -W / 2 + 9, H / 2)))
        if not along_x:
            mic = mic.rotate((0, 0, 0), (0, 0, 1), 90)
        return body.union(mic).translate((0, 0, z0))
    y_stage = xr(False, z)
    x_stage = xr(True, z + xy["height_each"])
    return [("jack", plates.union(scissor).union(knob)), ("xr25_base", bp),
            ("xr25_y", y_stage), ("xr25_x", x_stage)]


def tower(d: Design, kind: str, x: float) -> cq.Workplane:
    tw = d.fx["towers"]
    fx_, fy, ft = tw["foot"]
    p = tw["post"]
    cx, cy, cz = tw["elbow_cradle"] if kind == "elbow" else tw["hand_rest"]
    z_top = d.z_skin
    z_cradle = z_top - cz
    foot = cq.Workplane("XY").box(fx_, fy, ft, centered=(True, True, False))
    post = cq.Workplane("XY").box(p, p, z_cradle - ft, centered=(True, True, False)).translate((0, 0, ft))
    cradle = cq.Workplane("XY").box(cx, cy, cz, centered=(True, True, False)).translate((0, 0, z_cradle))
    if kind == "elbow":
        trough = (cq.Workplane("YZ").circle(cy * 0.42).extrude(cx + 2)
                  .translate((-cx / 2 - 1, 0, z_top + cy * 0.42 - cz * 0.55)))
        cradle = cradle.cut(trough)
        wall = (cq.Workplane("XY").box(10, cy, cz + 25, centered=(True, True, False))
                .translate((-cx / 2 + 5, 0, z_cradle)))
        cradle = cradle.union(wall)
    for y in (cy / 2 - 6, -cy / 2 + 6):           # strap slots
        cradle = cradle.cut(cq.Workplane("XY").box(cx * 0.6, 4, cz + 40, centered=(True, True, False))
                            .translate((0, y, z_cradle - 5)))
    for y in (-30, 30):                            # knob-bolt holes through the foot
        foot = foot.cut(cq.Workplane("XY").circle(4.3).extrude(ft + 1).translate((0, y, -0.5)))
    part = foot.union(post).union(cradle)
    return part.translate((x, 0, 0))


def forearm(d: Design, L: float, target_from_olecranon: float) -> cq.Workplane:
    """Phantom forearm, palm down, for the views only."""
    x_ol = -target_from_olecranon
    secs = [(x_ol, 78, 62), (x_ol + 0.45 * L, 66, 46), (x_ol + L, 56, 34)]
    wires = []
    for x, w, h in secs:
        wp = cq.Workplane("YZ").workplane(offset=x).center(0, d.z_skin + h / 2 - 0.5).ellipse(w / 2, h / 2)
        wires.append(wp.val())
    arm = cq.Workplane("XY").add(cq.Solid.makeLoft([cq.Wire.assembleEdges(w.Edges()) if not isinstance(w, cq.Wire) else w for w in wires]))
    hand = (cq.Workplane("XY").box(90, 80, 26, centered=(False, True, False))
            .edges("|X").fillet(10).translate((x_ol + L - 5, 0, d.z_skin + 0.5)))
    return arm.union(hand)
