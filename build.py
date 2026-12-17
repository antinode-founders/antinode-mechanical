"""Build one or more designs, the same way for every design.

    python build.py                         # every design
    python build.py impedance-tank          # one design (folder name)
    python build.py siansonic-tq20 --no-views
    python build.py --list

For each design, from its design.py:
  out/<part>.step, .stl       every part (bought-in ones for use in other CAD)
  out/<assembly>.step         assemblies, coloured by material
  out/report.md               checks and derived values
  views/<render>.png          shaded renders           (committed)
  views/<figure>.png, .svg    2D figures               (committed)
  drawings/<part>.svg         drawing sheet per made part (committed)

Exits 1 if any check fails.
"""
from __future__ import annotations

import argparse
import sys
import time

import cadquery as cq
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from antinode_cad import REPO, Build, designs, use  # noqa: E402


def build_design(name: str, views: bool, drawings: bool) -> bool:
    t0 = time.time()
    root = REPO / name
    b: Build = use(name).build()
    out = root / "out"; out.mkdir(exist_ok=True)

    for p in b.parts:  # bought-in parts are exported too, for use in other CAD
        cq.exporters.export(p.shape, str(out / f"{p.name}.step"))
        cq.exporters.export(p.shape, str(out / f"{p.name}.stl"), tolerance=0.02, angularTolerance=0.1)
    for a in b.assemblies:
        a.cq().export(str(out / f"{a.name}.step"))

    lines = [f"# {name}: build report", ""]
    if b.notes:
        lines += b.notes + [""]
    if b.checks:
        lines += ["| Subject | Check | Value | Minimum | |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| {c.subject} | {c.name} | {c.value:.1f} {c.unit} | {c.minimum:g} {c.unit} | "
                  f"{'OK' if c.ok else '**FAIL**'} |" for c in b.checks]
    (out / "report.md").write_text("\n".join(lines) + "\n")

    if views and (b.renders or b.figures):
        from antinode_cad.render import render
        vdir = root / "views"; vdir.mkdir(exist_ok=True)
        for r in b.renders:
            render(r, vdir / f"{r.name}.png")
        for f in b.figures:
            fig, ax = plt.subplots(figsize=f.size, dpi=150)
            f.draw(ax)
            fig.tight_layout()
            for ext in ("png", "svg"):
                fig.savefig(vdir / f"{f.name}.{ext}")
            plt.close(fig)
    if drawings and any(p.made for p in b.parts):
        from antinode_cad.drawing import sheet
        ddir = root / "drawings"; ddir.mkdir(exist_ok=True)
        for p in b.parts:
            if p.made:
                sheet(p, name, ddir / f"{p.name}.svg")

    failed = [c for c in b.checks if not c.ok]
    made = sum(p.made for p in b.parts)
    print(f"{name}: {len(b.parts)} parts ({made} made), {len(b.assemblies)} assemblies, "
          f"{len(b.checks) - len(failed)}/{len(b.checks)} checks pass ({time.time() - t0:.1f} s)")
    for c in failed:
        print(f"  FAIL {c.subject}: {c.name} = {c.value:.2f} < {c.minimum:g}")
    return not failed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build antinode mechanical designs.")
    ap.add_argument("designs", nargs="*", help="design folders (default: all)")
    ap.add_argument("--no-views", action="store_true", help="skip renders and figures")
    ap.add_argument("--no-drawings", action="store_true", help="skip drawing sheets")
    ap.add_argument("--list", action="store_true", help="list the designs and exit")
    a = ap.parse_args(argv)
    if a.list:
        print("\n".join(designs())); return 0
    names = [n.strip("/") for n in a.designs] or designs()
    unknown = [n for n in names if n not in designs()]
    if unknown:
        ap.error(f"not a design: {', '.join(unknown)} (have: {', '.join(designs())})")
    ok = all([build_design(n, not a.no_views, not a.no_drawings) for n in names])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
