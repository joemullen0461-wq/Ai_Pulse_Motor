# AI Pulse Motor

Experimental horizontal-shaft radial-flux pulse motor, CAD and printable hardware.
The repository is intentionally public. This archive contains the mechanical
design revisions available from the project's current workspace.

## Project website

The [project webpage source](index.html) provides a browsable engineering archive, drawings, BOM tables and searchable file inventory. The site is designed for GitHub Pages (main branch, root folder). Regenerate it after revisions with `python website/build.py`.

## Mechanical revisions

- `03_Mechanical/R01_Axial_Rotors/`: initial axial-magnet rotor Blender script.
- `03_Mechanical/R02_Radial_Rotors/`: radial magnet rotor and generator cup Blender script.
- `03_Mechanical/R03_Complete_Motor/`: complete 32-coil, 64-magnet assembly, editable Blender design, printable files, BOM, and validation report.
- `03_Mechanical/R04_Exoskeleton/`: bolt-together honeycomb housing for the R03 motor. Eight unique printable components, modular frame, removable panels, Blender source, previews, BOM and checks.

- `03_Mechanical/R05_Electromagnet_Study/`: prototype 37-rod hex-core electromagnet and direct-wound coil study; sectional drawings, winding options, calculations and rendering sources. Not integrated into R03/R04 CAD.

- `03_Mechanical/R06_Detailed_Drive_Coil/`: detailed R05 direct-wound drive-coil implementation, explicit 1,310 turns, 37 insulated rods, four backing magnets, printable flange/retainer parts and eight-pole fit study. Requires new drive stator and housing integration.

All mechanical dimensions are in millimetres. Use each revision's README and
STL filename quantities. The project is a prototype; no operating speed,
magnet retention, electrical, temperature, stiffness or fragment containment
rating is established. Honeycomb panels are ventilation covers, not a certified
machinery guard. Fit and independently validate all hardware before powered use.
