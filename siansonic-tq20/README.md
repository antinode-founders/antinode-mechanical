# Siansonic TQ20 focused transducers

Bought-in. Outline model of the three TQ20 transducers, from Siansonic's
drawings, for every fixture that holds one. Trial design file:
CMP-0003, DES-0012; drawings REF-0088 to REF-0090.

![TQ20-0915](views/tq20-0915.png)

All three share the housing (`params/common.yaml`): 316L, Ø23 × 21 mm,
face recessed 1 mm, 2 × M3-6H on the back face 16 mm apart, radial cable
gland, 2 m cable to BNC. A variant (`params/tq20-*.yaml`) sets only:

| Part | f | Aperture Ø | R | Sag | Focus above rim | Min. liquid depth |
| --- | --- | --- | --- | --- | --- | --- |
| TQ20-0915 | 900 kHz | 18 | 15 | 3.00 | 11.0 | 12.0 |
| TQ20-0816 | 800 kHz | 19 | 16.4 | 3.03 | 12.4 | 13.1 |
| TQ20-0820 | 800 kHz | 19 | 20 | 2.40 | 16.6 | 16.0 |

mm. Sag `R − √(R² − a²)`, focus and minimum depth (0.8 R) are derived.
Limits: 35 W, liquid ≤ 40 °C, fully immersed when driven.

## Use in another design

```python
from antinode_cad import use
tq20 = use("siansonic-tq20")
t = tq20.load("tq20-0915")    # tq20.variants() lists them
t.build()                     # origin at the back face, +Z to the face, cable along -Y
t.focus_z, t.radial_envelope, t.min_liquid_depth
```

`python build.py siansonic-tq20` exports each variant to `out/` (STEP, STL).

## Open items

| Item | Model | Why unsure |
| --- | --- | --- |
| Cable-gland axis height | 13.9 mm from the back face | Datum unclear on the drawing |
| Gland, tube and cable sizes | Scaled from the drawing | Not dimensioned |
| M3 hole depth | 6 mm, Ø2.5 | Callout gives thread ↓6 over drill ↓4 |
| TQ20-0816 radius | R16.4 (drawing) | Data sheet and part number say 16 |
| Aperture | Ø18 / Ø19 (drawing) | Data sheet: 18.5 mm active diameter |
| Cable bend radius | TBD | Not given |
