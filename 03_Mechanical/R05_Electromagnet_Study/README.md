# R05 electromagnet winding study — 2026-12-18

**Concept study, not a released print or validated motor assembly.** R03 and R04 remain unchanged. The proposed 40 mm core and larger flanges will require a new stator/bobbin fit study and rotor-swept-clearance checks before integration.

## Core and magnet inputs

- Rotor magnet: 15 mm diameter × 6 mm axial thickness.
- Core stock: 1/16 in (1.5875 mm nominal) ER70S-6 mild-steel TIG filler rods cut to 40 mm.
- Electrically insulate each rod; deburr, clean and verify insulation continuity.
- Copper coating is conductive; rod-to-rod electrical isolation is needed to reduce circulating eddy currents. ER70S-6 is a welding material, not a certified magnetic core alloy. Measure saturation, loss, inductance, and temperature with a prototype.
- 10 mm round bore: 31 rods in a demonstrated symmetric packing, 78.1% nominal steel area, 9.988 mm nominal pack envelope. Only 0.012 mm diametral clearance before coating/tolerance.
- 10.2 mm across-flats hex bore: 37 rods, 81.3% nominal steel area; 11.78 mm corner-to-corner bore. Nominal uncoated core envelope 11.1125 mm corner-to-corner; 19.4% more rod material than 31 rods. The larger corner envelope must be accommodated.
- 37 rods require 1.48 m of stock per core, excluding cutting losses.
- Air gap at rotor pole: not fixed; 1.75 mm aligned gap is illustrated for comparison only. Revalidate full rotor swept envelope including runout, deflection, temperature and magnet retention.

## Design A — rigid printed barrel

Hexagonal bore 10.2 mm across flats, cylindrical barrel OD 14 mm, winding OD 20 mm, flange OD 22 mm, bobbin length 37 mm including two 2 mm flanges, clear winding length 33 mm, core protrusion 1.5 mm at each end. Minimum wall at bore corners nominally 1.11 mm. The Ø14 mm barrel is mechanically simple but occupies potential winding volume.

## Design B — preferred experiment, conformal direct-wound bundle

Use two printed end flanges and mechanically secure the insulated rod bundle. Replace the rigid central plastic barrel with a smooth, electrically insulating wrap; separate individual rods electrically as well. Avoid sharp wire-contact edges and independently validate the wrap's dielectric and temperature rating, flange security and wire strain relief.

- Rounded hex bundle, nominal 37 rods × 1.5875 mm × 40 mm.
- Total insulating wrap build assumed 0.25 mm radial; measured wire OD and rod packing tolerances may require changes.
- 30 AWG enamel-coated copper, assumed overall wire diameter 0.28 mm.
- 33 mm usable winding length; 22 mm nominal end flange envelope.
- 14 conformal wire layers, nominal winding maximum tip-to-tip envelope 19.4525 mm (20 mm allowable).
- Estimated 1,310 turns with 80% of ideal square layer-position count.
- Estimated copper length 62.2 m per coil excluding lead-outs, with mean turn perimeter calculated from the rounded-hex geometry.
- Estimated cold DCR 21.1 ohms at 20°C. About 40% more turns than Design A while remaining inside the same nominal 20 mm winding envelope. This is a packing estimate, not verified magnetic performance or a continuous-current rating.
- With 8 drive coils: about 497 m of copper wire for Design B, excluding leads/allowance. Do not automatically apply the same winding to all 24 generator coils; optimize those for the output/load target.

## Winding calculation

Design A:
- turns = floor(0.8 × floor(window / coated wire OD) × floor((winding OD - barrel OD) / (2 × coated wire OD)))
- mean turn diameter = barrel OD + radial layer count × coated wire OD
- wire length = turns × pi × mean diameter / 1000 (m)
- cold resistance = wire length × nominal resistance per metre.

Design B:
- centre-hull regular hex has side length 3 × rod diameter, perimeter 18 × rod diameter;
- maximum bundled steel width = 7 × rod diameter;
- radial layer count = floor((max winding OD - (steel width + 2 × wrap)) / (2 × coated wire OD));
- mean turn perimeter = 18 × rod diameter + 2 × pi × (rod radius + wrap + layer count × coated wire OD / 2);
- turn count and resistance calculated as above.

Coated diameters (30/32/34 AWG assumed 0.28/0.23/0.18 mm) and 80% layer utilization are engineering assumptions. Bare copper cold resistance reference: [Essex Magnet Wire AWG Metric Reference Card (2017)](https://essexenergy.eu/wp-content/uploads/2020/02/AWG-Metric-Reference-Card-NA.pdf). 30, 32, 34 AWG resistance: 103.7, 162.0, 261.3 ohm per 1000 ft at 20°C.

## Integration and verification

The existing R03 CAD specifies 5 mm core, 5.15 mm bore, 11 mm bobbin length, 8 mm winding window, 14 mm flange OD and 12.4 mm winding envelope. The new design is **not compatible as-is**. Verify inter-coil pitch and stator dimensions; determine available physical envelope, drive voltage, pulse width, current limit and duty cycle before choosing winding gauge. Measure winding DC resistance, inductance versus current, current transient, saturation, and heating. Use limited-energy pulsed bench tests, appropriate flyback/clamp circuitry, suitable insulation, and independent mechanical containment before rotation.

## Drawings

- [31 rod circular cross section](Drawings/TIG_Rod_31_Piece_10mm_Cross_Section.png)
- [Circular versus hexagonal core bore](Drawings/TIG_Rod_Circular_vs_Hexagonal_Bore.png)
- [Rigid bobbin and magnet section](Drawings/Pulse_Electromagnet_Spool_Section.png)
- [Winding-envelope and gauge comparison](Drawings/Pulse_Electromagnet_Winding_Options.png)
- [Conformal direct-wound core](Drawings/Pulse_Electromagnet_Direct_Wound_Core.png)

## Reproduce

Run the Python scripts in Source with Python 3 and Pillow (DejaVu Sans fonts installed). Source scripts reproduce the two spool studies and their winding computations. The earlier two core packing diagrams are preserved as reference PNGs. See winding_options.csv for nominal winding calculations. No new production CAD/STL is released by this study.
