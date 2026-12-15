# Ulnar arm fixture

**Status:** detailed design, parametric model; first review. It builds and
passes its checks, but every build uses placeholder values for the
transducer bodies and the participant ranges, so **nothing is for
manufacture yet**. See [Open items](#6-open-items).

Holds a participant's forearm still, palm down, over a focused ultrasound
transducer that points up at the ulnar nerve. A water-filled glove squeezed
in a collar couples the two. This is the in-house arm jig and coupling
fixture of the ulnar nerve trial rig (`ulnar-nerve-trial-design`: CMP-0011,
CMP-0012, CMP-0021; DES-0005, DES-0013, DES-0023).

Concept sketches and the option comparison: [CONCEPT.md](CONCEPT.md).

## 1. Decisions

| # | Decision |
|---|---|
| D1 | Option B: transducer below the arm on a bought XYZ stage; forearm palm down |
| D2 | Tilt ±15° about the centre of the transducer face |
| D3 | Glove coupling, to be proved on a prototype at s = 3–14 mm |
| D4 | Replaces the Sonic Concepts cone (DES-0013) and the arm jig (DES-0023) |
| D5 | Same seat to take an imaging-probe adapter |
| D6 | Both arms; forearm sites only |
| D7 | CadQuery model, parameters in YAML, STEP/STL out |
| D8 | Aluminium base and posts, 3D-printed housing, seat, collars and cradles, silicone lip |
| D9 | Stage: Thorlabs L490/M lab jack (Z) with two XR25P/M crossed-roller stages (Y, X) on an XR25-B1/M plate. See [Stage](#stage) |

## 2. Requirements

| # | Requirement | Source | Met by |
|---|---|---|---|
| R1 | Forearm held against movement | Brief | Elbow cradle and hand rest, a strap on each |
| R2 | Short and tall participants | Brief | Towers slide along base slots and lock; cradle height ±15 mm |
| R3 | Transducer moves relative to the forearm, then locks | Brief | XYZ stage: micrometers and locks on X and Y, lab jack on Z (depth set by the ring) |
| R4 | Transducer held, room for the cable | Brief | Housing bore; cable bay behind the transducer; slotted rear cap with grommet; cable slot in the seat |
| R5 | Damping between transducer and housing | Brief | Two radial O-rings and a silicone washer; the transducer touches no rigid surface |
| R6 | Housing locks against the forearm holder | Brief | Ball in the seat cup, locked by a side thumbscrew; seat bolted to the stage; stage on the holder's base |
| R7 | Housing rotates to align the focus | Brief | Ball centred on the face: ±15° tilt, any direction (less at small s, see §4) |
| R8 | Coupling medium held in the lock | Brief | Glove palm in the collar, between face and skin |
| R9 | Air to the fingers; no gaps at transducer or skin | Brief | Face points up and holds its gel; the rounded forearm presses the glove's centre first; fingers leave through a notch in the rim and are clipped up beside the arm |
| R10 | Sets the transducer-to-skin distance for the focal depth | Brief | Collar rings in 1 mm steps of `s`; stage Z lifts the lip onto the skin |
| R11 | Parametric across transducers | Brief | One YAML file per transducer; every size derived |
| R12 | Connector kept dry | DES-0012 | Upper O-ring seals the bore; the cap and grommet close the bay; the seat has a drain and drip rim |
| R13 | Wrist, elbow and little finger free for electrodes | DES-0001, CMP-0029 | Supports are under the olecranon and the palm, so the wrist and the medial elbow stay clear; fingers overhang the hand rest |
| R14 | Quick withdrawal | DES-0005 | Lower stage Z (collar drops clear of the arm), or release the straps |
| R15 | Insulating; skin-safe contact parts | REQ-0014, REQ-0047 | Plastic housing, seat and collar; silicone lip; nitrile glove |

## 3. Design

![Assembly](views/tq20-0915-assembly.png)

| Section along the forearm | Stack tilted 10° (section) | Stack, exploded |
|---|---|---|
| ![Section](views/tq20-0915-section.png) | ![Tilted](views/tq20-0915-stack-tilted.png) | ![Exploded](views/tq20-0915-exploded.png) |

Views of the TQ20-0915 build with placeholder values; the forearm is a phantom.

```mermaid
graph TD
  B[Base plate] --> S[XYZ stage · bought]
  B --> TE[Elbow tower: post + cradle + strap]
  B --> TH[Hand tower: post + rest + strap]
  S --> SE[Seat: spherical cup, tilt lock, drip rim, cable slot]
  SE --> H[Housing: ball zone about the face centre]
  H --> T[Transducer on 2 O-rings + damper washer]
  H --> RC[Rear cap + grommet]
  SE --> C[Collar ring for s]
  C --> L[Silicone lip]
  C --> G[Glove: palm in the collar, fingers out of the notch]
```

### How the stack works

| Part | What it does |
|---|---|
| Housing | Holds the transducer face up, its face rim at the centre of a ball zone. The zone covers every latitude the seat touches at any tilt up to ±15°. The ball never rises above the face plane, so the skin only ever meets glove |
| O-rings and washer | Centre the transducer with a 0.5 mm gap all round, damp it, and seal the connector bay. The washer takes the load of the arm |
| Seat | Spherical cup (latitudes −40° to −30°) that carries the ball and the load. An M6 thumbscrew with a nylon tip presses the ball at −35° to lock the tilt. Inside, it clears the swinging housing; outside, it has a drip rim, a drain and a cable slot |
| Collar ring | Sits on the seat on a spigot. Its lip top is `s` above the face, and each ring is engraved with its `s`. It has a glove bore above the face, and a notch for the glove fingers |
| Stage | X 25, Y 25 mm micrometer stages, Z 57.3 mm lab jack. X and Y align the beam on the nerve; Z lifts the lip onto the skin and squeezes the glove |
| Towers | Elbow cradle with an end wall for the olecranon, and a flat hand rest. Each slides along two base slots on M8 knob bolts. Strap slots are in each cradle |

### Stage

![Assembly](views/tq20-0915-assembly.png)

| Axis | Part | Travel | Load | Lock | Price (USD list) |
|---|---|---|---|---|---|
| Z | L490/M lab jack, dual pantograph, lead screw | 57.3 mm (54.7–112.0 high) | 34 kg | Lead screw (holds by friction, unverified) | 760.11 |
| Y | XR25P/M crossed-roller stage | 25 mm, micrometer 0.5 mm/rev | 81.9 kg flat-mounted | Locking screw | 537.86 |
| X | XR25P/M, crossed on Y | 25 mm | as Y | Locking screw | 537.86 |
| — | XR25-B1/M base plate (jack to Y stage) | — | — | — | 41.05 |
| | | | | **Total** | **≈ 1,877** |

Source: Thorlabs product pages, drawings and STEP models, accessed
2026-12-15. Heights are from the STEP models.

| Rejected | Why |
|---|---|
| XR50P/M for X (50 mm) | Its micrometer sweeps about ±95 mm and hits the tower posts. Coarse X comes from sliding the towers; the nerve runs along X |
| L200/M jack | 26.5 mm travel is too little to drop the lip clear of the arm and still cover all rings |
| LJ750/M jack | 25.4 mm travel, as above |
| Small dovetail or rack-and-pinion XYZ stages | Rated about 1–2 kg; too little margin if the participant leans on the collar |
| Thorlabs PT3 | Discontinued |

The arm rests on the towers; the collar carries only the glove squeeze. A
design load of 100 N on the collar is proposed (unverified). It is within
the jack's 34 kg and the XR25's 81.9 kg rating for a flat-mounted stage
(the 4.0 kg "vertical" rating applies to a stage mounted on its side,
travelling vertically: Thorlabs' footnote not captured, to confirm).

### Set-up

```mermaid
flowchart LR
  A[Fit transducer, cap, housing in seat] --> B[Forearm palm down; slide towers; strap]
  B --> C[Image: nerve X/Y, depth d, angle]
  C --> D[Pick the ring for d; fit ring + lip]
  D --> E[Stage Z down; gel on the face; degassed glove in collar, fingers out of the notch]
  E --> F[Stage X/Y; set tilt; lock]
  F --> G[Z up until the lip meets the skin; clip fingers up; check no air; reflected power]
```

## 4. Choosing the ring

The focus sits at the nerve when `s = f − d · c_tissue / c_water`. Here `f`
is the distance from the face rim to the geometric focus (radius of
curvature minus the depth of the bowl), and `d` is the nerve depth measured
by imaging. The model makes a ring for each whole millimetre from the
minimum `s` (lip + shelf = 3 mm) up to the depth limit.

| Transducer | `f` from rim | Rings | Nerve depth reached |
|---|---|---|---|
| TQ20-0915 | 11.8 mm | s = 3–8 | 3.7–8.5 mm |
| TQ20-0816 | 13.1 mm | s = 3–9 | 3.9–9.7 mm |
| TQ20-0820 | 17.7 mm | s = 3–14 | 3.6–14.2 mm |
| UT1033 | TBD | not built | — |

A deeper nerve needs a longer focal distance, so it decides which transducer
is used. Tilt is limited at small `s`: the rim of the housing rises
`r · sin θ` as it tilts. At s = 3, 4 and 5 mm the limit is about ±7°, ±10°
and ±14°; from 6 mm the full ±15° is available. Full tables for each
transducer are in [`reports/`](reports/).

## 5. Parametric model

```bash
pip install -r requirements.txt          # CadQuery 2.8, PyYAML
python cad/build.py                      # every transducer that can be built
python cad/build.py tq20-0915 --views    # also render views/ (needs libOSMesa without a display)
```

| Path | Holds |
|---|---|
| `params/fixture.yaml` | Fixture parameters: tilt, O-ring gland, seat, collar, stage, towers, participant ranges |
| `params/transducers/*.yaml` | One file per transducer, with its source |
| `params/placeholders.yaml` | Trial stand-ins for TBD values; every use is listed in the build report |
| `cad/params.py` | Derives every dimension and runs the checks |
| `cad/parts.py` | Part geometry |
| `cad/build.py` | STEP assembly, STL of every made part, report; `--views` renders |
| `reports/*.md` | Derived values, checks and ring tables for each transducer |
| `views/` | Renders |
| `out/` | Build output (not committed) |

To add a transducer, copy a YAML file into `params/transducers/` and fill it
in. Values still unknown stay `TBD`. A TBD with no placeholder (the
acoustic ones) stops the build for that transducer.

### Checks run on every build

O-ring gland deeper than the gap · damper ledge wide enough · wall for the
cap inserts · ball never above the face plane · seat band inside the ball
zone at full tilt · lock screw on the ball · at least one ring · shortest
forearm fits between the supports. Depth coverage is reported, not checked.

### Parts

| Made | Qty | Material (proposal) |
|---|---|---|
| Housing | 1 per transducer | PETG or SLA resin (watertight bore) |
| Rear cap | 1 per transducer | PETG |
| Seat | 1 | PETG |
| Collar rings | 1 set per transducer | PETG |
| Lip | 1 per ring height | Silicone, skin-safe (cast in a printed mould) |
| Elbow cradle, hand rest | 1 each | PETG with foam pad and wipe-clean cover |
| Base plate | 1 | Aluminium, 12 mm, two slot pairs |
| Tower posts and feet | 2 | 40 × 40 aluminium extrusion, aluminium plate |

| Bought | Qty | Note |
|---|---|---|
| Thorlabs L490/M lab jack | 1 | Z |
| Thorlabs XR25P/M stage | 2 | Y and X, crossed |
| Thorlabs XR25-B1/M base plate | 1 | Y stage to jack |
| M6 cap screws | 4 + 4 | Base plate to jack; seat to X stage (holes at ±25 mm) |
| O-ring, cs 2.0 mm | 2 per transducer | ID from the report; silicone, 50–70 Shore A |
| Silicone washer, 2 mm | 1 per transducer | |
| M6 thumbscrew, nylon tip, + M6 heat-set insert | 1 | Tilt lock |
| M3 heat-set inserts + screws | 3 per transducer | Rear cap |
| Cable grommet | 1 per transducer | Size from the cable |
| M8 knob bolts + T-nuts | 4 | Towers |
| Hook-and-loop straps, 50 mm | 2 | |
| Nitrile gloves (latex-free) | per session | |

## 6. Open items

| # | Item | Blocks |
|---|---|---|
| O1 | Drawings of each transducer: body Ø and length, rear connector or boot, cable Ø and bend radius | Housing, cap, seat height |
| O2 | UT1033 aperture and radius of curvature | UT1033 build |
| O3 | Stage, on the bench: the jack holds height under the squeeze; the XR25 stages run smoothly with the collar loaded; lateral stiffness of the stack; micrometer graduations; stacked height (±3 mm from the STEP models) | Final tower heights; whether Z needs a clamp |
| O4 | Participant forearm length range (5th %ile female to 95th %ile male, from an anthropometric survey) | Base slot lengths |
| O5 | Nerve depth range at the forearm sites | Ring sets; which transducer |
| O6 | Imaging probe. A probe fitted from below must fit Ø 34 × 91 mm below its face to tilt in this seat (placeholder build); most hand-held probes are larger. Alternatives: an adapter with no tilt and a seat with an open side, or imaging from below before the seat is fitted | Adapter design (D5) |
| O7 | Speeds of sound (1482 and 1540 m/s) need a cited source | Ring tables |
| O8 | O-ring groove width (1.4 × cs) to check against ISO 3601-2 or the supplier | Housing |
| O9 | Glove prototype at s = 3–14 mm: air clearing, squeeze, fingers through the notch | D3 |
| O10 | Trial design file: replace DES-0013 and DES-0023, and update CMP-0012, DES-0005 and IFC-0005 | Traceability (not done: that repository is context only here) |

**Unverified values used:** speeds of sound (O7), the O-ring groove rule
(O8), the 100 N collar load and the stage items in O3, and every value in `params/placeholders.yaml`.
