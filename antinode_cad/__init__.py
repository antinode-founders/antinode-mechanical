"""Shared tooling for every design in antinode-mechanical.

A design is a folder at the repository root holding a `design.py` that
defines

    def build() -> Build

returning its parts, assemblies, checks, renders and figures. `build.py`
at the root turns that into exports, a report, renders and drawings, the
same way for every design. A design uses another with `use()`:

    from antinode_cad import use
    tq20 = use("siansonic-tq20")
"""
from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Callable

import cadquery as cq
import yaml

REPO = Path(__file__).resolve().parents[1]
STYLE = REPO / "style"


# ---- loading ------------------------------------------------------------
def designs() -> list[str]:
    return sorted(p.parent.name for p in REPO.glob("*/design.py"))


@lru_cache(maxsize=None)
def use(design: str):
    """Import another design's design.py as a module."""
    path = REPO / design / "design.py"
    if not path.exists():
        raise ValueError(f"no design '{design}' (expected {path.relative_to(REPO)})")
    name = "antinode_designs." + design.replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def read_yaml(path: Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f) or {}


def params(design_file: str, name: str) -> dict:
    """Read <design>/params/<name>.yaml, given the design's __file__."""
    return read_yaml(Path(design_file).resolve().parent / "params" / f"{name}.yaml")


@lru_cache(maxsize=None)
def style(name: str) -> dict:
    return read_yaml(STYLE / f"{name}.yaml")


def material(name: str) -> dict:
    m = style("materials")
    if name not in m:
        raise KeyError(f"material '{name}' is not in style/materials.yaml")
    return m[name]


# ---- what a design returns -----------------------------------------------
@dataclass
class Part:
    """A solid that is made or bought. Every part is exported; made parts are drawn."""
    name: str
    shape: cq.Workplane | cq.Shape
    material: str
    made: bool = True               # made here: gets a drawing sheet
    process: str = ""               # e.g. "FDM print, PETG" — goes on the drawing
    drawing_sheet: str = "A4"

    @property
    def solid(self) -> cq.Shape:
        return self.shape.val() if isinstance(self.shape, cq.Workplane) else self.shape

    def at(self, x=0.0, y=0.0, z=0.0) -> "Placed":
        return Placed(self, cq.Location(cq.Vector(x, y, z)))


@dataclass
class Placed:
    part: Part
    loc: cq.Location = field(default_factory=cq.Location)

    @property
    def solid(self) -> cq.Shape:
        return self.part.solid.moved(self.loc)


@dataclass
class Assembly:
    name: str
    items: list[Placed]

    def cq(self) -> cq.Assembly:
        a = cq.Assembly(name=self.name)
        for i, p in enumerate(self.items):
            m = material(p.part.material)
            a.add(p.part.solid, name=f"{p.part.name}_{i}", loc=p.loc,
                  color=_colour(m))
        return a


def _colour(m: dict) -> cq.Color:
    h = m["colour"].lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return cq.Color(r, g, b, m.get("opacity", 1.0))


@dataclass
class Check:
    subject: str
    name: str
    value: float
    minimum: float
    unit: str = "mm"

    @property
    def ok(self) -> bool:
        return self.value >= self.minimum


@dataclass
class Render:
    """A shaded VTK render, written to <design>/views/<name>.png."""
    name: str
    items: list[Placed] | Assembly
    camera: str = "iso"             # a preset in style/render.yaml
    section_x: float | None = None  # cut away x > section_x
    zoom: float = 1.0


@dataclass
class Figure:
    """A 2D figure drawn by the design, e.g. an annotated section.
    draw(ax) gets a matplotlib axis; written to views/<name>.png and .svg."""
    name: str
    draw: Callable
    size: tuple[float, float] = (7.0, 6.5)


@dataclass
class Build:
    parts: list[Part] = field(default_factory=list)
    assemblies: list[Assembly] = field(default_factory=list)
    checks: list[Check] = field(default_factory=list)
    renders: list[Render] = field(default_factory=list)
    figures: list[Figure] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)   # derived values for the report
