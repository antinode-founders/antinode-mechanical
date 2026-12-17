# antinode-mechanical

Mechanical designs, one folder each. A design may use another (the
impedance tank uses the TQ20 transducer model).

| Folder | What | Source | Uses |
|---|---|---|---|
| [`siansonic-tq20/`](siansonic-tq20/) | Siansonic TQ20 focused transducers: one model, three variants | Bought in | — |
| [`impedance-tank/`](impedance-tank/) | Water tank holding a TQ20 for impedance measurement in air and water | In house | `siansonic-tq20` |

```bash
pip install -r requirements.txt
python siansonic-tq20/cad/build.py --views
python impedance-tank/cad/build.py --views
```

## Layout of a design

```
<design>/
  README.md        what it is, decisions, open items, views
  params/*.yaml    every dimension; TBD where unknown, with its source
  cad/<design>.py  the model: load parameters, derive, build, check
  cad/build.py     exports to out/ (STEP, STL, report), renders to views/
  views/           committed renders
  out/             build output, not committed
tools/             helpers shared by every design (rendering)
```

| Rule | Why |
|---|---|
| Parameters live in YAML, never in code | One place to change a value; each carries its source |
| A design used by others exposes `cad/<name>.py` with `load(variant)` | Others import it instead of copying its dimensions |
| Module names are unique across the repository | Designs import each other by adding `<design>/cad` to the path |
| Bought-in parts are designs too | Their outline, from the supplier's drawing, is shared by every fixture that holds them |
| `out/` is rebuilt, not committed | Exports always match the parameters |
