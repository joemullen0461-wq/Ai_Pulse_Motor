# AI PULSE MOTOR — R04 EXOSKELETON

Designed as a modular bolt-together housing around the **R03** motor. The
original R03 rotor, coils, stator plates, bearings and 119 x 156 mm base are
preserved. The enclosure is a separate mechanical revision, not a motor redesign.

## Architecture
- 8 mm skid with R03 chassis hole pattern plus end-frame and external mount holes.
- Two 10 mm structural portals, each with three integral rim register braces
  and locating lips around the R03 140 mm stator. Radial clearance 0.3
  mm; axial shim gap 0.25 mm nominal. Fit shims after measuring.
- Eight 12 x 12 mm longitudinal tie beams fixed with M4 hardware.
- Individual 4 mm honeycomb side, roof, chamfer and end panels. Nominal cell
  opening 8.0 mm across flats and 2.8 mm web; shoulders use 6.5 mm cells.
- Two raised AI PULSE MOTOR badges, separate for an accent color.
- Dedicated wire grommet openings and accessible removable service covers.

## Assembly
1. Print the eight unique STL models in their supplied orientations; filename
   quantity is required. Check slicer supports and fit. Max main part plan size
   is about 180 x 166 mm, assuming a typical 220 x 220 mm printer bed.
2. Bolt the existing R03 base to the new skid using the existing corner holes.
3. Seat and bolt both end frames to skid. Slide/fit three locating sectors
   around each stator rim. Do not force fit; shim or adjust geometry as necessary.
4. Install eight tie rails with M4 inserts/bolts. Use matched actual heat-set
   inserts, measure/ream pockets. Tighten progressively while checking free
   shaft rotation and bearing alignment; never distort R03's tight air gaps.
5. Secure badges, covers and wire grommets. Use M3 retainers; make wiring
   strain relief and insulation appropriate to the actual electrical build.
6. Remove side/end/roof covers for service; install suitable independently
   validated containment before powered testing.

## Print & qualification
The design is intended for segmented FDM printing; materials, wall count,
infill, layer orientation, temperatures, supports, insert fit, screws, shims
and stiffness must be evaluated for the actual machine. A honeycomb panel
is a vent and **not a qualified rotating-fragment guard**. Do not rely on the
printed shell to contain a failed magnet or rotor. No FEA, thermal test,
retention test, physical fit test or permissible operating speed was established.
Original R03 magnet retention and electrical clearances remain unqualified.

Use the Blender scenes CLOSED HOUSING, OPEN SERVICE and PRINT PARTS. The R03
assembly is linked into the two new assembly scenes. All STL dimensions are mm.
R04_design_report.json includes nominal topology and intersection screening.
