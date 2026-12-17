"""Build every model: STEP and STL exports, a section drawing and a
rendered preview per transducer variant.

    python build.py            # all
    python build.py TQ20-0915  # one variant
"""
from __future__ import annotations

import sys
from pathlib import Path

import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

from parts.transducer_tq20 import VARIANTS
from parts.impedance_tank import TankParams, assembly, carrier, checks, tank

ROOT = Path(__file__).parent
OUT = ROOT / "exports"
RENDERS = ROOT / "renders"


def mesh(shape: cq.Shape, tol=0.1):
    verts, tris = shape.tessellate(tol, 0.3)
    v = np.array([(p.x, p.y, p.z) for p in verts])
    return v, np.array(tris)


def render(parts, path: Path, title: str, elev=22, azim=-60, cut_x=None):
    """parts: list of (cq.Shape, rgba). Optional half-section at x > cut_x."""
    fig = plt.figure(figsize=(6, 6), dpi=150)
    ax = fig.add_subplot(projection="3d")
    light = np.array([0.4, -0.6, 0.7]); light /= np.linalg.norm(light)
    allv, alltri, allcol = [], [], []
    for shape, rgba in parts:
        if cut_x is not None:
            bb = shape.BoundingBox()
            box = cq.Solid.makeBox(bb.xlen + 10, bb.ylen + 10, bb.zlen + 10,
                                   cq.Vector(cut_x, bb.ymin - 5, bb.zmin - 5))
            shape = shape.cut(box)
        v, t = mesh(shape)
        if len(t) == 0:
            continue
        tri = v[t]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.45 + 0.55 * np.clip(np.abs(n @ light), 0, 1)
        cols = np.array(rgba)[None, :].repeat(len(tri), 0)
        cols[:, :3] *= shade[:, None]
        alltri.append(tri); allcol.append(cols); allv.append(v)
    # one collection, so faces of different parts are depth-sorted together
    ax.add_collection3d(Poly3DCollection(np.vstack(alltri), facecolors=np.vstack(allcol), edgecolors="none"))
    v = np.vstack(allv)
    c = (v.max(0) + v.min(0)) / 2; r = (v.max(0) - v.min(0)).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off()
    ax.set_title(title, fontsize=10)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def section_svg(asm: cq.Assembly, path: Path):
    shapes = []
    for name, part in asm.traverse():
        if part.obj is None:
            continue
        s = part.obj.val() if isinstance(part.obj, cq.Workplane) else part.obj
        s = s.moved(part.loc)
        bb = s.BoundingBox()
        s = s.cut(cq.Solid.makeBox(bb.xlen + 10, bb.ylen + 10, bb.zlen + 10,
                                   cq.Vector(0, bb.ymin - 5, bb.zmin - 5)))
        shapes.append(s)
    comp = cq.Compound.makeCompound(shapes)
    cq.exporters.export(comp, str(path), opt={
        "projectionDir": (-1, 0, 0), "showHidden": False, "width": 700, "height": 700,
        "marginLeft": 20, "marginTop": 20, "strokeWidth": 0.4})


def main(names):
    OUT.mkdir(exist_ok=True); RENDERS.mkdir(exist_ok=True)
    p = TankParams()
    ok = True
    # The tank and carrier fit all three variants: build them once.
    ref = VARIANTS["TQ20-0820"]
    tk, cr = tank(p, ref), carrier(ref, p)
    for obj, name in [(tk, "impedance_tank"), (cr, "transducer_carrier")]:
        cq.exporters.export(obj, str(OUT / f"{name}.step"))
        cq.exporters.export(obj, str(OUT / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)
    for n in names:
        t = VARIANTS[n]
        solid = t.build()
        cq.exporters.export(solid, str(OUT / f"{n}.step"))
        cq.exporters.export(solid, str(OUT / f"{n}.stl"))
        asm = assembly(t, p)
        asm.save(str(OUT / f"impedance_tank_assembly_{n}.step"))
        render([(solid.val(), (0.75, 0.75, 0.78, 1))], RENDERS / f"{n}.png",
               f"{n}  ·  {t.frequency_khz:.0f} kHz  ·  Ø{t.aperture_d:g}  R{t.radius_of_curvature:g}",
               elev=35, azim=-50)
        for check, val, lim, good in checks(t, p):
            ok &= good
            print(f"{n:10} {'OK ' if good else 'FAIL'} {check}: {val:.1f} (limit {lim:g})")
    z0 = p.floor + p.carrier_base
    render([(tk.val(), (0.82, 0.84, 0.9, 1)),
            (cr.val().moved(cq.Location(cq.Vector(0, 0, p.floor))), (0.25, 0.5, 0.8, 1)),
            (ref.build(cable_stub_l=4).val().moved(cq.Location(cq.Vector(0, 0, z0))), (0.7, 0.7, 0.72, 1))],
           RENDERS / "impedance_tank_cutaway.png", "Impedance tank, half section", elev=18, azim=-35, cut_x=0)
    render([(cr.val(), (0.25, 0.5, 0.8, 1))], RENDERS / "transducer_carrier.png",
           "Transducer carrier (underside)", elev=-35, azim=-60)
    return ok




def section_figure(t, p: TankParams, path: Path):
    """Annotated mid-plane (x = 0) section of the tank with one transducer."""
    import math
    from matplotlib.patches import Polygon
    plane = cq.Face.makePlane(400, 400, basePnt=(0, 0, 0), dir=(1, 0, 0))
    z0 = p.floor + p.carrier_base
    parts = [(tank(p, t).val(), "#c9cdd8"),
             (carrier(t, p).val().moved(cq.Location(cq.Vector(0, 0, p.floor))), "#3f7fc4"),
             (t.build(cable_stub_l=4).val().moved(cq.Location(cq.Vector(0, 0, z0))), "#8a8c90")]
    fig, ax = plt.subplots(figsize=(7, 6.5), dpi=150)
    from parts.impedance_tank import water_z, ledge_z
    ri = p.inner_d / 2
    wz = water_z(t, p)
    ax.add_patch(Polygon([(-ri, p.floor), (ri, p.floor), (ri, wz), (-ri, wz)], color="#d8ecfa", zorder=0))
    for shape, col in parts:
        sec = shape.intersect(plane)
        for f in sec.Faces():
            for k, w in enumerate([f.outerWire()] + f.innerWires()):
                n = max(50, int(w.Length() / 0.3))
                pts = [(v.y, v.z) for v in w.positions(np.linspace(0, 1, n))]
                inner = k > 0
                ax.add_patch(Polygon(pts, closed=True, facecolor="white" if inner else col,
                                     edgecolor="k", lw=0.4, zorder=2 if inner else 1))
    focus = z0 + t.focus_z
    ax.plot(0, focus, "r+", ms=12, mew=2, zorder=5)
    lines = [(z0 + t.rim_z, "transducer rim"), (focus, f"geometric focus (R{t.radius_of_curvature:g})"),
             (wz, "fill groove / water level")]
    for z, label in lines:
        ax.axhline(z, color="0.5", lw=0.5, ls="--", zorder=3)
        ax.text(p.outer_d / 2 + 4, z, f"{label}  z = {z:.1f}", va="center", fontsize=7)
    lz = ledge_z(p)
    ax.text(p.outer_d / 2 + 4, lz, f"absorber ledge, {p.ledge_tilt_deg:g}° tilt\n(absorber TBD)",
            va="center", fontsize=7)
    ax.annotate("cable out over rim notch", (-ri, p.outer_h - p.notch_depth), (-ri - 5, p.outer_h + 8),
                fontsize=7, ha="right", arrowprops=dict(arrowstyle="->", lw=0.5))
    ax.annotate("printed carrier, keyed into floor ring\n(2 × M3 × 6 A4 to transducer, out of plane)",
                (-14, p.floor + 3), (-ri + 2, p.floor - 14), fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.5))
    ax.set_aspect("equal"); ax.set_xlim(-p.outer_d / 2 - 30, p.outer_d / 2 + 75)
    ax.set_ylim(-20, p.outer_h + 15)
    ax.set_xlabel("y (mm)"); ax.set_ylabel("z (mm)")
    ax.set_title(f"Impedance tank, mid-plane section, with {t.part_no}", fontsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    ok = main(sys.argv[1:] or list(VARIANTS))
    for ext in ("svg", "png"):
        section_figure(VARIANTS["TQ20-0820"], TankParams(), RENDERS / f"impedance_tank_section.{ext}")
    sys.exit(0 if ok else 1)
