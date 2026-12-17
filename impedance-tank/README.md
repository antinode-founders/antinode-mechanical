# Impedance tank

In house. Holds any Siansonic TQ20 ([`siansonic-tq20`](../siansonic-tq20/))
face-up on the floor of a water tank, so its electrical impedance can be
measured empty (air) and filled (water) for the matching network design.
Trial design file: TEQ-0006; design files REF-0091.

![Section](views/section.png)

| Cut-away | Carrier, underside |
|---|---|
| ![Cut-away](views/cutaway.png) | ![Carrier](views/carrier.png) |

Drawings: [`drawings/impedance_tank.svg`](drawings/impedance_tank.svg),
[`drawings/transducer_carrier.svg`](drawings/transducer_carrier.svg).

## Print

`python build.py impedance-tank` writes the STL files to `out/`.

| Part | Print | Notes |
| --- | --- | --- |
| `out/impedance_tank.stl` | PETG, 100 % infill or ≥ 5 perimeters, 0.2 mm layers, no supports | Ø126 × 116 mm; ≈ 1.1 L to the fill groove. Leak-test before use |
| `out/transducer_carrier.stl` | Same, base down | 2 × M3 × 6 socket head, A4 stainless, into the transducer's back face |

## Decisions

| Decision | Reason |
| --- | --- |
| Nothing through the tank wall | No leak path; transducer and gland are made to be immersed, the BNC stays outside |
| Carrier keyed into a floor ring | Centred, level and repeatable; key points the cable at the rim notch |
| Water 70 mm above the face | ≥ 0.8 R for every variant (Siansonic), focus well below the surface |
| 10° tilted ledge for an absorber disc (≤ Ø118 × 10 mm) | Echoes steered off the aperture, so standing waves don't ripple the impedance |
| Ø120 mm bore | ≥ 15 mm for the cable to bend up after the gland and tube |

## Checks

The build checks every transducer in `fits` and fails if any check fails
(`out/report.md`): water ≥ 0.8 R; ledge ≥ 10 mm above the focus; absorber
under water; rim notch above water; cable bend room; gland above the
carrier collar. All pass.

## Open items

| Item | Status |
| --- | --- |
| Absorber material | TBD |
| Measuring instrument and drive level | TBD |
| Use | Degassed water; brush bubbles off the concave face; record water temperature |
