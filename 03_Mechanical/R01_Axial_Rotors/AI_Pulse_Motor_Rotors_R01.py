"""
AI Pulse Motor — Rotor assembly, revision R01
Blender 4.x | All dimensions in millimetres | 1 Blender unit = 1 mm

Run in Blender: Scripting > Text Editor > Open this file > Run Script.
A separate, named scene is made; the original scene is left intact.
The printable parts are in the 01_PRINTABLE_ROTORS collection.
Select only one rotor body when exporting STL. Export with scale 1 and
"Scene Unit" disabled to retain numeric millimetre dimensions.

Design intent:
- Two coaxial rotors, OD 76.2 mm (3 inches), each 10 mm thick.
- Eight equally spaced poles on each rotor, two 15 x 3 mm disc magnets per
  pole (32 individual magnets total). Each stack is 6 mm thick.
- Rotor faces are separated by 25.4 mm (1 inch of clear axial space).
- 3 mm nominal friction-fit shaft bores; adjust BORE_DIAMETER for printer.
- Solid drive rotor: blind, top-loaded magnet pockets.
- Generator rotor: open-centre ring supported by four narrow spokes,
  with stepped through-pockets and retaining ledges beneath the magnets.
- Axially magnetized discs are assumed; the pole faces point along the
  shaft. The open sectors provide internal coil access, but direct radial
  pole faces would require a different, thicker magnet-carrier design.
- The shaft and bearings are separate visual reference parts. Bearing
  width is not supplied; its 4 mm value is only a visualization assumption.

Prototype only: pocket clearance is not magnet retention. Use a validated
mechanical retention system and guard before powered rotation. Check
balance, fit, strength, axial retention and clearance during assembly.
No maximum RPM or magnetic isolation is claimed.

Optional command-line save:
    blender -b -P AI_Pulse_Motor_Rotors_R01.py -- --save /path/rotors.blend
"""

import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler

# ---------------------- USER PARAMETERS (mm) -----------------------
OUTER_DIAMETER = 76.2
ROTOR_THICKNESS = 10.0
AXIAL_FACE_GAP = 25.4
POLES = 8

MAGNET_DIAMETER = 15.0
MAGNET_THICKNESS = 3.0
MAGNETS_PER_POLE = 2
MAGNET_PCD = 56.0                         # Pitch-circle diameter
POCKET_DIAMETER = 15.2                  # 0.20 mm diametral clearance
POCKET_DEPTH = 6.2                      # 0.20 mm recession from face
GENERATOR_RELIEF_DIAMETER = 12.0        # Reduced opening below stack

RING_INNER_DIAMETER = 36.0
HUB_DIAMETER = 13.0
SPOKE_COUNT = 4
SPOKE_WIDTH = 4.0

SHAFT_DIAMETER = 3.0
BORE_DIAMETER = 3.0                      # Nominal, tune with print coupon
BEARING_OD = 8.0
BEARING_ID = 3.0
BEARING_WIDTH_REFERENCE = 4.0           # NOT specified; visual reference
BEARING_FACE_GAP = 3.0
SHAFT_END_OVERHANG = 2.0

SHOW_HARDWARE = True
SHOW_MAGNETS = True
SEGMENTS = 128
CUT_OVERRUN = 0.5
# -----------------------------------------------------------------

SCENE_NAME = "AI Pulse Motor | R01"
OUTER_RADIUS = OUTER_DIAMETER / 2
MAGNET_RADIUS = MAGNET_PCD / 2
POCKET_RADIUS = POCKET_DIAMETER / 2
RING_INNER_RADIUS = RING_INNER_DIAMETER / 2
HUB_RADIUS = HUB_DIAMETER / 2
STACK_HEIGHT = MAGNET_THICKNESS * MAGNETS_PER_POLE
DRIVE_BOTTOM = 0.0
GENERATOR_BOTTOM = ROTOR_THICKNESS + AXIAL_FACE_GAP
ASSEMBLY_TOP = GENERATOR_BOTTOM + ROTOR_THICKNESS
PITCH_CHORD = 2 * MAGNET_RADIUS * math.sin(math.pi / POLES)
ADJACENT_POCKET_GAP = PITCH_CHORD - POCKET_DIAMETER
ADJACENT_MAGNET_GAP = PITCH_CHORD - MAGNET_DIAMETER

assert POLES == 8 and SPOKE_COUNT == 4, "R01 spoke layout assumes 8 poles."
assert POCKET_DIAMETER >= MAGNET_DIAMETER
assert STACK_HEIGHT <= POCKET_DEPTH < ROTOR_THICKNESS
assert 0 < BORE_DIAMETER < HUB_DIAMETER
assert HUB_RADIUS < RING_INNER_RADIUS
assert 0 < GENERATOR_RELIEF_DIAMETER < MAGNET_DIAMETER
assert OUTER_RADIUS - MAGNET_RADIUS - POCKET_RADIUS >= 2.0
assert MAGNET_RADIUS - POCKET_RADIUS - RING_INNER_RADIUS >= 2.0
assert ADJACENT_POCKET_GAP >= 4.0
assert BEARING_ID == SHAFT_DIAMETER
assert BEARING_OD > BEARING_ID

# New scene each run; do not clear unrelated user objects or prior work.
scene = bpy.data.scenes.new(SCENE_NAME)
if bpy.context.window is None:
    raise RuntimeError("Run from Blender's Scripting workspace or -b mode.")
bpy.context.window.scene = scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.001
scene.unit_settings.length_unit = "MILLIMETERS"

def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

printables = collection("01_PRINTABLE_ROTORS")
magnets = collection("02_MAGNET_STACKS")
hardware = collection("03_SHAFT_AND_BEARING_REFERENCES")
tools = collection("99_TEMPORARY_CUTTERS")

def material(name, rgb, metallic=0.0, roughness=0.35):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    shader = m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return m

mat_drive = material("Drive rotor / polymer", (0.075, 0.24, 0.54))
mat_gen = material("Generator rotor / polymer", (0.06, 0.42, 0.38))
mat_magnet = material("Neodymium / nickel", (0.64, 0.68, 0.73), 0.8, 0.23)
mat_shaft = material("Stainless steel", (0.34, 0.38, 0.43), 0.85, 0.24)
mat_bearing = material("Bearing envelope", (0.53, 0.55, 0.59), 0.75)

def move_object(obj, target):
    if target not in list(obj.users_collection):
        target.objects.link(obj)
    for c in list(obj.users_collection):
        if c != target:
            c.objects.unlink(obj)
    return obj

def set_mat(obj, mat):
    if mat:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        obj.color = mat.diffuse_color

def cylinder(name, diameter, height, x, y, z, target, mat=None):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=SEGMENTS, radius=diameter / 2, depth=height,
        end_fill_type="NGON", location=(x, y, z)
    )
    obj = bpy.context.object
    obj.name = name
    move_object(obj, target)
    set_mat(obj, mat)
    return obj

def box(name, length, width, height, x, y, z, angle, target):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = (length, width, height)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler.z = angle
    return move_object(obj, target)

def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def boolean(body, operand, operation="DIFFERENCE"):
    activate(body)
    mod = body.modifiers.new(operation + " / " + operand.name, "BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = operand
    result = bpy.ops.object.modifier_apply(modifier=mod.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Boolean failed on {body.name}: {operand.name}")
    bpy.data.objects.remove(operand, do_unlink=True)

def cut_cylinder(body, name, diameter, z_min, z_max, x=0.0, y=0.0):
    cutter = cylinder(name, diameter, z_max-z_min, x, y,
                      (z_min+z_max)/2, tools)
    boolean(body, cutter)

def pole_positions():
    for i in range(POLES):
        angle = math.tau * i / POLES
        yield i+1, MAGNET_RADIUS*math.cos(angle), MAGNET_RADIUS*math.sin(angle)

def add_pockets(body, bottom, is_generator):
    top = bottom + ROTOR_THICKNESS
    for number, x, y in pole_positions():
        if is_generator:
            # Through-opening leaves a 1.5 mm nominal radial magnet
            # support ledge, accessible from the rotor's lower side.
            cut_cylinder(body, f"Relief {number:02}", GENERATOR_RELIEF_DIAMETER,
                         bottom-CUT_OVERRUN, top+CUT_OVERRUN, x, y)
        cut_cylinder(body, f"Magnet pocket {number:02}", POCKET_DIAMETER,
                     top-POCKET_DEPTH, top+CUT_OVERRUN, x, y)

def add_shaft_bore(body, bottom):
    cut_cylinder(body, "Shaft friction-fit bore", BORE_DIAMETER,
                 bottom-CUT_OVERRUN, bottom+ROTOR_THICKNESS+CUT_OVERRUN)

# 01 Solid drive rotor: solid polymer disk, eight blind pockets.
drive = cylinder("DRIVE_ROTOR_R01", OUTER_DIAMETER, ROTOR_THICKNESS,
                 0, 0, DRIVE_BOTTOM+ROTOR_THICKNESS/2, printables, mat_drive)
add_pockets(drive, DRIVE_BOTTOM, False)
add_shaft_bore(drive, DRIVE_BOTTOM)

# 02 Hollow generator rotor: annular carrier, central hub, and four spokes.
# Spokes lie between magnet stations to keep the pocket/relief structure intact.
mid = GENERATOR_BOTTOM + ROTOR_THICKNESS/2
generator = cylinder("GENERATOR_ROTOR_R01", OUTER_DIAMETER, ROTOR_THICKNESS,
                     0, 0, mid, printables, mat_gen)
cut_cylinder(generator, "Open centre", RING_INNER_DIAMETER,
             GENERATOR_BOTTOM-CUT_OVERRUN,
             GENERATOR_BOTTOM+ROTOR_THICKNESS+CUT_OVERRUN)

hub = cylinder("Hub union", HUB_DIAMETER, ROTOR_THICKNESS,
               0, 0, mid, tools)
# Rather than union a disconnected hub first, connect it via four radial
# spokes that deliberately overlap both the hub and outer annulus.
spoke_start = HUB_RADIUS - 2.0
spoke_end = RING_INNER_RADIUS + 2.0
spoke_centre = (spoke_start+spoke_end)/2
for i in range(SPOKE_COUNT):
    angle = math.pi / POLES + math.tau*i/SPOKE_COUNT
    spoke = box(f"Spoke {i+1}", spoke_end-spoke_start, SPOKE_WIDTH,
                ROTOR_THICKNESS, spoke_centre*math.cos(angle),
                spoke_centre*math.sin(angle), mid, angle, tools)
    if i == 0:
        boolean(spoke, hub, "UNION")
    boolean(generator, spoke, "UNION")

add_pockets(generator, GENERATOR_BOTTOM, True)
add_shaft_bore(generator, GENERATOR_BOTTOM)

# 03 Separate magnet models, two physical discs per pocket.
# Pole orientation is intentionally not encoded; magnetic phasing remains TBD.
if SHOW_MAGNETS:
    for rotor_name, bottom in (("Drive", DRIVE_BOTTOM),
                               ("Generator", GENERATOR_BOTTOM)):
        pocket_floor = bottom+ROTOR_THICKNESS-POCKET_DEPTH
        for pole, x, y in pole_positions():
            for layer in range(MAGNETS_PER_POLE):
                magnet = cylinder(
                    f"{rotor_name}_Pole_{pole:02}_Magnet_{layer+1}",
                    MAGNET_DIAMETER, MAGNET_THICKNESS, x, y,
                    pocket_floor+(layer+0.5)*MAGNET_THICKNESS,
                    magnets, mat_magnet)
                magnet["magnet_type"] = "Neodymium disc; grade/polarity TBD"
                magnet["pole_index"] = pole
                magnet["layer"] = layer+1

# 04 Reference shaft and bearing annular envelopes. No bearing races modeled.
if SHOW_HARDWARE:
    left_face = DRIVE_BOTTOM-BEARING_FACE_GAP
    right_face = ASSEMBLY_TOP+BEARING_FACE_GAP
    shaft_min = left_face-BEARING_WIDTH_REFERENCE-SHAFT_END_OVERHANG
    shaft_max = right_face+BEARING_WIDTH_REFERENCE+SHAFT_END_OVERHANG
    shaft = cylinder("SHAFT_3mm_STAINLESS_REFERENCE", SHAFT_DIAMETER,
                     shaft_max-shaft_min, 0, 0, (shaft_min+shaft_max)/2,
                     hardware, mat_shaft)
    for name, center in (
        ("BEARING_A_3x8_REFERENCE", left_face-BEARING_WIDTH_REFERENCE/2),
        ("BEARING_B_3x8_REFERENCE", right_face+BEARING_WIDTH_REFERENCE/2),
    ):
        bearing = cylinder(name, BEARING_OD, BEARING_WIDTH_REFERENCE,
                           0, 0, center, hardware, mat_bearing)
        cut_cylinder(bearing, "Bearing bore", BEARING_ID,
                     center-BEARING_WIDTH_REFERENCE/2-CUT_OVERRUN,
                     center+BEARING_WIDTH_REFERENCE/2+CUT_OVERRUN)
        bearing["width_status"] = "4 mm assumed for visualization only"

# Lightweight topology checks: closed, single connected printable parts.
def validate_printable(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bad_edges = sum(not e.is_manifold for e in bm.edges)
    remaining = set(bm.verts)
    components = 0
    while remaining:
        components += 1
        stack = [remaining.pop()]
        while stack:
            for edge in stack.pop().link_edges:
                for v in edge.verts:
                    if v in remaining:
                        remaining.remove(v)
                        stack.append(v)
    vol = bm.calc_volume(signed=True)
    bm.free()
    if bad_edges or components != 1 or vol <= 0:
        raise RuntimeError(f"{obj.name}: bad edges={bad_edges}, "
                           f"components={components}, volume={vol:.2f}")
    print(f"VALIDATED {obj.name}: manifold, connected, "
          f"volume {vol:.2f} mm^3, size {tuple(round(v, 3) for v in obj.dimensions)}")

for rotor in (drive, generator):
    rotor["revision"] = "R01"
    rotor["outer_diameter_mm"] = OUTER_DIAMETER
    rotor["thickness_mm"] = ROTOR_THICKNESS
    rotor["shaft_bore_nominal_mm"] = BORE_DIAMETER
    rotor["magnet_pitch_circle_mm"] = MAGNET_PCD
    rotor["magnet_pocket_diameter_mm"] = POCKET_DIAMETER
    rotor["magnet_pocket_depth_mm"] = POCKET_DEPTH
    rotor["poles"] = POLES
    rotor["magnets_per_pole"] = MAGNETS_PER_POLE
    validate_printable(rotor)

if not tools.objects:
    bpy.data.collections.remove(tools)

scene["design_revision"] = "R01"
scene["rotor_face_gap_mm"] = AXIAL_FACE_GAP
scene["magnet_edge_clearance_mm"] = round(ADJACENT_MAGNET_GAP, 3)
scene["magnet_orientation"] = "Axial; polarity pattern unassigned"
scene["prototype_status"] = "Geometry only; fit, retention, balance and RPM not validated"
scene.world = bpy.data.worlds.new("AI Pulse Motor World")
scene.world.color = (0.15, 0.15, 0.15)

# Set a legible assembly view; no camera or add-ons are required.
activate(drive)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.clip_start = 0.01
            space.clip_end = 10000
            space.shading.type = "SOLID"
            space.shading.color_type = "MATERIAL"
            space.region_3d.view_rotation = Euler(
                (math.radians(65), 0, math.radians(35)), "XYZ").to_quaternion()
            space.region_3d.view_distance = 155
            space.region_3d.view_location = (0, 0, ASSEMBLY_TOP/2)
            space.region_3d.view_perspective = "ORTHO"

print("\nAI PULSE MOTOR R01 CREATED")
print(f"Rotor OD {OUTER_DIAMETER:.1f} mm; thickness {ROTOR_THICKNESS:.1f} mm")
print(f"Face gap {AXIAL_FACE_GAP:.1f} mm; PCD {MAGNET_PCD:.1f} mm")
print(f"Adjacent magnet edge gap: {ADJACENT_MAGNET_GAP:.2f} mm")
print(f"Adjacent pocket edge gap: {ADJACENT_POCKET_GAP:.2f} mm")
print(f"Outside pocket wall: {OUTER_RADIUS-MAGNET_RADIUS-POCKET_RADIUS:.2f} mm")
print(f"Generator inner pocket wall: {MAGNET_RADIUS-POCKET_RADIUS-RING_INNER_RADIUS:.2f} mm")
print(f"Magnets modeled: {len(magnets.objects)}")
print("No magnetic isolation or operational RPM rating established.")

args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
if "--save" in args:
    index = args.index("--save")
    destination = Path(args[index+1]).expanduser().resolve()
    bpy.ops.wm.save_as_mainfile(filepath=str(destination))
