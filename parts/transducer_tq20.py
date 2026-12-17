"""Siansonic TQ20 focused HIFU transducer: parameterised outline model.

One model covers the whole TQ20 family; a variant only changes the
aperture diameter, the radius of curvature and the frequency.

Coordinate frame: origin on the axis at the back (mounting) face,
+Z towards the emitting face, cable exiting radially along -Y.

Source: Siansonic drawings JRCJ01-P33230 (TQ20-0915), JRCJ01-P33231
(TQ20-0816) and JRCJ01-P33232 (TQ20-0820), all rev A0, dated 2026-12-16.
Values marked APPROX are scaled from the drawing, not dimensioned on it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import cadquery as cq


@dataclass(frozen=True)
class TQ20:
    part_no: str
    drawing: str
    frequency_khz: float
    aperture_d: float           # Ø of the opening in the front face (drawing)
    radius_of_curvature: float  # R of the concave face = geometric focal length

    # Housing — common to all three drawings
    body_d: float = 23.0
    body_h: float = 21.0
    face_recess: float = 1.0    # rim to edge of the concave face
    # Back face: 2 × M3-6H, drawing callout "↓6" thread / "Ø2.5 ↓4"
    mount_hole_spacing: float = 16.0
    mount_thread: str = "M3-6H"
    mount_hole_depth: float = 6.0
    mount_tap_d: float = 2.5
    # Cable gland: radial, axis 13.9 from the face the drawing dimensions from
    # (taken here as the back face — confirm on a part)
    gland_axis_z: float = 13.9
    gland_flange_d: float = 9.8
    gland_flange_l: float = 2.3          # APPROX
    gland_body_d: float = 7.7            # APPROX
    gland_l: float = 16.0                # APPROX, body edge to protective tube
    tube_d: float = 6.9                  # APPROX, cable protective tube
    tube_l: float = 12.0                 # APPROX
    cable_d: float = 4.0                 # APPROX
    cable_stub_l: float = 30.0           # model stub only; real cable is 2 m to BNC
    shell_material: str = "316L stainless steel"
    max_input_power_w: float = 35.0
    max_liquid_temp_c: float = 40.0

    # ---- derived ------------------------------------------------------
    @property
    def sag(self) -> float:
        """Depth of the concave bowl below its rim."""
        a = self.aperture_d / 2
        return self.radius_of_curvature - math.sqrt(self.radius_of_curvature**2 - a**2)

    @property
    def rim_z(self) -> float:
        return self.body_h

    @property
    def bowl_edge_z(self) -> float:
        return self.body_h - self.face_recess

    @property
    def bowl_apex_z(self) -> float:
        return self.bowl_edge_z - self.sag

    @property
    def focus_z(self) -> float:
        """Geometric focus (centre of curvature) in the part frame."""
        return self.bowl_apex_z + self.radius_of_curvature

    @property
    def focus_above_rim(self) -> float:
        return self.focus_z - self.rim_z

    @property
    def min_liquid_depth(self) -> float:
        """Siansonic note 5: liquid depth ≥ 80 % of the radius of curvature."""
        return 0.8 * self.radius_of_curvature

    @property
    def radial_envelope(self) -> float:
        """Distance from the axis to the end of the protective tube (-Y)."""
        return self.body_d / 2 + self.gland_l + self.tube_l

    # ---- geometry -----------------------------------------------------
    def build(self, with_cable: bool = True, cable_stub_l: float | None = None) -> cq.Workplane:
        body = cq.Workplane("XY").circle(self.body_d / 2).extrude(self.body_h)

        # 1 mm recess to the edge of the concave face
        body = body.cut(
            cq.Workplane("XY").workplane(offset=self.bowl_edge_z)
            .circle(self.aperture_d / 2).extrude(self.face_recess + 0.01)
        )
        # Concave spherical face
        centre_z = self.bowl_edge_z + math.sqrt(
            self.radius_of_curvature**2 - (self.aperture_d / 2) ** 2)
        bowl = (cq.Workplane("XY").sphere(self.radius_of_curvature)
                .translate((0, 0, centre_z)))
        bowl = bowl.intersect(
            cq.Workplane("XY").circle(self.aperture_d / 2).extrude(self.body_h + 1))
        body = body.cut(bowl)

        # Back-face tapped holes (modelled at tap-drill size)
        body = body.cut(
            cq.Workplane("XY")
            .pushPoints([(-self.mount_hole_spacing / 2, 0), (self.mount_hole_spacing / 2, 0)])
            .circle(self.mount_tap_d / 2).extrude(self.mount_hole_depth)
        )

        if not with_cable:
            return body

        r0 = self.body_d / 2 - 0.5  # start just inside the body
        xz = cq.Workplane("XZ", origin=(0, -r0, self.gland_axis_z))  # normal = -Y
        flange = xz.circle(self.gland_flange_d / 2).extrude(0.5 + self.gland_flange_l)
        gland = (cq.Workplane("XZ", origin=(0, -(r0 + 0.5 + self.gland_flange_l), self.gland_axis_z))
                 .circle(self.gland_body_d / 2)
                 .extrude(self.gland_l - self.gland_flange_l))
        tube = (cq.Workplane("XZ", origin=(0, -(self.body_d / 2 + self.gland_l), self.gland_axis_z))
                .circle(self.tube_d / 2).extrude(self.tube_l))
        cable = (cq.Workplane("XZ", origin=(0, -self.radial_envelope, self.gland_axis_z))
                 .circle(self.cable_d / 2)
                 .extrude(self.cable_stub_l if cable_stub_l is None else cable_stub_l))
        return body.union(flange).union(gland).union(tube).union(cable)


VARIANTS: dict[str, TQ20] = {
    "TQ20-0915": TQ20("TQ20-0915", "JRCJ01-P33230 A0", 900, aperture_d=18.0, radius_of_curvature=15.0),
    "TQ20-0816": TQ20("TQ20-0816", "JRCJ01-P33231 A0", 800, aperture_d=19.0, radius_of_curvature=16.4),
    "TQ20-0820": TQ20("TQ20-0820", "JRCJ01-P33232 A0", 800, aperture_d=19.0, radius_of_curvature=20.0),
}


if __name__ == "__main__":
    print(f"{'part':10} {'f kHz':>6} {'Ø ap':>5} {'R':>5} {'sag':>5} {'focus↑rim':>9} {'min depth':>9}")
    for v in VARIANTS.values():
        print(f"{v.part_no:10} {v.frequency_khz:6.0f} {v.aperture_d:5.1f} {v.radius_of_curvature:5.1f} "
              f"{v.sag:5.2f} {v.focus_above_rim:9.2f} {v.min_liquid_depth:9.1f}")
