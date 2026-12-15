# Ulnar arm fixture — concept stage (record)

The concept sketches and the comparison that led to option B. Kept as the
record of the decision; the current design is in [README.md](README.md).
Decisions taken on review are listed there.

## 2. Concept A — transducer above the arm

| Side elevation | Section at the gantry |
|---|---|
| ![Side elevation](sketches/1-side-elevation.svg) | ![Section across the forearm](sketches/2-end-section.svg) |

![Transducer housing section](sketches/3-housing-section.svg)

```mermaid
graph TD
  F[Ulnar arm fixture] --> H[Forearm holder]
  F --> T[Transducer housing]
  H --> B[Base plate + rail]
  H --> E[Elbow cup · slides X]
  H --> TR[Padded trough + 2 straps]
  H --> W[Hand rest · slides X]
  H --> G[Gantry · X / Y / Z]
  G --> C[Coupling collar · holds glove]
  T --> S[Threaded sleeve · sets s]
  T --> BL[Ball · tilt θ]
  T --> OR[O-rings + axial damper]
  T --> RC[Rear cap · cable gland]
  BL -. locks into .-> C
```

### How each requirement is met

| Req | Feature |
|---|---|
| R1 | Supine forearm in a padded trough; two hook-and-loop straps either side of the gantry |
| R2 | Elbow cup and hand rest slide along the rail and lock; trough pads swapped for girth |
| R3 | Gantry slides along the forearm (X), across it (Y), and lowers the collar (Z); each axis has a clamp |
| R4 | Cable bay behind the transducer, length `L_c` ≥ connector + cable bend; cable leaves through a gland in the rear cap |
| R5 | Two radial O-rings centre the transducer; an elastomer ring behind it takes the face load. No rigid contact |
| R6 | Housing's ball sits in a seat on the collar; a clamp ring locks it. Collar is fixed to the gantry |
| R7 | Ball tilts ±θ about the centre of the transducer face, so the focus sweeps sideways by about `f·sin θ` |
| R8, R9 | Glove palm sits in the collar between transducer and skin. Its fingers leave through a slot and rise above the beam, so air collects there. A gel-filled front well fills the concave face first |
| R10 | Collar's silicone lip rests on the skin, so it is the reference. The sleeve's fine thread then sets the face-to-skin distance `s`, read from index marks |
| R11 | Every size comes from parameters; one parameter file per transducer |
| R12 | O-rings also seal the bore, so water cannot reach the connector |
| R13 | Straps and supports sit clear of the wrist crease, elbow and hand |
| R14 | Release the clamp ring and lift the housing out; the collar stays put |
| R15 | Housing, sleeve and collar printed in plastic; silicone lip; nitrile glove (latex-free) |

### Set-up sequence

```mermaid
flowchart LR
  A[Adjust elbow cup and hand rest] --> B[Strap forearm]
  B --> C[Find nerve with imaging; measure depth d]
  C --> D[Move gantry X/Y; lower collar on skin; lock]
  D --> E[Gel in front well; fill glove degassed; seat in collar]
  E --> F[Set s from f and d; seat housing; tilt θ; lock]
  F --> G[Check: no air in beam; reflected power]
```

## 3. Alternative arrangements

![Arrangement options](sketches/4-options.svg)

![Transducer below the arm, section](sketches/5-bottom-section.svg)

| | A · Above, gantry | B · Below, transducer on stage | C · Below, arm on sled | D · Forearm cuff |
|---|---|---|---|---|
| Structure to build | Most: portal and 3 axes | Table with window; small X/Y/Z stage below (can be bought) | Sled carrying the arm on X/Y slides; turret with Z + θ only | Least: cuff and plain rest |
| Forearm posture | Palm up | Palm down | Palm down | Either |
| Concave face | Points down: needs a gel well | Points up: holds its own gel ✓ | Points up ✓ | Sideways: needs a gel well |
| Air in the glove | Rises to the transducer: fingers routed up | Rises to the skin: convex arm pushes it out; fingers clipped up beside the arm | As B | Fingers routed up |
| Connector dry | Easy: water runs away from it | Water runs towards it: seal + drip skirt | As B | Easy |
| Contact pressure | Set by the thread | Arm weight + strap; thread sets `s` | As B | Cuff tightness; varies |
| Coupling visible during set-up | Yes | No, under the arm | No | Partly |
| Arm moves during alignment | No | No ✓ | Yes, on the sled | — |
| Tolerates small arm movement | No | No | No | Yes ✓ |
| Imaging probe in same collar | Easy | Probe held upside down | As B | Hard |
| Main risk | Bulk; air at the face | Leak onto the connector; can't see the glove | Moving the participant's arm | Cuff pressure on the nerve; cable drags it |

Not drawn: a small open water bath under the arm instead of the glove. It
keeps air off the transducer easily but wets the arm next to the
stimulating electrodes, so I set it aside.

**Proposal:** B. It drops the gantry, a bought manual X/Y stage gives the
travel, the participant's arm stays still while the transducer is aligned,
and the upward-facing concave face holds its own gel. The housing in sketch 3
carries over, turned upside down, with a drip skirt added.

## 4. Parameters

| Group | Parameter | Value |
|---|---|---|
| Transducer | Outer diameter `D_t`, body length `L_t` | TBD — not in the TQ20 data sheet |
| | Focal distance `f` | 15, 16, 20 mm (TQ20-0915, -0816, -0820); UT1033 TBD |
| | Aperture; face depth (sag) | 18.5 mm; ≈ 3.2 mm for the 15 mm focus (derived from the data sheet's radius of curvature) |
| | Connector length + cable bend radius (sets `L_c`) | TBD |
| Participant | Forearm length range | TBD — 5th %ile female to 95th %ile male from an anthropometric survey |
| | Forearm girth range | TBD — same source |
| | Ulnar nerve depth `d` | TBD — measured by imaging each session |
| Fixture | Standoff `s` range | 0 to `f` (from `s ≈ f − d·c_t/c_w`) |
| | Tilt range θ | TBD — ±15° proposed |
| | X, Y, Z travel | TBD — from the participant ranges |
| | O-ring size and squeeze | TBD — from `D_t` |
| | Collar inside size | TBD — from the glove's palm when squeezed |

Unverified: the 3.2 mm sag and the ±15° tilt are my numbers, not from a source.

## 5. Points to settle before detailed design

| # | Question | Proposal |
|---|---|---|
| Q1 | Which rotation? (a) tilt about the face centre — moves the focus sideways; (b) tilt about the focus — changes the beam angle without moving the focus, e.g. to clear bone (REQ-0015); (c) spin about the axis | (a), ±15° |
| Q2 | The TQ20 focus is only 15–20 mm, so the water path `s` is only a few millimetres and a nerve deeper than `f` cannot be reached. Is a glove workable that thin, or is a custom bag/membrane better? | Prototype the glove at s = 3–10 mm |
| Q3 | DES-0013 gives a 45 mm geometric focus and a Sonic Concepts cone. Does this fixture replace that cone and the arm jig (DES-0013, DES-0023)? | Yes, replace both |
| Q4 | Should the imaging probe lock into the same collar, so the target is found and then the probe swapped for the therapy transducer? | Yes, a probe adapter |
| Q5 | Left arm, right arm or both? Forearm site only, or the cubital tunnel too (elbow posture differs)? | Both arms, forearm only |
| Q6 | Drawings for each transducer (outer diameter, length, connector) — TQ20 and UT1033 | Needed for detail design |
| Q7 | CAD tool | CadQuery (Python), parameters in YAML, STEP/STL out |
| Q8 | Manufacture | Aluminium extrusion frame, 3D-printed housing and collar, silicone lip |
| Q9 | Arrangement: A, B, C or D? Below-arm options need the forearm palm down | B |
