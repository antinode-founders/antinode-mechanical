"""Load the fixture and transducer parameters and derive every dimension.

Lengths in mm, angles in degrees. Coordinates of the transducer stack are
local: the origin is the centre of the transducer face (the rim plane),
which is also the centre of the tilt ball; +z points up, towards the skin.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PARAMS = ROOT / "params"


class ParameterError(Exception):
    pass


def _yaml(path: Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def _resolve(tree, placeholders, used: list, path: str, allow: bool):
    """Replace TBD with the placeholder at the same path, recording each use."""
    if isinstance(tree, dict):
        return {k: _resolve(v, (placeholders or {}).get(k) if isinstance(placeholders, dict) else None,
                            used, f"{path}.{k}" if path else k, allow)
                for k, v in tree.items()}
    if isinstance(tree, list):
        return [_resolve(v, None, used, f"{path}[{i}]", allow) for i, v in enumerate(tree)]
    if tree == "TBD":
        if not allow or placeholders is None or isinstance(placeholders, dict):
            raise ParameterError(f"{path} is TBD and has no placeholder")
        used.append((path, placeholders))
        return placeholders
    return tree


def transducer_names() -> list[str]:
    return sorted(p.stem for p in (PARAMS / "transducers").glob("*.yaml"))


@dataclass
class Design:
    name: str
    fx: dict
    td: dict
    placeholders_used: list = field(default_factory=list)
    checks: list = field(default_factory=list)   # (name, ok, detail)

    # ---------------------------------------------------------------- derive
    def derive(self):
        fx, td = self.fx, self.td
        h, se, co = fx["housing"], fx["seat"], fx["collar"]
        self.tilt = fx["tilt_max"]
        t = math.radians(self.tilt)

        # Acoustics: distance from the rim plane to the geometric focus
        a, rc = td["aperture"], td["radius_of_curvature"]
        self.sag = rc - math.sqrt(rc**2 - (a / 2) ** 2)
        self.f_rim = rc - self.sag
        self.k = fx["coupling"]["c_tissue"] / fx["coupling"]["c_water"]

        # Housing bore and O-ring glands
        D, L = td["body_diameter"], td["body_length"]
        self.r_bore = D / 2 + h["radial_gap"]
        self.gland = h["oring_cs"] * (1 - h["oring_squeeze"])
        self.r_groove = D / 2 + self.gland
        self.r_tube = self.r_groove + h["wall"]
        self.oring_z = [-p * L for p in h["oring_positions"]]
        self.oring_id = 2 * self.r_groove - 2 * h["oring_cs"]
        self.r_bay = max(td["rear_diameter"], td["cable_diameter"]) / 2 + 2
        self.z_shoulder = -L - h["damper_thickness"]
        self.z_tube_bottom = self.z_shoulder - td["rear_length"] - h["bay_clearance"]
        self.z_cap_bottom = self.z_tube_bottom - h["cap_thickness"]
        self.r_insert = (self.r_bay + self.r_tube) / 2

        # Ball zone: the seat touches latitudes cup_band; the ball must cover
        # them at any tilt up to tilt_max.
        c0, c1 = h["cup_band"]
        self.lat_lo, self.lat_hi = c0 - self.tilt, c1 + self.tilt
        R = self.r_tube / math.cos(math.radians(self.lat_lo))
        self.R = math.ceil(R * 2) / 2
        self.z_ball_lo = self.R * math.sin(math.radians(self.lat_lo))
        self.z_ball_hi = self.R * math.sin(math.radians(self.lat_hi))

        # Swept housing above the face plane sets the glove bore
        self.r_sweep = self._sweep_above_face()
        self.r_glove = math.ceil(self.r_sweep + co["glove_clearance"])

        # Seat
        self.r_seat_sphere = self.R + h["ball_clearance"]
        self.z_cup_lo = self.R * math.sin(math.radians(c0))
        self.z_cup_hi = self.R * math.sin(math.radians(c1))
        self.z_seat_top = self.z_cup_hi + co["spigot_height"]
        lowest = min(self.z_cap_bottom,
                     self.z_cap_bottom * math.cos(t) - self.r_tube * math.sin(t))
        r_swing = self.r_tube * math.cos(t) + abs(self.z_cap_bottom) * math.sin(t)
        self.r_seat_bore = max(r_swing, self.R * math.cos(math.radians(c0))) + se["swing_clearance"]
        self.r_seat = math.ceil(max(self.r_seat_bore, self.R + co["wall"]) + se["wall"])
        self.z_floor = min(lowest - 5,
                           self.z_cap_bottom - td["cable_bend_radius"] - td["cable_diameter"])
        self.z_lock = self.R * math.sin(math.radians(se["lock_latitude"]))
        self.r_lock = self.R * math.cos(math.radians(se["lock_latitude"]))

        # Collar rings
        self.r_collar_in = self.R + se["swing_clearance"]
        self.r_spigot = self.r_seat - se["wall"] / 2
        step = fx["coupling"]["standoff_step"]
        self.s_min = co["lip_height"] + co["shelf"]
        dmin, dmax = (fx["participant"]["nerve_depth"][k] for k in ("min", "max"))
        s_hi = self.f_rim - dmin * self.k
        first = math.ceil(self.s_min / step - 1e-9) * step
        n = int(math.floor((s_hi - first) / step + 1e-9)) + 1
        self.rings = [round(first + i * step, 3) for i in range(max(n, 0))]
        self.d_reach = ((self.f_rim - max(self.rings)) / self.k if self.rings else None,
                        (self.f_rim - min(self.rings)) / self.k if self.rings else None)
        self.s_nominal = self.rings[len(self.rings) // 2] if self.rings else self.s_min

        # Layout along the forearm (X) and heights (global, base top at z = 0)
        st, tw, ba = fx["stage"], fx["towers"], fx["base"]
        xy = st["xy"]
        self.x_excl = max(self.r_seat + st["travel"]["x"] / 2,
                          xy["length"] / 2 + st["travel"]["x"] / 2,
                          xy["micrometer_overall_max"] / 2,
                          st["jack"]["x"] / 2) + tw["clearance"]
        self.stack_xy = st["base_plate"] + 2 * xy["height_each"]
        self.stage_height = st["jack"]["contact_height"] + self.stack_xy
        ex, hx = tw["elbow_cradle"][0], tw["hand_rest"][0]
        Lmin, Lmax = (fx["participant"]["forearm_length"][k] for k in ("min", "max"))
        self.target_from_olecranon_min = self.x_excl + ex
        self.target_from_wrist_min = self.x_excl
        self.forearm_min_feasible = self.target_from_olecranon_min + self.target_from_wrist_min
        # tower centre ranges (olecranon at the outer end of the elbow cradle)
        self.elbow_range = (-(Lmax - self.x_excl) + ex / 2, -(self.x_excl + ex / 2))
        self.hand_range = (self.x_excl + hx / 2, Lmax - self.target_from_olecranon_min + hx / 2)
        self.x_max = max(abs(self.elbow_range[0]), self.hand_range[1]) + max(ex, hx) / 2
        self.base_length = 2 * (self.x_max + ba["margin"])
        self.z_face = self.stage_height + (-self.z_floor) + se["flange_thickness"]
        self.z_drop = st["jack"]["contact_height"] - st["jack"]["height_min"]
        self.z_rise = st["jack"]["height_max"] - st["jack"]["contact_height"]
        self.z_skin = self.z_face + self.s_nominal
        self.lift_to_clear = self.s_nominal + co["lip_height"] + 5   # lower collar this far to fit the arm
        self.run_checks()
        return self

    def _sweep_above_face(self) -> float:
        """Largest radius any part of the housing reaches above z = 0 at any tilt."""
        best = 0.0
        r, zb = self.r_tube, self.z_ball_hi
        for i in range(0, 61):
            th = math.radians(self.tilt * i / 60)
            for j in range(0, 41):
                z = zb * j / 40
                for x in (r, -r):
                    xr = x * math.cos(th) + z * math.sin(th)
                    zr = -x * math.sin(th) + z * math.cos(th)
                    if zr >= 0:
                        best = max(best, abs(xr))
            best = max(best, r * math.cos(th))
        return best

    def tilt_limit(self, s: float) -> float:
        """Largest tilt at standoff s that keeps tilt_margin of water over the housing rim."""
        m = self.fx["coupling"]["tilt_margin"]
        v = (s - m) / self.r_tube
        if v <= 0:
            return 0.0
        return min(self.tilt, math.degrees(math.asin(min(v, 1.0))))

    def run_checks(self):
        h = self.fx["housing"]
        Lmin = self.fx["participant"]["forearm_length"]["min"]
        dmin, dmax = (self.fx["participant"]["nerve_depth"][k] for k in ("min", "max"))
        c = self.checks
        c.append(("O-ring gland deeper than the radial gap", self.gland > h["radial_gap"],
                  f"gland {self.gland:.2f} > gap {h['radial_gap']:.2f}"))
        c.append(("Damper shoulder at least rear_shoulder wide",
                  self.r_bore - self.r_bay >= h["rear_shoulder"],
                  f"bore {self.r_bore:.1f} − bay {self.r_bay:.1f} = {self.r_bore - self.r_bay:.1f}"))
        c.append(("Wall for the rear-cap inserts (≥ 7 mm)", self.r_tube - self.r_bay >= 7,
                  f"{self.r_tube - self.r_bay:.1f} mm"))
        c.append(("Ball never rises above the face plane", self.lat_hi + self.tilt <= 0,
                  f"top latitude {self.lat_hi}° + tilt {self.tilt}°"))
        c.append(("Seat cup band lies inside the ball zone",
                  self.lat_lo <= self.fx["housing"]["cup_band"][0]
                  and self.lat_hi >= self.fx["housing"]["cup_band"][1], ""))
        c.append(("Lock screw lands on the ball zone",
                  self.lat_lo < self.fx["seat"]["lock_latitude"] < self.lat_hi, ""))
        c.append(("At least one collar ring", bool(self.rings), f"{len(self.rings)} rings"))
        if self.rings:
            c.append(("Nerve depths this transducer reaches (others need another transducer)",
                      None, f"{self.d_reach[0]:.1f} to {self.d_reach[1]:.1f} mm of "
                            f"{dmin} to {dmax} mm"))
        c.append(("Jack lowers the lip clear of the skin", self.z_drop >= self.lift_to_clear,
                  f"drop {self.z_drop:.1f} mm ≥ {self.lift_to_clear:.1f} mm"))
        hole_r = max(math.hypot(*h_) for h_ in self.fx["stage"]["holes"])
        c.append(("Stage screws land inside the seat bore (head clearance 6 mm)",
                  hole_r + 6 <= self.r_seat_bore, f"hole radius {hole_r:.1f} mm, bore {self.r_seat_bore:.1f} mm"))
        c.append(("Shortest forearm fits between the supports", Lmin >= self.forearm_min_feasible,
                  f"needs {self.forearm_min_feasible:.0f} mm, shortest {Lmin} mm"))

    # ---------------------------------------------------------------- report
    def report(self) -> str:
        L = []
        w = L.append
        w(f"# {self.td['name']} — derived values\n")
        w("Generated by `cad/build.py`; do not edit.\n")
        if self.placeholders_used:
            w("**Placeholder build.** These values are TBD and were replaced with the "
              "trial values in `params/placeholders.yaml`; the parts below are not "
              "for manufacture until they are known:\n")
            w("| Parameter | Placeholder |\n|---|---|")
            for p, v in self.placeholders_used:
                w(f"| `{p}` | {v} |")
            w("")
        w("## Checks\n\n| Check | Result | Detail |\n|---|---|---|")
        for n, ok, d in self.checks:
            w(f"| {n} | {'note' if ok is None else 'pass' if ok else '**FAIL**'} | {d} |")
        w("\n## Acoustics\n\n| Quantity | Value |\n|---|---|")
        w(f"| Face depth (sag) | {self.sag:.2f} mm |")
        w(f"| Rim plane to focus `f` | {self.f_rim:.2f} mm |")
        w(f"| `c_tissue / c_water` | {self.k:.3f} |")
        w("\n## Collar rings\n\n`s` is the face (rim plane) to skin distance; "
          "the ring is chosen from the nerve depth `d` measured by imaging: "
          "`s = f − d · c_tissue / c_water`, rounded to the nearest ring.\n")
        w("| Ring `s` (mm) | Nerve depth `d` at the focus (mm) | Tilt available (±°) |\n|---|---|---|")
        for s in self.rings:
            w(f"| {s:g} | {(self.f_rim - s) / self.k:.1f} | {self.tilt_limit(s):.0f} |")
        w(f"\nReachable nerve depth: {self.d_reach[0]:.1f} to {self.d_reach[1]:.1f} mm.\n"
          if self.rings else "")
        w("## Key dimensions\n\n| Dimension | Value |\n|---|---|")
        rows = [
            ("Housing bore Ø", 2 * self.r_bore), ("Housing tube Ø", 2 * self.r_tube),
            ("O-ring groove Ø (bottom)", 2 * self.r_groove),
            ("O-ring: cross-section × approx. ID", f"{self.fx['housing']['oring_cs']} × {self.oring_id:.1f}"),
            ("Ball Ø", 2 * self.R), ("Ball zone latitudes", f"{self.lat_lo}° to {self.lat_hi}°"),
            ("Housing length, face to cap", -self.z_cap_bottom),
            ("Seat Ø", 2 * self.r_seat), ("Seat height, face to flange", -self.z_floor + self.fx['seat']['flange_thickness']),
            ("Glove bore Ø", 2 * self.r_glove),
            ("Stage height at contact (jack + base plate + XY)", self.stage_height),
            ("Jack travel below / above contact", f"{self.z_drop:.1f} / {self.z_rise:.1f} mm"),
            ("Face height above base at contact", self.z_face), ("Skin height at nominal ring", self.z_skin),
            ("Keep-out either side of the target (X)", self.x_excl),
            ("Target ≥ from olecranon", self.target_from_olecranon_min),
            ("Target ≥ from wrist crease", self.target_from_wrist_min),
            ("Shortest forearm that fits", self.forearm_min_feasible),
            ("Elbow tower centre range X", f"{self.elbow_range[0]:.0f} to {self.elbow_range[1]:.0f}"),
            ("Hand tower centre range X", f"{self.hand_range[0]:.0f} to {self.hand_range[1]:.0f}"),
            ("Base plate length", self.base_length),
            ("Imaging probe envelope below the face: Ø", 2 * self.r_tube),
            ("Imaging probe envelope below the face: length", -self.z_floor - 5),
        ]
        for n, v in rows:
            w(f"| {n} | {v:.1f} mm |" if isinstance(v, float) else f"| {n} | {v} |")
        return "\n".join(L) + "\n"


def load(name: str, allow_placeholders: bool = True) -> Design:
    fx = _yaml(PARAMS / "fixture.yaml")
    td = _yaml(PARAMS / "transducers" / f"{name}.yaml")
    ph = _yaml(PARAMS / "placeholders.yaml")
    used: list = []
    fx = _resolve(fx, ph, used, "", allow_placeholders)
    td = _resolve(td, ph.get("transducer"), used, "transducer", allow_placeholders)
    return Design(name=name, fx=fx, td=td, placeholders_used=used).derive()


if __name__ == "__main__":
    import sys
    for n in sys.argv[1:] or transducer_names():
        try:
            print(load(n).report())
        except ParameterError as e:
            print(f"{n}: cannot build — {e}\n")
