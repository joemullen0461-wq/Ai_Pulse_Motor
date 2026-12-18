# AI Pulse Motor — R03

Horizontal shaft, two 76.2 mm maximum-OD rotors, 25.4 mm face-to-face separation.
A 10 mm generator cup base and 19 mm raised rim open toward the generator stator.
The other stator supports eight drive coils and four 15 x 3 mm bias magnets
behind each drive coil, flush to the rear face and core.
Eight inner and sixteen outer generator coils use the same printable bobbin.
All 32 coils have separate 5 mm soft-iron rod references. Winding gauge and
number of turns are not determined by this mechanical model.

## Print and assemble safely
- Open the .blend assembly and PRINT PARTS scene. STL dimensions are in mm.
- Each numbered STL is independent; its filename gives required quantity.
- Print the fit coupon first: left-to-right nominal bores are 14.9, 15.0,
  15.15, 8.0, 8.10, 3.0 and 3.1 mm.
- Stator plate faces and rotor bases are bed oriented; inspect overhangs and
  use appropriate supports, especially for the bobbins and horizontal pockets.
- Rotor pockets are nominal 15.0 mm, shaft bore 3.0 mm. Adjust dimensions
  in the Python source after measuring print coupons and actual purchased parts.
- Bearing seat 8.10 x 4.10 mm is provisional; confirm actual bearing width.
- Align the two plates using the 4 base fastener holes. Axle is horizontal;
  commercial shaft collars are shown as references. Set axial clearances before
  locating the rotors. Verify free rotation and shaft alignment without power.
- Bobbins have integral D-flange feet and two tabs. Fit into matching plate
  slots; use through-tab retaining wire/pins at the back of the plate and
  calibrated shims to secure radial positions. Drill/ream tiny holes as needed.
  Coil/core position must not be allowed to migrate toward the rotor.
- Use the sleeve on each drive bobbin for four stationary backing discs.
  Each stack starts flush at rear flange/core face; retention must be validated.
- Magnet pockets and bearing fit are unproven; press fit + epoxy is a requested
  prototype configuration, not approval for operating speed.
- Provide a suitable physical guard; confirm balance, magnet retention, swept
  clearance, shaft stiffness, fastener retention, winding temperature and
  isolation before any powered spin. No safe operating RPM is established.

## Nominal gaps, not measured gaps
- Inner core to aligned pole face: 0.70 mm.
- Inner core to complete swept envelope: 0.60 mm.
- Outer/drive core to complete swept envelope: 0.65 mm.
- Outer/drive core to aligned magnet face: 1.75 mm.
  A flat radial magnet's edges sweep a greater radius than its face centre;
  choosing a smaller nominal outer face gap would risk collision.
- Shaft and bearing runout, print tolerance, deflection and thermal effects
  are NOT included. Increase gaps if measured clearance is inadequate.

BOM.csv contains hardware references; no winding or power electronics design.
design_report.json records validated mesh topology and nominal clearances.
