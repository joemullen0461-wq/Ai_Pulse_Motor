"""
AI Pulse Motor | R02 — radial-flux rotor assembly
Blender 4.x; 1 Blender unit = 1 mm. Standalone, no add-ons.

Open this script in Blender's Scripting workspace and press Run Script.
Creates a new assembly scene without modifying previous scenes.
For STL, select a single object in 01_PRINTABLE_ROTORS; use scale 1 and
disable Scene Unit in the STL exporter so numeric units remain mm.

R02 design:
  - 76.2 mm maximum rotor OD; eight flats at the perimeter for radial poles.
  - 8 poles on EACH rotor, 2 x 15 mm diameter x 3 mm disc magnets per pole.
  - Radial magnet axes, not axial as in R01.
  - 19 mm thick drive rotor with top/bottom webs around its radial sockets.
  - Cup-shaped generator: 10 mm base, 19 mm projecting rim, open interior.
  - Each generator pole has a through-pocket with open inner/outer faces.
  - 25.4 mm unobstructed axial gap between drive rotor and cup rim.
  - Nominal 3 mm shaft bore; 3 x 8 mm bearing reference envelopes.
  - 15.0 mm nominal press-fit/epoxy pockets, adjustable for actual printer.
  - No mechanical magnet retention, per requested revision.

The fit is NOT proven and this is not a validated rotating assembly.
Do not assume press fit or epoxy is sufficient at operating speed.
Validate material, retention, temperature, balance and guarding before
energizing. No RPM rating, magnetic FEA or coil design has been established.
Bearing width is unspecified; 4 mm is an assumed display dimension only.

For headless saving: blender -b -P AI_Pulse_Motor_Rotors_R02.py -- --save /path/assembly.blend
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler, Vector

# ------------ Editable design dimensions (millimetres) ------------
OUTER_DIAMETER = 76.2
OUTER_POLE_FACE_RADIUS = 36.5   # Flat face at each radial magnet station
MAGNET_DIAMETER = 15.0
MAGNET_THICKNESS = 3.0
MAGNETS_PER_POLE = 2
POLES = 8
POCKET_DIAMETER = 15.0         # Nominal snug fit; tune on a print coupon
DRIVE_POCKET_DEPTH = 6.2       # Blind radial cavity: 0.2 mm recess
DRIVE_THICKNESS = 19.0
GENERATOR_BASE_THICKNESS = 10.0
GENERATOR_RIM_HEIGHT = 19.0
AXIAL_GAP = 25.4
SHAFT_DIAMETER = 3.0
BORE_DIAMETER = 3.0
BEARING_ID = 3.0
BEARING_OD = 8.0
BEARING_WIDTH_REFERENCE = 4.0
BEARING_FACE_GAP = 3.0
SHAFT_OVERHANG = 2.0
SHOW_MAGNETS = True
SHOW_HARDWARE = True
SEGMENTS = 128
CUT_OVERRUN = 0.5
# -----------------------------------------------------------------

R = OUTER_DIAMETER / 2
STACK = MAGNET_THICKNESS * MAGNETS_PER_POLE
INNER_POLE_FACE_RADIUS = OUTER_POLE_FACE_RADIUS - STACK
INNER_CORNER_RADIUS = INNER_POLE_FACE_RADIUS / math.cos(math.pi/POLES)
GENERATOR_HEIGHT = GENERATOR_BASE_THICKNESS + GENERATOR_RIM_HEIGHT
GENERATOR_MAGNET_Z = GENERATOR_BASE_THICKNESS + GENERATOR_RIM_HEIGHT/2
DRIVE_BOTTOM = GENERATOR_HEIGHT + AXIAL_GAP
DRIVE_TOP = DRIVE_BOTTOM + DRIVE_THICKNESS
DRIVE_MAGNET_Z = (DRIVE_BOTTOM + DRIVE_TOP)/2
FLAT_HALF_WIDTH = math.sqrt(R**2 - OUTER_POLE_FACE_RADIUS**2)
MIN_MAGNET_GAP = 2 * (
    INNER_POLE_FACE_RADIUS*math.sin(math.pi/POLES) -
    MAGNET_DIAMETER/2*math.cos(math.pi/POLES)
)

assert POLES == 8, "This revision uses an eight-pole octagonal interior."
assert 0 < OUTER_POLE_FACE_RADIUS < R
assert INNER_POLE_FACE_RADIUS > BORE_DIAMETER/2
assert INNER_CORNER_RADIUS < R - 2.0
assert FLAT_HALF_WIDTH > POCKET_DIAMETER/2 + 1.0
assert min(DRIVE_THICKNESS, GENERATOR_RIM_HEIGHT) >= POCKET_DIAMETER + 3.0
assert DRIVE_POCKET_DEPTH >= STACK
assert GENERATOR_BASE_THICKNESS > 0
assert BORE_DIAMETER > 0 and SHAFT_DIAMETER > 0
assert MIN_MAGNET_GAP > 0
assert BEARING_ID == SHAFT_DIAMETER

def pole_directions():
    for n in range(POLES):
        angle = math.tau*n/POLES
        yield n+1, math.cos(angle), math.sin(angle)

# New scene, preserving other user scenes.
scene = bpy.data.scenes.new("AI Pulse Motor | R02 Radial Flux")
if bpy.context.window is None:
    raise RuntimeError("Run in Blender Scripting workspace or background mode.")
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
cutters = collection("99_TEMP_CUTTERS")

def material(name, color, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.28 if metallic else 0.42
    return mat

drive_mat = material("R02 drive / blue polymer", (0.075, 0.25, 0.65))
gen_mat = material("R02 generator / teal polymer", (0.05, 0.45, 0.39))
magnet_mat = material("R02 nickel-plated neodymium", (0.63, 0.67, 0.75), 0.8)
shaft_mat = material("R02 stainless shaft", (0.40, 0.44, 0.48), 0.85)
bearing_mat = material("R02 bearing reference", (0.32, 0.34, 0.38), 0.7)

def apply_material(obj, mat):
    if mat:
        obj.data.materials.append(mat)
        obj.color = mat.diffuse_color
    return obj

def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def place_in(obj, target):
    if target not in list(obj.users_collection):
        target.objects.link(obj)
    for col in list(obj.users_collection):
        if col != target:
            col.objects.unlink(obj)
    return obj

def cylinder(name, diameter, length, center, target, mat=None, axis=(0,0,1)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=SEGMENTS, radius=diameter/2,
        depth=length, end_fill_type="NGON", location=center)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector(axis).to_track_quat("Z", "Y")
    place_in(obj, target)
    apply_material(obj, mat)
    return obj

def prism(name, outline, z0, z1, target, mat=None):
    # CCW outline, closed polygonal prism.
    # Keep local origin at shaft centre and bottom for straightforward export.
    n = len(outline)
    verts = [(x,y,z) for z in (0,z1-z0) for x,y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    mesh = bpy.data.meshes.new(name+"_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    target.objects.link(obj)
    obj.location.z = z0
    return apply_material(obj, mat)

def boolean_difference(body, cutter):
    activate(body)
    mod = body.modifiers.new("Cut "+cutter.name, "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    result = bpy.ops.object.modifier_apply(modifier=mod.name)
    if "FINISHED" not in result:
        raise RuntimeError("Failed Boolean: "+cutter.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

def clip_polygon(poly, nx, ny, distance):
    """Clip a convex CCW polygon against nx*x+ny*y <= distance."""
    result = []
    for a,b in zip(poly, poly[1:]+poly[:1]):
        sa = nx*a[0] + ny*a[1] - distance
        sb = nx*b[0] + ny*b[1] - distance
        if sa <= 0:
            result.append(a)
        if (sa < 0 and sb > 0) or (sa > 0 and sb < 0):
            t = sa/(sa-sb)
            result.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
    return result

# Start with a circular polygon; eight flats expose flat magnet pole faces.
outer_outline = [(R*math.cos(math.tau*i/SEGMENTS),
                  R*math.sin(math.tau*i/SEGMENTS)) for i in range(SEGMENTS)]
for _,nx,ny in pole_directions():
    outer_outline = clip_polygon(outer_outline, nx, ny, OUTER_POLE_FACE_RADIUS)

# The generator's octagonal aperture has matching flat faces at each pole.
# It gives the 6 mm magnet stack flush faces on both edges of the rim.
inner_outline = [
    (INNER_CORNER_RADIUS*math.cos(math.tau*(i+0.5)/POLES),
     INNER_CORNER_RADIUS*math.sin(math.tau*(i+0.5)/POLES))
    for i in range(POLES)
]

def axial_bore(body, z0, z1, diameter=BORE_DIAMETER):
    cut = cylinder("Axial bore", diameter, z1-z0+2*CUT_OVERRUN,
                   (0,0,(z0+z1)/2), cutters)
    boolean_difference(body, cut)

def radial_pocket(body, pole, nx, ny, center_z, start_r, end_r):
    mid = (start_r+end_r)/2
    cut = cylinder(f"Radial socket {pole:02}", POCKET_DIAMETER, end_r-start_r,
                   (mid*nx,mid*ny,center_z), cutters, axis=(nx,ny,0))
    boolean_difference(body, cut)

# Generator cup: one solid, 10 mm base and raised 19 mm rim.
generator = prism("GENERATOR_CUP_R02", outer_outline, 0, GENERATOR_HEIGHT,
                  printables, gen_mat)
opening = prism("Open octagonal centre", inner_outline,
                GENERATOR_BASE_THICKNESS, GENERATOR_HEIGHT+CUT_OVERRUN, cutters)
boolean_difference(generator, opening)
axial_bore(generator, 0, GENERATOR_BASE_THICKNESS)
for pole,nx,ny in pole_directions():
    radial_pocket(generator, pole, nx, ny, GENERATOR_MAGNET_Z,
                  INNER_POLE_FACE_RADIUS-CUT_OVERRUN,
                  OUTER_POLE_FACE_RADIUS+CUT_OVERRUN)

# Solid drive rotor: radial blind sockets enter from its eight outer flats.
drive = prism("DRIVE_ROTOR_R02", outer_outline, DRIVE_BOTTOM, DRIVE_TOP,
              printables, drive_mat)
axial_bore(drive, DRIVE_BOTTOM, DRIVE_TOP)
for pole,nx,ny in pole_directions():
    radial_pocket(drive, pole, nx, ny, DRIVE_MAGNET_Z,
                  OUTER_POLE_FACE_RADIUS-DRIVE_POCKET_DEPTH,
                  OUTER_POLE_FACE_RADIUS+CUT_OVERRUN)

# Model the two individual discs at every pole; separate from printable bodies.
# No N/S pattern is assigned.
if SHOW_MAGNETS:
    for rotor, center_z, start_r in (
        ("Generator", GENERATOR_MAGNET_Z, INNER_POLE_FACE_RADIUS),
        ("Drive", DRIVE_MAGNET_Z, OUTER_POLE_FACE_RADIUS-DRIVE_POCKET_DEPTH),
    ):
        for pole,nx,ny in pole_directions():
            for layer in range(MAGNETS_PER_POLE):
                r = start_r+(layer+0.5)*MAGNET_THICKNESS
                m = cylinder(f"{rotor}_Pole_{pole:02}_Disc_{layer+1}",
                             MAGNET_DIAMETER, MAGNET_THICKNESS,
                             (r*nx,r*ny,center_z), magnets, magnet_mat,
                             axis=(nx,ny,0))
                m["pole"] = pole
                m["layer"] = layer+1
                m["axis"] = "radial; N/S phasing not assigned"

# Axle and simple bearing envelopes: not a bearing-housing design.
if SHOW_HARDWARE:
    shaft_low = -BEARING_FACE_GAP-BEARING_WIDTH_REFERENCE-SHAFT_OVERHANG
    shaft_high = DRIVE_TOP+BEARING_FACE_GAP+BEARING_WIDTH_REFERENCE+SHAFT_OVERHANG
    cylinder("SHAFT_3mm_STAINLESS", SHAFT_DIAMETER, shaft_high-shaft_low,
             (0,0,(shaft_high+shaft_low)/2), hardware, shaft_mat)
    for name, center in (
        ("BEARING_A_3x8_REFERENCE", -BEARING_FACE_GAP-BEARING_WIDTH_REFERENCE/2),
        ("BEARING_B_3x8_REFERENCE", DRIVE_TOP+BEARING_FACE_GAP+BEARING_WIDTH_REFERENCE/2),
    ):
        b = cylinder(name, BEARING_OD, BEARING_WIDTH_REFERENCE, (0,0,center),
                     hardware, bearing_mat)
        axial_bore(b, center-BEARING_WIDTH_REFERENCE/2,
                   center+BEARING_WIDTH_REFERENCE/2, BEARING_ID)
        b["width_status"] = "4 mm display assumption; confirm actual bearing width"

def validate_body(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    nonmanifold = sum(not e.is_manifold for e in bm.edges)
    pending = set(bm.verts)
    components = 0
    while pending:
        components += 1
        active = [pending.pop()]
        while active:
            for edge in active.pop().link_edges:
                for v in edge.verts:
                    if v in pending:
                        pending.remove(v)
                        active.append(v)
    volume = bm.calc_volume(signed=True)
    bm.free()
    if nonmanifold or components != 1 or volume <= 0:
        raise RuntimeError(f"{obj.name}: nonmanifold={nonmanifold}, "
                           f"components={components}, volume={volume:.2f}")
    print(f"VALIDATED {obj.name}: closed, connected; volume {volume:.1f} mm^3")

for body in (generator,drive):
    body["revision"] = "R02"
    body["shaft_bore_mm"] = BORE_DIAMETER
    body["maximum_diameter_mm"] = OUTER_DIAMETER
    body["radial_pocket_diameter_mm"] = POCKET_DIAMETER
    body["magnet_stack_mm"] = STACK
    body["polarity"] = "not assigned"
    body["retention"] = "requested press-fit and epoxy; not validated"
    validate_body(body)

generator["base_thickness_mm"] = GENERATOR_BASE_THICKNESS
generator["rim_height_mm"] = GENERATOR_RIM_HEIGHT
generator["radial_wall_at_pole_mm"] = STACK
drive["rotor_thickness_mm"] = DRIVE_THICKNESS
drive["pocket_depth_mm"] = DRIVE_POCKET_DEPTH
scene["revision"] = "R02 - radial-flux cup rotor"
scene["clear_axial_gap_mm"] = AXIAL_GAP
scene["minimum_nominal_magnet_gap_mm"] = round(MIN_MAGNET_GAP,3)
scene["safety_status"] = "Mechanical and magnetic validation outstanding; no RPM rating"
if not cutters.objects:
    bpy.data.collections.remove(cutters)

scene.world = bpy.data.worlds.new("AI Pulse Motor R02 World")
scene.world.color = (0.15,0.15,0.15)
# Frame the assembly without hiding the cup openings or magnet faces.
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.clip_start = 0.01
            space.clip_end = 10000
            space.shading.type = "SOLID"
            space.shading.color_type = "MATERIAL"
            space.region_3d.view_rotation = Euler(
                (math.radians(62),0,math.radians(22.5)), "XYZ").to_quaternion()
            space.region_3d.view_location = (0,0,DRIVE_TOP/2)
            space.region_3d.view_distance = 184
            space.region_3d.view_perspective = "ORTHO"

print("\nR02 RADIAL-FLUX ASSEMBLY COMPLETE")
print(f"Max nominal OD: {OUTER_DIAMETER:.1f} mm; pole-flat diameter: {2*OUTER_POLE_FACE_RADIUS:.1f} mm")
print(f"Drive thickness: {DRIVE_THICKNESS:.1f} mm")
print(f"Generator base: {GENERATOR_BASE_THICKNESS:.1f} mm; raised rim: {GENERATOR_RIM_HEIGHT:.1f} mm")
print(f"Generator inside across flats: {2*INNER_POLE_FACE_RADIUS:.1f} mm")
print(f"Nominal pole-to-pole minimum magnet edge gap: {MIN_MAGNET_GAP:.2f} mm")
print(f"Clear axial gap: {AXIAL_GAP:.1f} mm; magnets: {len(magnets.objects)}")
print("Both rotor bodies validated; fit, retention, strength and magnetic performance not validated.")

args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
if "--save" in args:
    path = Path(args[args.index("--save")+1]).expanduser().resolve()
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
