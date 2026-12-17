"""Siansonic TQ20 focused transducer: parameterised outline model.

Bought in. One model, a variant per params/tq20-*.yaml on top of
params/common.yaml. Other designs use it with:

    from antinode_cad import use
    tq20 = use("siansonic-tq20")
    t = tq20.load("tq20-0915")      # tq20.variants() lists them
    t.build(); t.focus_z; t.radial_envelope

Frame: origin on the axis at the back (mounting) face, +Z towards the
emitting face, cable leaving radially along -Y, mounting holes on X.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import cadquery as cq

from antinode_cad import Build, Part, Render, read_yaml

PARAMS = Path(__file__).resolve().parent / "params"


def variants() -> list[str]:
    return sorted(p.stem for p in PARAMS.glob("tq20-*.yaml"))


def load(name: str) -> "TQ20":
    return TQ20({**read_yaml(PARAMS / "common.yaml"), **read_yaml(PARAMS / f"{name.lower()}.yaml")})


@dataclass(frozen=True)
class TQ20:
    p: dict

    def __getattr__(self, k):
        try:
            return self.p[k]
        except KeyError:
            raise AttributeError(k) from None

    # ---- derived ------------------------------------------------------
    @property
    def sag(self) -> float:
        """Depth of the concave face below its edge: R − √(R² − a²)."""
        R, a = self.radius_of_curvature, self.aperture / 2
        return R - math.sqrt(R**2 - a**2)

    @property
    def rim_z(self) -> float:
        return self.body_length

    @property
    def bowl_edge_z(self) -> float:
        return self.body_length - self.face_recess

    @property
    def focus_z(self) -> float:
        """Geometric focus (centre of curvature) in the part frame."""
        return self.bowl_edge_z - self.sag + self.radius_of_curvature

    @property
    def focus_above_rim(self) -> float:
        return self.focus_z - self.rim_z

    @property
    def min_liquid_depth(self) -> float:
        return self.limits["min_liquid_depth_fraction"] * self.radius_of_curvature

    @property
    def radial_envelope(self) -> float:
        """Axis to the end of the cable protective tube (-Y)."""
        c = self.cable_exit
        return self.body_diameter / 2 + c["gland_length"] + c["tube_length"]

    # ---- geometry -----------------------------------------------------
    def build(self, with_cable: bool = True, cable_stub: float = 4.0) -> cq.Workplane:
        D, L, a, R = self.body_diameter, self.body_length, self.aperture / 2, self.radius_of_curvature
        body = cq.Workplane("XY").circle(D / 2).extrude(L)
        body = body.cut(cq.Workplane("XY").workplane(offset=self.bowl_edge_z)
                        .circle(a).extrude(self.face_recess + 0.01))
        bowl = (cq.Workplane("XY").sphere(R)
                .translate((0, 0, self.bowl_edge_z + math.sqrt(R**2 - a**2)))
                .intersect(cq.Workplane("XY").circle(a).extrude(L + 1)))
        body = body.cut(bowl)
        m = self.mount
        body = body.cut(cq.Workplane("XY")
                        .pushPoints([(-m["spacing"] / 2, 0), (m["spacing"] / 2, 0)])
                        .circle(m["tap_drill"] / 2).extrude(m["depth"]))
        if not with_cable:
            return body

        c, z = self.cable_exit, self.cable_exit["axis_height"]

        def cyl(r_from, d, length):  # along -Y from radius r_from
            return cq.Workplane("XZ", origin=(0, -r_from, z)).circle(d / 2).extrude(length)

        r0 = D / 2 - 0.5
        fl = c["gland_flange_length"]
        out = body.union(cyl(r0, c["gland_flange_diameter"], 0.5 + fl))
        out = out.union(cyl(r0 + 0.5 + fl, c["gland_diameter"], c["gland_length"] - fl))
        out = out.union(cyl(D / 2 + c["gland_length"], c["tube_diameter"], c["tube_length"]))
        if cable_stub > 0:
            out = out.union(cyl(self.radial_envelope, self.cable_diameter, cable_stub))
        return out


def build() -> Build:
    b = Build()
    b.notes += ["| Part | f | Aperture Ø | R | Sag | Focus above rim | Min. liquid depth |",
                "| --- | --- | --- | --- | --- | --- | --- |"]
    for n in variants():
        t = load(n)
        # Bought in: exported for use in other CAD, not drawn
        b.parts.append(Part(n, t.build(cable_stub=30), "stainless_316l", made=False))
        b.renders.append(Render(n, [Part(n, t.build(cable_stub=30), "stainless_316l").at()], camera="iso"))
        b.notes.append(f"| {t.name} | {t.frequency_mhz * 1000:.0f} kHz | {t.aperture:g} | "
                       f"{t.radius_of_curvature:g} | {t.sag:.2f} | {t.focus_above_rim:.1f} | {t.min_liquid_depth:.1f} |")
    return b
