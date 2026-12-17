"""Build the Siansonic TQ20 models.

    python siansonic-tq20/cad/build.py            # every variant
    python siansonic-tq20/cad/build.py tq20-0915 --views

Writes out/<variant>.step and .stl; --views renders views/<variant>.png
and prints the derived table for the README.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools"))

import cadquery as cq  # noqa: E402

import render  # noqa: E402
import tq20  # noqa: E402

ROOT = HERE.parent


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("variants", nargs="*", default=tq20.variants())
    ap.add_argument("--views", action="store_true")
    a = ap.parse_args(argv)
    out = ROOT / "out"; out.mkdir(exist_ok=True)
    print("| Part | f | Aperture Ø | R | Sag | Focus above rim | Min. liquid depth |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for n in a.variants:
        t = tq20.load(n)
        solid = t.build(cable_stub=30)
        cq.exporters.export(solid, str(out / f"{n}.step"))
        cq.exporters.export(solid, str(out / f"{n}.stl"))
        if a.views:
            render.shaded([(solid.val(), render.C["transducer"])], ROOT / "views" / f"{n}.png",
                          f"{t.name}  ·  {t.frequency_mhz * 1000:.0f} kHz  ·  Ø{t.aperture:g}  R{t.radius_of_curvature:g}",
                          elev=35, azim=-50)
        print(f"| {t.name} | {t.frequency_mhz * 1000:.0f} kHz | {t.aperture:g} | {t.radius_of_curvature:g} | "
              f"{t.sag:.2f} | {t.focus_above_rim:.1f} | {t.min_liquid_depth:.1f} |")


if __name__ == "__main__":
    main()
