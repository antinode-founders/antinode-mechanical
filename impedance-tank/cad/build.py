"""Build the impedance tank.

    python impedance-tank/cad/build.py            # parts, assemblies and checks
    python impedance-tank/cad/build.py --views    # also render views/

Writes out/: impedance_tank.{step,stl}, transducer_carrier.{step,stl} and
assembly_<transducer>.step for each transducer it fits. Exits 1 if a
check fails.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools"))

import cadquery as cq  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

import render  # noqa: E402
import tank as T  # noqa: E402
from render import C  # noqa: E402

ROOT = HERE.parent


def section_view(p, t, path: Path):
    fig, ax = plt.subplots(figsize=(7, 6.5), dpi=150)
    ri, wz = p["tank"]["inner_diameter"] / 2, T.water_z(p)
    ax.add_patch(Polygon([(-ri, p["tank"]["floor"]), (ri, p["tank"]["floor"]), (ri, wz), (-ri, wz)],
                         color=C["water"], zorder=0))
    render.section(ax, [(T.tank(p).val(), C["printed_light"]),
                        (T.placed_carrier(t, p).val(), C["printed"]),
                        (T.placed_transducer(t, p).val(), C["steel"])])
    focus = T.seat_z(p) + t.focus_z
    ax.plot(0, focus, "+", color=C["accent"], ms=12, mew=2, zorder=5)
    xr = T.outer_d(p) / 2 + 4
    for z, label in [(T.seat_z(p) + t.rim_z, "transducer rim"),
                     (focus, f"geometric focus (R{t.radius_of_curvature:g})"), (wz, "fill groove")]:
        ax.axhline(z, color="0.5", lw=0.5, ls="--", zorder=3)
        ax.text(xr, z, f"{label}  z = {z:.1f}", va="center", fontsize=7)
    lg = p["absorber_ledge"]
    ax.text(xr, T.ledge_z(p), f"absorber ledge, {lg['tilt']:g}° tilt\n(absorber TBD)", va="center", fontsize=7)
    ax.annotate("cable out over rim notch", (-ri, T.outer_h(p) - p["cable_notch"]["depth"]),
                (-ri - 5, T.outer_h(p) + 8), fontsize=7, ha="right", arrowprops=dict(arrowstyle="->", lw=0.5))
    ax.annotate(f"printed carrier, keyed into floor ring\n(2 × {p['carrier']['screw']}, out of plane)",
                (-14, p["tank"]["floor"] + 3), (-ri + 2, p["tank"]["floor"] - 14), fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.5))
    ax.set_aspect("equal"); ax.set_xlim(-T.outer_d(p) / 2 - 30, T.outer_d(p) / 2 + 75)
    ax.set_ylim(-20, T.outer_h(p) + 15); ax.set_xlabel("y (mm)"); ax.set_ylabel("z (mm)")
    ax.set_title(f"Impedance tank, mid-plane section, with {t.name}", fontsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--views", action="store_true")
    a = ap.parse_args(argv)
    p = T.load()
    out = ROOT / "out"; out.mkdir(exist_ok=True)
    ts = T.transducers(p)
    tk = T.tank(p)
    # The TQ20 bodies are identical, so one carrier fits all; check that.
    cr = T.carrier(ts[0], p)
    assert len({T.carrier_od(t, p) for t in ts}) == 1 and len({t.mount["spacing"] for t in ts}) == 1
    for obj, name in [(tk, "impedance_tank"), (cr, "transducer_carrier")]:
        cq.exporters.export(obj, str(out / f"{name}.step"))
        cq.exporters.export(obj, str(out / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)

    ok, rows = True, []
    for t in ts:
        asm = cq.Assembly(name=f"impedance_tank_{t.name}")
        asm.add(tk, name="tank"); asm.add(T.placed_carrier(t, p), name="carrier")
        asm.add(T.placed_transducer(t, p), name=t.name)
        asm.export(str(out / f"assembly_{t.name.lower()}.step"))
        for check, val, lim in T.checks(t, p):
            good = val >= lim; ok &= good
            rows.append(f"| {t.name} | {check} | {val:.1f} | {lim:g} | {'OK' if good else '**FAIL**'} |")
    report = ["| Transducer | Check | Value | Minimum | |", "| --- | --- | --- | --- | --- |", *rows]
    (out / "report.md").write_text("\n".join(report) + "\n")
    print("\n".join(report))

    if a.views:
        v = ROOT / "views"; t = max(ts, key=lambda t: t.radius_of_curvature)
        for ext in ("svg", "png"):
            section_view(p, t, v / f"section.{ext}")
        render.shaded([(tk.val(), C["printed_light"]), (T.placed_carrier(t, p).val(), C["printed"]),
                       (T.placed_transducer(t, p).val(), C["steel"])],
                      v / "cutaway.png", "Impedance tank, half section", elev=18, azim=-35, cut_x=0)
        render.shaded([(cr.val(), C["printed"])], v / "carrier.png", "Transducer carrier (underside)",
                      elev=-35, azim=-60)
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
