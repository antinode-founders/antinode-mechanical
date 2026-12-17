"""Drawing sheets: true-scale orthographic views (third-angle projection)
with hidden lines, overall dimensions and a title block, made with
OpenCascade's hidden-line removal (the same engine as CadQuery's SVG
export). Styled by style/drawing.yaml.

Detail dimensions, tolerances and section hatching are not generated;
add them to the design's parameters until the drawings need them.
"""
from __future__ import annotations

import datetime
import math
import subprocess
from pathlib import Path

import cadquery as cq
from cadquery.occ_impl.exporters.svg import getPaths
from OCP.BRepLib import BRepLib
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape

from . import REPO, Part, material, style

# (view direction towards the viewer, screen-right); screen-up = dir × right
VIEWS = {
    "front": ((0, -1, 0), (1, 0, 0)),
    "top": ((0, 0, 1), (1, 0, 0)),
    "right": ((1, 0, 0), (0, 1, 0)),
    "iso": ((1, -1, 1), (1, 1, 0)),
}


def _project(shape: cq.Shape, view: str):
    d, x = VIEWS[view]
    hlr = HLRBRep_Algo(); hlr.Add(shape.wrapped)
    hlr.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*d), gp_Dir(*x))))
    hlr.Update(); hlr.Hide()
    h = HLRBRep_HLRToShape(hlr)
    vis = [s for s in (h.VCompound(), h.Rg1LineVCompound(), h.OutLineVCompound()) if not s.IsNull()]
    hid = [s for s in (h.HCompound(), h.OutLineHCompound()) if not s.IsNull()]
    for s in vis + hid:
        BRepLib.BuildCurves3d_s(s, 1e-6)
    vis, hid = [cq.Shape(s) for s in vis], [cq.Shape(s) for s in hid]
    hidden_paths, visible_paths = getPaths(vis, hid)
    bb = cq.Compound.makeCompound(vis + hid).BoundingBox()
    return visible_paths, hidden_paths, (bb.xmin, bb.xmax, bb.ymin, bb.ymax)


def _revision() -> str:
    try:
        rev = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain"],
                               capture_output=True, text=True).stdout.strip()
        return rev + ("+" if dirty else "")
    except Exception:
        return "uncommitted"


def _fmt(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def sheet(part: Part, design: str, path: Path) -> None:
    st = style("drawing")
    W, H = st["sheets"][part.drawing_sheet]
    m, gap = st["margin"], st["gap"]
    tbw, tbh = st["title_block"]
    L = st["line"]
    proj = {v: _project(part.solid, v) for v in VIEWS}
    size = {v: (b[1] - b[0], b[3] - b[2]) for v, (_, _, b) in proj.items()}

    # orthographic views: largest standard scale that fits 70 % of the width
    avail_w, avail_h = W - 2 * m - 2 * gap, H - 2 * m - tbh - 3 * gap
    scale = next((k for k in st["scales"]
                  if (size["front"][0] + size["right"][0]) * k + gap <= 0.7 * avail_w
                  and (size["top"][1] + size["front"][1]) * k + gap <= avail_h), st["scales"][-1])
    fw, fh = size["front"][0] * scale, size["front"][1] * scale
    rw = size["right"][0] * scale
    x0 = m + gap
    y_front_bottom = H - m - tbh - 2 * gap
    cells = {
        "front": (x0 + fw / 2, y_front_bottom - fh / 2),
        "top": (x0 + fw / 2, y_front_bottom - fh - gap - size["top"][1] * scale / 2),
        "right": (x0 + fw + gap + rw / 2, y_front_bottom - fh / 2),
    }
    # iso view: in the space right of the orthographic views, not to scale
    iso_l, iso_r = x0 + fw + gap + rw + 2 * gap, W - m - gap
    iso_t, iso_b = m + gap, H - m - tbh - 2 * gap
    iso_k = min(scale, (iso_r - iso_l) / size["iso"][0], (iso_b - iso_t) / size["iso"][1])
    cells["iso"] = ((iso_l + iso_r) / 2, (iso_t + iso_b) / 2)
    view_scale = {v: (iso_k if v == "iso" else scale) for v in VIEWS}

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" '
           f'font-family="{st["font"]}">',
           '<rect width="100%" height="100%" fill="white"/>',
           f'<rect x="{m}" y="{m}" width="{W - 2 * m}" height="{H - 2 * m}" fill="none" '
           f'stroke="{L["frame"]["colour"]}" stroke-width="{L["frame"]["width"]}"/>']

    def line_style(k):
        s = L[k]
        dash = f' stroke-dasharray="{s["dash"]}"' if "dash" in s else ""
        return (f'fill="none" stroke="{s["colour"]}" stroke-width="{s["width"]}"{dash} '
                f'vector-effect="non-scaling-stroke" stroke-linecap="round"')

    for v, (vis, hid, b) in proj.items():
        cx, cy = cells[v]
        bx, by = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
        k = view_scale[v]
        out.append(f'<g transform="translate({cx:.3f},{cy:.3f}) scale({k},{-k}) '
                   f'translate({-bx:.3f},{-by:.3f})">')
        if v != "iso":
            out += [f'<path d="{p}" {line_style("hidden")}/>' for p in hid]
        out += [f'<path d="{p}" {line_style("visible")}/>' for p in vis]
        out.append("</g>")
        h = size[v][1] * k
        label = v.upper() + (" (not to scale)" if v == "iso" and k != scale else "")
        out.append(f'<text x="{cx:.1f}" y="{cy + h / 2 + 9:.1f}" font-size="3" text-anchor="middle" '
                   f'fill="#565D6B">{label}</text>')

    # overall dimensions on the front and right views
    def dim(x1, y1, x2, y2, text, off):
        hor = abs(y1 - y2) < 1e-6
        dx, dy = (0, off) if hor else (off, 0)
        a, b = (x1 + dx, y1 + dy), (x2 + dx, y2 + dy)
        s = 'stroke="#141619" stroke-width="0.18"'
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{a[0]:.2f}" y2="{a[1]:.2f}" {s}/>')
        out.append(f'<line x1="{x2:.2f}" y1="{y2:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" {s}/>')
        out.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" {s} '
                   f'marker-start="url(#arr)" marker-end="url(#arr)"/>')
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        rot = "" if hor else f' transform="rotate(-90 {mx - 1.2:.2f} {my:.2f})"'
        out.append(f'<text x="{mx - (0 if hor else 1.2):.2f}" y="{my - (1.2 if hor else 0):.2f}" font-size="3" '
                   f'text-anchor="middle" font-family="{st["font_data"]}"{rot}>{text}</text>')

    out.insert(1, '<defs><marker id="arr" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="4" '
                  'markerHeight="4" orient="auto-start-reverse"><path d="M0,1 L10,5 L0,9z" '
                  'fill="#141619"/></marker></defs>')
    cx, cy = cells["front"]
    dim(cx - fw / 2, cy + fh / 2, cx + fw / 2, cy + fh / 2, _fmt(size["front"][0]), 6)
    dim(cx - fw / 2, cy - fh / 2, cx - fw / 2, cy + fh / 2, _fmt(size["front"][1]), -6)
    rx, ry = cells["right"]; rh = size["right"][1] * scale
    dim(rx - rw / 2, ry + rh / 2, rx + rw / 2, ry + rh / 2, _fmt(size["right"][0]), 6)

    # title block
    tx, ty = W - m - tbw, H - m - tbh
    mat = material(part.material).get("name", part.material)
    rows = [
        (st["company"], f"{design} / {part.name}"),
        ("Material", mat + (f" — {part.process}" if part.process else "")),
        ("Scale", f"{_fmt(scale) + ':1' if scale >= 1 else '1:' + _fmt(1 / scale)}   "
                  f"·   {part.drawing_sheet}   ·   mm   ·   third-angle projection"),
        ("Revision", f"{_revision()}   ·   {datetime.date.today().isoformat()}   ·   DRAFT, generated"),
    ]
    out.append(f'<rect x="{tx}" y="{ty}" width="{tbw}" height="{tbh}" fill="none" stroke="#141619" '
               'stroke-width="0.35"/>')
    for i, (k, v) in enumerate(rows):
        y = ty + 6 + i * 6.5
        weight = ' font-weight="600"' if i == 0 else ""
        out.append(f'<text x="{tx + 3}" y="{y}" font-size="2.6" fill="#565D6B">{k}</text>')
        out.append(f'<text x="{tx + 28}" y="{y}" font-size="3.2"{weight}>{v}</text>')
    out.append("</svg>")
    path.write_text("\n".join(out))
