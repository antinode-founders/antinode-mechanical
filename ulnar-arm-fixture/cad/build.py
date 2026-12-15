"""Build the ulnar arm fixture for one or more transducers.

    python cad/build.py                 # every transducer that can be built
    python cad/build.py tq20-0915 --views

Writes out/<transducer>/: assembly.step, stl/*.stl for the made parts, and
report.md with the derived values and checks. --views also renders PNGs
into views/.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq  # noqa: E402

import parts  # noqa: E402
from params import ROOT, ParameterError, load, transducer_names  # noqa: E402

C = {  # antinode style tokens
    "housing": "#9B82F0", "cap": "#4A2FA8", "damper": "#565D6B", "oring": "#141619",
    "transducer": "#292D35", "seat": "#D0BCA8", "collar": "#7C5CE6", "lip": "#B69C84",
    "glove": "#1B8B87", "stage": "#8B93A1", "base": "#E4D6C7", "tower": "#B69C84",
    "arm": "#C4A484",
}


def orings(d):
    cs = d.fx["housing"]["oring_cs"]
    rc = d.td["body_diameter"] / 2 + cs / 2 * (1 - d.fx["housing"]["oring_squeeze"]) + 0.01
    out = None
    for z in d.oring_z:
        t = cq.Workplane("XY").add(cq.Solid.makeTorus(rc, cs / 2 * 0.95, pnt=cq.Vector(0, 0, z)))
        out = t if out is None else out.union(t)
    return out


def stack(d, s, tilt=0.0, with_glove=True):
    """Transducer stack in local coordinates: (name, solid, colour, opacity)."""
    moving = [("housing", parts.housing(d), C["housing"], 1.0),
              ("rear_cap", parts.rear_cap(d), C["cap"], 1.0),
              ("damper", parts.damper(d), C["damper"], 1.0),
              ("orings", orings(d), C["oring"], 1.0),
              ("transducer", parts.transducer(d), C["transducer"], 1.0)]
    if tilt:
        moving = [(n, w.rotate((0, 0, 0), (0, 1, 0), tilt), c, o) for n, w, c, o in moving]
    fixed = [("seat", parts.seat(d), C["seat"], 1.0),
             ("collar", parts.collar(d, s), C["collar"], 1.0),
             ("lip", parts.lip(d, s), C["lip"], 1.0)]
    if with_glove:
        fixed.append(("glove", parts.glove(d, s), C["glove"], 0.45))
    return moving + fixed


def frame(d, with_arm=True):
    L = 0.5 * (d.fx["participant"]["forearm_length"]["min"] + d.fx["participant"]["forearm_length"]["max"])
    t_ol = max(0.5 * L, d.target_from_olecranon_min)
    ex, hx = d.fx["towers"]["elbow_cradle"][0], d.fx["towers"]["hand_rest"][0]
    items = [("base", parts.base(d), C["base"], 1.0)]
    items += [(n, w, C["stage"] if n != "jack" else "#565D6B", 1.0) for n, w in parts.stage(d)]
    items += [
             ("tower_elbow", parts.tower(d, "elbow", -t_ol + ex / 2), C["tower"], 1.0),
             ("tower_hand", parts.tower(d, "hand", -t_ol + L + hx / 2 - 10), C["tower"], 1.0)]
    if with_arm:
        items.append(("forearm", parts.forearm(d, L, t_ol), C["arm"], 0.35))
    return items


def assembled(d, s, tilt=0.0, with_arm=True):
    up = (0, 0, d.z_face)
    return [(n, w.translate(up), c, o) for n, w, c, o in stack(d, s, tilt)] + frame(d, with_arm)


def build(name, views=False, tilt=10.0):
    d = load(name)
    out = ROOT / "out" / name
    (out / "stl").mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(d.report())
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / f"{name}.md").write_text(d.report())

    asm = cq.Assembly(name=f"ulnar-arm-fixture-{name}")
    for n, w, c, o in assembled(d, d.s_nominal):
        if n in ("forearm", "glove"):
            continue
        asm.add(w, name=n, color=cq.Color(*[int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], 1.0))
    asm.save(str(out / "assembly.step"))

    made = {"housing": parts.housing(d), "rear_cap": parts.rear_cap(d), "seat": parts.seat(d)}
    for s in d.rings:
        made[f"collar_s{s:g}"] = parts.collar(d, s)
    for n, w in made.items():
        cq.exporters.export(w, str(out / "stl" / f"{n}.stl"), tolerance=0.05, angularTolerance=0.1)

    if views:
        render_views(d, name, tilt)
    failed = [c for c in d.checks if c[1] is False]
    print(f"{name}: {len(d.rings)} rings, {len(d.placeholders_used)} placeholders, "
          f"{len(failed)} failed checks -> {out.relative_to(ROOT)}")
    return d


def _halve(items, keep_y_negative=True):
    cutter = cq.Workplane("XY").box(4000, 2000, 4000).translate((0, 1000 if keep_y_negative else -1000, 0))
    out = []
    for n, w, c, o in items:
        try:
            out.append((n, w.cut(cutter).val(), c, o))
        except Exception:
            out.append((n, w.val(), c, o))
    return out


def render_views(d, name, tilt):
    from render import render
    vdir = ROOT / "views"
    vdir.mkdir(exist_ok=True)
    s = d.s_nominal
    full = [(w.val(), c, o) for n, w, c, o in assembled(d, s)]
    zf = d.z_face
    render(full, vdir / f"{name}-assembly.png",
           {"position": (650, -900, zf + 520), "focal_point": (0, 0, zf * 0.55), "zoom": 1.25})
    sec = _halve(assembled(d, s, tilt=0))
    render([(w, c, o) for n, w, c, o in sec], vdir / f"{name}-section.png",
           {"position": (0, 1000, zf), "focal_point": (0, 0, zf - 40), "parallel_scale": 230},
           size=(1600, 1000))
    zc = (d.z_floor + s) / 2
    st = _halve(stack(d, s, tilt=tilt))
    render([(w, c, o) for n, w, c, o in st], vdir / f"{name}-stack-tilted.png",
           {"position": (0, 500, zc), "focal_point": (0, 0, zc), "parallel_scale": 0.62 * (s - d.z_floor + 20)},
           size=(1400, 1300))
    # exploded stack, quarter cut away
    q = cq.Workplane("XY").box(500, 500, 1000, centered=(False, False, True)).rotate((0, 0, 0), (0, 0, 1), 180)
    gaps = {"lip": 60, "glove": 60, "collar": 40, "transducer": 20, "orings": 20, "damper": 20,
            "housing": 0, "rear_cap": -30, "seat": -70}
    ex = []
    for n, w, c, o in stack(d, s):
        w = w.translate((0, 0, gaps.get(n, 0)))
        if n in ("seat", "collar", "housing"):
            w = w.cut(q)
        ex.append((w.val(), c, o))
    render(ex, vdir / f"{name}-exploded.png",
           {"position": (-420, -520, 300), "focal_point": (0, 0, -15), "zoom": 1.0}, size=(1300, 1500))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--views", action="store_true")
    ap.add_argument("--tilt", type=float, default=10.0)
    a = ap.parse_args()
    bad = 0
    for n in a.names or transducer_names():
        try:
            build(n, a.views, a.tilt)
        except ParameterError as e:
            print(f"{n}: not built — {e}")
            bad += 1 if a.names else 0
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
