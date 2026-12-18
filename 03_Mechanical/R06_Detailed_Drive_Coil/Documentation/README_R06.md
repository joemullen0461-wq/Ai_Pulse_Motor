# R06 — detailed drive electromagnet

Prototype 3D design derived from the R05 conformal direct-wound study (option B).
This revision details one drive module and its repetition at eight poles. It is
not a replacement for the R03 generator coils or a released complete motor.

## Nominal geometry and electrical estimate

| Parameter | R06 |
|---|---:|
| Individually insulated ER70S-6 steel rods | 37 |
| Steel rod diameter × length | 1.5875 × 40 mm |
| Assumed radial insulation per rod | 0.01 mm |
| Coated rod center pitch | 1.6075 mm |
| Bare rod-bundle corner envelope | 11.1125 mm |
| Direct dielectric wrap | 0.25 mm radial |
| End flange hex bore | 10.8 mm across flats |
| Winding | 30 AWG, assumed 0.28 mm insulated OD |
| Winding window | 33 mm |
| Winding | 14 layers, explicit 1,310 turns |
| Winding max corner diameter | 19.5925 mm |
| Modeled wire length, excluding leads | 62.656 m |
| Approximate DCR at 20°C, excluding leads | 21.32 Ω |
| Printed flange/carrier outside diameter | 22 mm |
| Overall assembled length | 54.6 mm |
| Backing magnets | 4 × Ø15 × 3 mm, 12 mm stack |
| Rotor pole magnets | 2 × Ø15 × 3 mm, 6 mm stack |
| Nominal aligned core/rotor gap | 1.75 mm |

All dimensions in mm. Rotor swept radius 38.1 mm; core tip radius 38.75 mm.
The minimum ideal radial gap is 0.65 mm, distinct from the 1.75 mm aligned
flat-pole separation. Neither is a measured running clearance. The rotor model
in the fit scene is a reference, not a newly released rotor.

## Model navigation

Open the native Blender file with Blender 4.3 or later. Select a scene:
- 01: detailed drive coil, with individual rods, sleeve insulation, wrap,
  each winding layer, lead routing, flanges, rear magnet carrier and cap.
- 02: exploded view, with the winding lifted from the rod bundle and the
  four backing magnets separated behind the carrier.
- 03: eight exact collection instances, horizontal axle, rotor reference,
  old Ø140 stator outline and nominal Ø200 design study outline.
- 04: four unique print parts oriented onto the print bed.

The helix is a geometric visualization of the R05 estimated turn count.
The actual insulated wire OD, rod coating, bend radius, winding tension,
lead dress and attainable fill must be measured. It is not a winding-machine
toolpath. Each layer is a separate editable Blender curve.

## Print kit and assembly

- P01 front flange: two M3 mounting holes, two wire feedthroughs.
- P02 rear flange/carrier: two M3 mounting holes, axial hex bore opening to
  a Ø15.3 magnet well, three Ø1.7 pilot holes.
- P03 removable retaining cap: Ø11 center aperture and three Ø2.2 M2
  clearance holes. Nominal stack-to-cap allowance is 0.4 mm; verify actual
  stack thickness before selecting a nonmagnetic shim and screws.
- P04 fit coupon: 10.6, 10.8, 11.0 mm hex bores along the long dimension.
  Print one and measure your rod bundle before committing to eight modules.

Print eight of each P01–P03; one P04 for each print process/material.
The front and rear flange bottoms share a common datum 13 mm below the
core centerline. M3 centers are x=5.75 and 40.5, y=±7 relative to core tip.
Core rear face x=40; backing magnets x=40–52 with no designed axial gap.
The cap is removable; cap screw engagement and a suitable retention
method require bench testing.

Use a temporary alignment jig to keep the rods in hex packing and keep both
flanges coaxial during assembly. Rod insulation must survive winding; avoid
conductive inter-rod bridges. The flanges do not create a continuous spool
barrel: the wrapped bundle carries the winding. Verify core axial retention,
magnet retention and both flange mounts separately. The final stator plate
must maintain their spacing and alignment. Lead paths are illustrative;
strain relief, insulation, thermal class and pulse-current design remain TBD.

## Integration changes needed

R03/R04's original small coils and Ø140 drive stator do not accommodate
the updated 40 mm core plus backing magnets and cap. The R06 eight-module
fit study has a conservative outside envelope of about Ø188 mm, so the
model shows a Ø200 reference circle for a redesigned drive stator. This
is not a released plate or housing dimension. The generator side is unchanged.
Bearing position, structural supports, stator bolt patterns, enclosure
clearances and wire harness routing need a dedicated follow-up revision.

## Build

From a directory containing the Python source:

```sh
blender -b -t 4 -P AI_Pulse_Motor_Drive_Coil_R06.py -- --out R06_build
```

Pass `--no-render` to generate the Blender file, STLs, BOM and JSON report
without rendering. All CAD and STL dimensions are in millimetres.
STLs are checked for one connected component, positive volume and zero
nonmanifold edges before export. These checks do not establish strength,
printability, electrical insulation, temperature, magnetic performance or
operating speed. No current or RPM is qualified. Backing and rotor magnet
polarity and the pulse schedule are not yet specified.
