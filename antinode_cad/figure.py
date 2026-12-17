"""Helpers for 2D figures (matplotlib), styled from style/."""
from __future__ import annotations

import cadquery as cq
import numpy as np
from matplotlib.patches import Polygon

from . import Placed, material, style


def section(ax, items: list[Placed], x: float = 0.0, hatch: bool = False):
    """Fill the section of each item in the plane x = const on axes (y, z)."""
    ink = style("drawing")["line"]["visible"]["colour"]
    plane = cq.Face.makePlane(2000, 2000, basePnt=(x, 0, 0), dir=(1, 0, 0))
    for p in items:
        m = material(p.part.material)
        for f in p.solid.intersect(plane).Faces():
            for k, w in enumerate([f.outerWire()] + f.innerWires()):
                n = max(50, int(w.Length() / 0.3))
                yz = [(q.y, q.z) for q in w.positions(np.linspace(0, 1, n))]
                ax.add_patch(Polygon(yz, closed=True, facecolor="white" if k else m["colour"],
                                     hatch=None if k or not hatch else m.get("hatch") or None,
                                     edgecolor=ink, lw=0.4, zorder=2 if k else 1))


def water(ax, y0, y1, z0, z1):
    m = material("water")
    ax.add_patch(Polygon([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], facecolor=m["colour"],
                         alpha=m["opacity"], edgecolor="none", zorder=0))


def tidy(ax, title: str):
    ax.set_aspect("equal"); ax.set_xlabel("y (mm)"); ax.set_ylabel("z (mm)")
    ax.set_title(title, fontsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
