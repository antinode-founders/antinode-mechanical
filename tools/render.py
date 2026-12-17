"""Shared rendering helpers for every design in this repository.

    sys.path.insert(0, str(REPO / "tools"))
    import render
"""
from __future__ import annotations

from pathlib import Path

import cadquery as cq
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import to_rgba  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

# antinode style tokens, as used across the repository's views
C = {
    "transducer": "#8B93A1", "steel": "#8B93A1", "printed": "#9B82F0", "printed_dark": "#4A2FA8",
    "printed_light": "#D0BCA8", "water": "#D6ECEB", "accent": "#1B8B87", "ink": "#141619",
}


def _cut_half(shape: cq.Shape, cut_x: float) -> cq.Shape:
    bb = shape.BoundingBox()
    return shape.cut(cq.Solid.makeBox(bb.xlen + 10, bb.ylen + 10, bb.zlen + 10,
                                      cq.Vector(cut_x, bb.ymin - 5, bb.zmin - 5)))


def shaded(parts, path: Path, title: str = "", elev=22, azim=-60, cut_x=None, tol=0.1):
    """Shaded 3D view. parts: [(cq.Shape, colour)]; cut_x gives a half section."""
    fig = plt.figure(figsize=(6, 6), dpi=150)
    ax = fig.add_subplot(projection="3d")
    light = np.array([0.4, -0.6, 0.7]); light /= np.linalg.norm(light)
    tris, cols, pts = [], [], []
    for shape, colour in parts:
        if cut_x is not None:
            shape = _cut_half(shape, cut_x)
        verts, faces = shape.tessellate(tol, 0.3)
        if not faces:
            continue
        v = np.array([(p.x, p.y, p.z) for p in verts]); t = v[np.array(faces)]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.45 + 0.55 * np.abs(n @ light)
        c = np.array(to_rgba(colour))[None].repeat(len(t), 0); c[:, :3] *= shade[:, None]
        tris.append(t); cols.append(c); pts.append(v)
    # one collection, so faces of different parts are depth-sorted together
    ax.add_collection3d(Poly3DCollection(np.vstack(tris), facecolors=np.vstack(cols), edgecolors="none"))
    v = np.vstack(pts); mid = (v.max(0) + v.min(0)) / 2; r = (v.max(0) - v.min(0)).max() / 2
    ax.set_xlim(mid[0] - r, mid[0] + r); ax.set_ylim(mid[1] - r, mid[1] + r); ax.set_zlim(mid[2] - r, mid[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off()
    ax.set_title(title, fontsize=10)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def section(ax, parts, x: float = 0.0):
    """Draw the section of each part in the plane x = const onto a 2D axis (y, z)."""
    plane = cq.Face.makePlane(1000, 1000, basePnt=(x, 0, 0), dir=(1, 0, 0))
    for shape, colour in parts:
        for f in shape.intersect(plane).Faces():
            for k, w in enumerate([f.outerWire()] + f.innerWires()):
                n = max(50, int(w.Length() / 0.3))
                yz = [(p.y, p.z) for p in w.positions(np.linspace(0, 1, n))]
                ax.add_patch(Polygon(yz, closed=True, facecolor="white" if k else colour,
                                     edgecolor=C["ink"], lw=0.4, zorder=2 if k else 1))
