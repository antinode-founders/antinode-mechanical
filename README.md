# antinode-mechanical

Mechanical designs, one folder each, built the same way by one script.
A design may use another (the impedance tank uses the TQ20 transducer).

| Folder | What | Source | Uses |
|---|---|---|---|
| [`siansonic-tq20/`](siansonic-tq20/) | Siansonic TQ20 focused transducers: one model, three variants | Bought in | — |
| [`impedance-tank/`](impedance-tank/) | Water tank holding a TQ20 for impedance measurement in air and water | In house | `siansonic-tq20` |

## Build

```bash
pip install -e .                    # dependencies from pyproject.toml
python build.py                     # every design
python build.py impedance-tank      # one design, by folder name
python build.py --list              # the designs
python build.py impedance-tank --no-views --no-drawings
```

Renders need OpenGL: any desktop, or `apt install libegl1` on a headless
Linux machine. Exits 1 if any design check fails.

| Output | Where | In git |
|---|---|---|
| STEP and STL of every part; STEP of each assembly, coloured | `<design>/out/` | No: rebuilt |
| Build report: checks and derived values | `<design>/out/report.md` | No |
| Shaded renders (VTK) and 2D figures | `<design>/views/` | Yes |
| Drawing sheet for each part made here | `<design>/drawings/` | Yes |

## Layout

```
pyproject.toml        dependencies, pinned CadQuery
build.py              the one build script
antinode_cad/         shared code: design contract, renderer, drawing sheets, figure helpers
style/                shared look: materials.yaml, render.yaml, drawing.yaml
<design>/
  design.py           build() -> Build: parts, assemblies, checks, renders, figures
  params/*.yaml       every dimension, with its source; TBD where unknown
  README.md · views/ · drawings/
```

| Rule | Why |
|---|---|
| Dimensions live in `params/*.yaml`, never in code | One place to change a value, with its source beside it |
| A design returns a `Build`; `build.py` does all exporting, rendering and drawing | Every design comes out the same way |
| Parts name a material from `style/materials.yaml`, never a colour | One look across renders, sections and drawings; brand tokens in one place |
| A design uses another with `antinode_cad.use("<folder>")` | Shared parts are modelled once |
| Bought-in parts are designs too (`made=False`) | Exported for other CAD, not drawn |

## Drawings

`antinode_cad/drawing.py` makes a true-scale sheet per made part: front,
top and right views (third-angle, hidden lines), an iso view, overall
dimensions and a title block with the git revision. Detail dimensions,
tolerances and section views are not generated yet; the parameters and
the design's README carry them until a part is sent out for manufacture.
