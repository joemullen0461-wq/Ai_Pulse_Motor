"""
AI Pulse Motor R03 | Complete horizontal-shaft radial-flux mechanical assembly.
Standalone Blender 4.x Python. All numeric mesh coordinates are millimetres.
Open in Blender Scripting > Run Script. Two scenes are created: assembled
motor and individually printable parts. Existing scenes are not deleted.
Headless delivery:
  blender -b -P AI_Pulse_Motor_Complete_R03.py -- --out ./R03 --render

Prototype CAD, not an operationally qualified motor. No electrical winding,
magnet polarization, thermal, shaft stress, bearing life, retention, balance,
or RPM rating has been validated. Calibrate printed fits and air gaps; do not
energize before independent retention/balance/guarding and clearance checks.
Press-fit + epoxy rotor magnet retention is requested, not demonstrated safe.
"""
import math
import sys
import csv
import json
import struct
from pathlib import Path
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler

# ----------------- USER-EDITABLE DESIGN VALUES (mm) ----------------
ROTOR_OD = 76.2
POLE_FACE_R = 37.0         # flattened radial face, 8 stations
MAG_D = 15.0
MAG_T = 3.0
MAG_POCKET_D = 15.0       # nominal press-fit; calibrate before printing
POLES = 8
STACK = 2 * MAG_T
BACK_STACK = 4 * MAG_T
GEN_BASE = 10.0
RIM_H = 19.0
DRIVE_H = 19.0
ROTOR_GAP = 25.4
SHAFT_D = 3.0
SHAFT_BORE = 3.0
BEARING_OD = 8.0
BEARING_ID = 3.0
BEARING_W = 4.0            # provisional: measure actual bearings
BEARING_SEAT_D = 8.10
BEARING_SEAT_DEPTH = 4.10
PLATE_THICK = 6.0
PLATE_R = 70.0
SHAFT_HEIGHT = 74.0
AXIAL_CLEARANCE = 0.8     # between stationary plates and rotating bodies
CORE_D = 5.0              # proposed soft iron rod
CORE_BORE = 5.15
CORE_PROTRUSION = 1.5
OUTER_SWEEP_GAP = 0.65    # minimum ideal core-to-rotor swept envelope gap
INNER_POLE_GAP = 0.70     # nominal core tip to INNER magnet face
FLANGE_D = 14.0
FLANGE_T = 1.5
WIND_LENGTH = 8.0
BARREL_D = 7.2
WIND_ENVELOPE_D = 12.4   # not actual wound turns or electrical specification
TAB_R = 2.3               # along coil radial axis
TAB_T = 5.0               # tangential width
TAB_DEPTH = PLATE_THICK + 2.5
TAB_SLOT_RADIAL = TAB_R + 0.5  # +/-0.25 mm shim adjustment
TAB_SLOT_TANGENT = TAB_T + 0.25
PIN_HOLE_D = 1.45         # for separate 1.2 mm retaining wire/pin
BACK_SLEEVE_ID = 15.2
BACK_SLEEVE_OD = 17.6
FOOT_W = 60.0
FOOT_OUT = 12.0
MOUNT_HOLE_D = 4.3        # proposed M4 through bolts
BASE_THICK = 6.0
BASE_WIDTH = 156.0
SEG = 96
EPS = 0.5
# ------------------------------------------------------------------

R = ROTOR_OD / 2
INNER_R = POLE_FACE_R - STACK
INNER_CIRC_R = INNER_R / math.cos(math.pi/POLES)
SPOOL_LEN = 2*FLANGE_T + WIND_LENGTH
H = AXIAL_CLEARANCE + RIM_H/2     # centre height from stator face
GEN_FACE = PLATE_THICK
GEN_OPEN = GEN_FACE + AXIAL_CLEARANCE
GEN_RIM_END = GEN_OPEN + RIM_H
GEN_END = GEN_RIM_END + GEN_BASE
GEN_MAG_Z = GEN_OPEN + RIM_H/2
DRV_START = GEN_END + ROTOR_GAP
DRV_END = DRV_START + DRIVE_H
DRV_MAG_Z = (DRV_START + DRV_END)/2
DRV_FACE = DRV_END + AXIAL_CLEARANCE
DRV_OUT = DRV_FACE + PLATE_THICK
BASE_MIN = -16.0
BASE_MAX = DRV_OUT + 16.0
CORE_OUT_TIP = R + OUTER_SWEEP_GAP
CORE_IN_TIP = INNER_R - INNER_POLE_GAP
OUT_FRONT = CORE_OUT_TIP + CORE_PROTRUSION
IN_FRONT = CORE_IN_TIP - CORE_PROTRUSION
CORE_LEN = SPOOL_LEN + CORE_PROTRUSION
PIN_H = -PLATE_THICK-1.1

# Positive nominal clearances for complete swept rotor, not just aligned pole.
INNER_CORE_SWEEP = INNER_R - math.hypot(CORE_IN_TIP, CORE_D/2)
INNER_FLANGE_SWEEP = INNER_R - math.hypot(IN_FRONT, FLANGE_D/2)
INNER_BACK_RADIUS = IN_FRONT-SPOOL_LEN
INNER_SPOOL_GAP = 2*(INNER_BACK_RADIUS*math.sin(math.pi/8)
                     -(FLANGE_D/2)*math.cos(math.pi/8))
OUTER_SPOOL_GAP = 2*(OUT_FRONT*math.sin(math.pi/16)
                     -(FLANGE_D/2)*math.cos(math.pi/16))
MAG_EDGE_GAP = 2*(INNER_R*math.sin(math.pi/8)-(MAG_D/2)*math.cos(math.pi/8))
OUTER_POLE_GAP = CORE_OUT_TIP-POLE_FACE_R
assert INNER_CORE_SWEEP > 0 and INNER_FLANGE_SWEEP > 0
assert INNER_SPOOL_GAP > 0 and OUTER_SPOOL_GAP > 0
assert RIM_H >= MAG_D+3 and DRIVE_H >= MAG_D+3
assert abs(GEN_MAG_Z-GEN_FACE-H)<1e-6 and abs(DRV_FACE-DRV_MAG_Z-H)<1e-6
assert math.sqrt(R*R-POLE_FACE_R**2) > MAG_D/2
assert OUT_FRONT+SPOOL_LEN+BACK_STACK+1 < PLATE_R
assert BEARING_SEAT_DEPTH < PLATE_THICK
assert H+FLANGE_D/2 < AXIAL_CLEARANCE+RIM_H
assert CORE_BORE > CORE_D and BARREL_D > CORE_BORE
assert TAB_DEPTH > PLATE_THICK + PIN_HOLE_D

# Local assembly coordinates: Z is shaft axis. Transform to world X later:
# world (X,Y,Z) = (local Z, local X, local Y+shaft height).
WORLD = Matrix(((0,0,1,0),(1,0,0,0),(0,1,0,SHAFT_HEIGHT),(0,0,0,1)))
scene = bpy.data.scenes.new("AI Pulse Motor R03 | ASSEMBLY")
if bpy.context.window is None:
    raise RuntimeError("Use Blender Scripting workspace or background mode.")
bpy.context.window.scene = scene

def setup_scene(sc):
    sc.unit_settings.system="METRIC"
    sc.unit_settings.scale_length=0.001
    sc.unit_settings.length_unit="MILLIMETERS"
    sc.world=bpy.data.worlds.new(sc.name+" World")

setup_scene(scene)
def collection(name, sc=scene):
    c=bpy.data.collections.new(name); sc.collection.children.link(c); return c

rotors=collection("01 ROTATING | printable rotors")
stators=collection("02 STATIONARY | printable plates and base")
gen_spools=collection("03 GENERATOR | 8 inner + 16 outer bobbins")
drv_spools=collection("04 DRIVE | 8 bobbins with rear magnet sleeves")
windings=collection("05 COPPER | winding envelopes, not actual turns")
cores=collection("06 IRON | 32 separate soft iron core references")
magnets=collection("07 MAGNETS | 64 separate discs")
hardware=collection("08 HARDWARE | shaft, bearings, collars, bolts")
tmp=collection("99 temporary geometry")
templates=collection("98 source templates")

def mat(name,c,metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*c,1)
    m.use_nodes=True; bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*c,1); bs.inputs["Metallic"].default_value=metal
    bs.inputs["Roughness"].default_value=.3 if metal else .5
    return m
M_DRIVE=mat("Blue | drive rotor",(.035,.24,.75))
M_GEN=mat("Teal | generator rotor",(.025,.48,.42))
M_PLATE=mat("Dark blue grey | stator",(.18,.25,.34))
M_BASE=mat("Graphite | base",(.11,.15,.20))
M_BOB=mat("Ivory | coil bobbin",(.86,.81,.64))
M_DRVB=mat("Ochre | drive bobbin",(.83,.63,.25))
M_CU=mat("Copper winding volume",(.76,.31,.075),.45)
M_IRON=mat("Iron core",(.28,.31,.34),.8)
M_MAG=mat("Nickel magnet",(.68,.71,.75),.75)
M_STEEL=mat("Stainless shaft and fasteners",(.42,.46,.53),.85)

def setmat(o,m):
    if m: o.data.materials.clear();o.data.materials.append(m);o.color=m.diffuse_color
    return o
def move(o,c):
    if c not in list(o.users_collection): c.objects.link(o)
    for old in list(o.users_collection):
        if old!=c: old.objects.unlink(o)
    return o
def active(o):
    bpy.ops.object.select_all(action="DESELECT");o.select_set(True);bpy.context.view_layer.objects.active=o
def cyl(name,d,h,at,c=tmp,m=None,axis=(0,0,1),n=SEG):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=d/2,depth=h,location=at)
    o=bpy.context.object;o.name=name
    o.matrix_world=Matrix.Translation(Vector(at)) @ Vector(axis).to_track_quat("Z","Y").to_matrix().to_4x4()
    setmat(move(o,c),m)
    bpy.context.view_layer.update()
    return o
def box(name,lo,hi,c=tmp,m=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=tuple((a+b)/2 for a,b in zip(lo,hi)))
    o=bpy.context.object;o.name=name;o.dimensions=tuple(b-a for a,b in zip(lo,hi))
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return setmat(move(o,c),m)
def mesh_obj(name,vs,fs,c,m=None):
    mesh=bpy.data.meshes.new(name+"_mesh");mesh.from_pydata(vs,[],fs);mesh.validate();mesh.update()
    o=bpy.data.objects.new(name,mesh);c.objects.link(o);return setmat(o,m)
def prism(name,poly,lo,hi,c=tmp,m=None,axis="Z"):
    # profile CCW, extrusion along Z or along X via cyclic permutation.
    n=len(poly);vs=[(x,y,z) if axis=="Z" else (z,x,y)
        for z in (lo,hi) for x,y in poly]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return mesh_obj(name,vs,fs,c,m)
def boolean(o,c,op="DIFFERENCE"):
    active(o);m=o.modifiers.new(op+" "+c.name,"BOOLEAN");m.operation=op;m.solver="EXACT";m.object=c
    if "FINISHED" not in bpy.ops.object.modifier_apply(modifier=m.name):
        raise RuntimeError("Failed Boolean "+c.name)
    bpy.data.objects.remove(c,do_unlink=True)
def merge_tools(objs):
    # Combine disconnected cutters into one mesh so a batch requires one boolean.
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.join()
    return objs[0]
def cuts(o,objs):
    if objs:boolean(o,merge_tools(objs))
def clip(poly,nx,ny,d):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        sa=nx*a[0]+ny*a[1]-d;sb=nx*b[0]+ny*b[1]-d
        if sa<=0:result.append(a)
        if sa*sb<0:
            t=sa/(sa-sb);result.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
    return result
def directions(n):
    return [(math.cos(math.tau*i/n),math.sin(math.tau*i/n)) for i in range(n)]
outline=[(R*math.cos(math.tau*i/SEG),R*math.sin(math.tau*i/SEG)) for i in range(SEG)]
for nx,ny in directions(8):outline=clip(outline,nx,ny,POLE_FACE_R)
inner=[(INNER_CIRC_R*math.cos(math.tau*(i+.5)/8),
        INNER_CIRC_R*math.sin(math.tau*(i+.5)/8)) for i in range(8)]

def radial_cuts(z,lo,hi,d):
    return [cyl("Radial magnet socket",d,hi-lo,((lo+hi)/2*nx,(lo+hi)/2*ny,z),
                axis=(nx,ny,0)) for nx,ny in directions(8)]
def bore(z0,z1,d):
    return cyl("Axial bore",d,z1-z0+2*EPS,(0,0,(z0+z1)/2))
# Open cup faces left toward generator stator. 10 mm solid base at right.
gen=prism("R03_GENERATOR_CUP",outline,GEN_OPEN,GEN_END,rotors,M_GEN)
boolean(gen,prism("Open inner octagon",inner,GEN_OPEN-EPS,GEN_RIM_END))
boolean(gen,bore(GEN_RIM_END,GEN_END,SHAFT_BORE))
cuts(gen,radial_cuts(GEN_MAG_Z,INNER_R-EPS,POLE_FACE_R+EPS,MAG_POCKET_D))
drive=prism("R03_DRIVE_ROTOR",outline,DRV_START,DRV_END,rotors,M_DRIVE)
boolean(drive,bore(DRV_START,DRV_END,SHAFT_BORE))
cuts(drive,radial_cuts(DRV_MAG_Z,INNER_R,POLE_FACE_R+EPS,MAG_POCKET_D))
for o in (gen,drive):
    o["retention"]="Requested nominal fit + epoxy; operational retention NOT validated"
    o["magnet_poles"]=8;o["magnet_stack_mm"]=STACK;o["shaft_bore_mm"]=SHAFT_BORE

# Bobbin local X = front to rear. Local Z = height from stator face.
# Both D-shaped end flanges themselves form mounting feet; no separate stand.
flange=[(-FLANGE_D/2,0),(FLANGE_D/2,0)]+[(FLANGE_D/2*math.cos(math.pi*i/32),
          H+FLANGE_D/2*math.sin(math.pi*i/32)) for i in range(33)]
def spool_template(isdrive):
    name="DRIVE_BOBBIN" if isdrive else "GENERATOR_BOBBIN"
    o=prism(name,flange,0,FLANGE_T,templates,M_DRVB if isdrive else M_BOB,axis="X")
    boolean(o,cyl("Hollow winding barrel",BARREL_D,WIND_LENGTH+.6,
        (SPOOL_LEN/2,0,H),axis=(1,0,0)),"UNION")
    boolean(o,prism("Rear D flange",flange,SPOOL_LEN-FLANGE_T,SPOOL_LEN,axis="X"),"UNION")
    for u in (FLANGE_T/2,SPOOL_LEN-FLANGE_T/2):
        tab=box("Integrated flange key",(u-TAB_R/2,-TAB_T/2,-TAB_DEPTH),
                (u+TAB_R/2,TAB_T/2,.35))
        boolean(o,tab,"UNION")
        boolean(o,cyl("Retaining wire hole",PIN_HOLE_D,TAB_T+EPS*2,(u,0,PIN_H),axis=(0,1,0),n=48))
    if isdrive:
        # Integral rear stationary magnet cup. Front of stack touches flange/core at u=11.
        boolean(o,cyl("Rear magnet sleeve",BACK_SLEEVE_OD,BACK_STACK+.8,
              (SPOOL_LEN+(BACK_STACK)/2,0,H),axis=(1,0,0)),"UNION")
        boolean(o,cyl("Rear 15 mm x 12 mm magnet well",BACK_SLEEVE_ID,BACK_STACK+EPS,
              (SPOOL_LEN+(BACK_STACK+EPS)/2,0,H),axis=(1,0,0)))
    boolean(o,cyl("Iron rod bore",CORE_BORE,SPOOL_LEN+2*EPS,
              (SPOOL_LEN/2,0,H),axis=(1,0,0)))
    o["core_bore_mm"]=CORE_BORE;o["winding_length_mm"]=WIND_LENGTH
    o["mount"]="Integral D-flange feet with through-plate keyed tabs and wire retention holes"
    return o

gen_template=spool_template(False)
drv_template=spool_template(True)
# Winding reference: annular copper envelope, geometrically separate from bobbin.
wind_template=cyl("Copper winding envelope",WIND_ENVELOPE_D,WIND_LENGTH-.2,
                  (SPOOL_LEN/2,0,H),templates,M_CU,axis=(1,0,0))
boolean(wind_template,cyl("Winding bore",BARREL_D,WIND_LENGTH+1,
                          (SPOOL_LEN/2,0,H),axis=(1,0,0)))

# Build all coil placement frames. u points AWAY from the rotating magnet.
def frame(nx,ny,front,normal,plate_z,inside=False):
    d=-1 if inside else 1
    u=Vector((d*nx,d*ny,0)); w=Vector((0,0,normal)); v=w.cross(u)
    T=Matrix((u,v,w)).transposed().to_4x4()
    T.translation=Vector((front*nx,front*ny,plate_z));return T
placements=[]
for i,(nx,ny) in enumerate(directions(8)):
    placements.append(("GI",i+1,frame(nx,ny,IN_FRONT,1,GEN_FACE,True)))
for i,(nx,ny) in enumerate(directions(16)):
    placements.append(("GO",i+1,frame(nx,ny,OUT_FRONT,1,GEN_FACE)))
for i,(nx,ny) in enumerate(directions(8)):
    placements.append(("D",i+1,frame(nx,ny,OUT_FRONT,-1,DRV_FACE)))

def copy_obj(src,name,T,c):
    o=src.copy();o.data=src.data;o.name=name;c.objects.link(o)
    o.matrix_world=T@src.matrix_world
    return o
def mount_box(name,T,u,depth0,depth1,radial,tan):
    o=box(name,(u-radial/2,-tan/2,depth0),(u+radial/2,tan/2,depth1))
    o.matrix_world=T@o.matrix_world
    return o

for kind,i,T in placements:
    name=f"{kind}{i:02}"
    copy_obj(drv_template if kind=="D" else gen_template,name+"_BOBBIN",T,drv_spools if kind=="D" else gen_spools)
    copy_obj(wind_template,name+"_WINDING",T,windings)
    iron=cyl(name+"_IRON_CORE",CORE_D,CORE_LEN,
             ((SPOOL_LEN-CORE_PROTRUSION)/2,0,H),cores,M_IRON,axis=(1,0,0))
    iron.matrix_world=T@iron.matrix_world
    if kind=="D":
        for layer in range(4):
            m=cyl(name+f"_BACK_MAGNET_{layer+1}",MAG_D,MAG_T,
                  (SPOOL_LEN+(layer+.5)*MAG_T,0,H),magnets,M_MAG,axis=(1,0,0))
            m.matrix_world=T@m.matrix_world

# 32 rotating discs: radial stacks flush with both generator faces and drive outer face.
for label,z in (("G",GEN_MAG_Z),("D",DRV_MAG_Z)):
    for i,(nx,ny) in enumerate(directions(8)):
        for layer in range(2):
            r=INNER_R+(layer+.5)*MAG_T
            o=cyl(f"{label}_ROTOR_{i+1:02}_MAGNET_{layer+1}",MAG_D,MAG_T,
                  (r*nx,r*ny,z),magnets,M_MAG,axis=(nx,ny,0))
            o["polarity"]="TBD, each physical disc separate"

# Vertical stator plates with integral feet and 3x8 bearing seat. Slot positions
# generated from the SAME coil placement frames, eliminating hand-layout mismatch.
def create_stator(label,front,normal):
    rear=front-normal*PLATE_THICK
    z0,z1=sorted((rear,front))
    o=cyl(label+"_STATOR_PLATE",2*PLATE_R,PLATE_THICK,(0,0,(z0+z1)/2),stators,M_PLATE)
    f0,f1=sorted((rear-normal*FOOT_OUT,front))
    foot=box("Integral mounting foot",(-FOOT_W/2,-SHAFT_HEIGHT,f0),
             (FOOT_W/2,-62,f1))
    boolean(o,foot,"UNION")
    boolean(o,bore(z0,z1,4.0)) # shaft clearance through inner bearing shoulder
    # 8.1 mm bearing seat is accessible from outer face only.
    seat1=rear+normal*BEARING_SEAT_DEPTH
    seat0=rear-normal*EPS
    boolean(o,cyl("Bearing seat",BEARING_SEAT_D,abs(seat1-seat0),(0,0,(seat0+seat1)/2)))
    slot_tools=[]
    for kind,i,T in placements:
        if (kind=="D") != (label=="DRIVE"):continue
        for u in (FLANGE_T/2,SPOOL_LEN-FLANGE_T/2):
            slot_tools.append(mount_box("Flange tab slot",T,u,-PLATE_THICK-EPS,EPS,
                              TAB_SLOT_RADIAL,TAB_SLOT_TANGENT))
    # Cable passages, away from the densely packed inner bobbin tabs.
    for nx,ny in directions(8):
        slot_tools.append(cyl("Wire pass",3.0,PLATE_THICK+1,
                             (64*nx,64*ny,(z0+z1)/2),n=48))
    cuts(o,slot_tools)
    # Wide integral foot mounts against the base through two M4 holes.
    bolt_z=rear-normal*6
    for x in (-22,22):
        boolean(o,cyl("Foot through hole",MOUNT_HOLE_D,16,
                      (x,-68,bolt_z),axis=(0,1,0),n=48))
    o["bearing_seat"]="8.10 x 4.10 nominal recess; 4 mm bearing width assumed"
    o["slot_type"]="Two keyed through-slots per bobbin; use retaining pins and fitted shims"
    return o,bolt_z
gen_plate,gbz=create_stator("GENERATOR",GEN_FACE,1)
drv_plate,dbz=create_stator("DRIVE",DRV_FACE,-1)
base=box("COMMON_BASE",(-BASE_WIDTH/2,-SHAFT_HEIGHT-BASE_THICK,BASE_MIN),
         (BASE_WIDTH/2,-SHAFT_HEIGHT,BASE_MAX),stators,M_BASE)
for z in (gbz,dbz):
    for x in (-22,22):
        boolean(base,cyl("Matching base mount",MOUNT_HOLE_D,BASE_THICK+1,
            (x,-SHAFT_HEIGHT-BASE_THICK/2,z),axis=(0,1,0),n=48))
# Chassis mounting holes near the corners.
for z in (BASE_MIN+6,BASE_MAX-6):
    for x in (-BASE_WIDTH/2+6,BASE_WIDTH/2-6):
        boolean(base,cyl("Chassis mounting hole",MOUNT_HOLE_D,BASE_THICK+1,
                    (x,-SHAFT_HEIGHT-BASE_THICK/2,z),axis=(0,1,0),n=48))

# Hardware envelope: actual bearing fit, shaft collars and fasteners to verify.
shaft_start=-6.5
shaft_end=DRV_OUT+6.5
shaft=cyl("3mm_STAINLESS_AXLE",SHAFT_D,shaft_end-shaft_start,
          (0,0,(shaft_start+shaft_end)/2),hardware,M_STEEL)
for name,rear,normal in (("GEN",0,1),("DRIVE",DRV_OUT,-1)):
    center=rear+normal*BEARING_W/2
    b=cyl(name+"_BEARING_3x8",BEARING_OD,BEARING_W,(0,0,center),hardware,M_STEEL)
    boolean(b,bore(center-BEARING_W/2,center+BEARING_W/2,BEARING_ID))
    b["status"]="visual envelope; width assumption 4 mm"
    cc=rear-normal*2.5
    collar=cyl(name+"_SHAFT_COLLAR_REFERENCE",7,4,(0,0,cc),hardware,M_STEEL)
    boolean(collar,bore(cc-2,cc+2,SHAFT_D))
    collar["status"]="commercial collar reference; not a printable part"
for z in (gbz,dbz):
    for x in (-22,22):
        cyl("M4 through bolt reference",4,18,(x,-70,z),hardware,M_STEEL,axis=(0,1,0),n=32)
        cyl("M4 hex head reference",7.8,3,(x,-60.5,z),hardware,M_STEEL,axis=(0,1,0),n=6)

# -------------------- Inspection and print output ------------------
def inspect(o):
    bm=bmesh.new();bm.from_mesh(o.data)
    ne=sum(not e.is_manifold for e in bm.edges)
    remaining=set(bm.verts);components=0
    while remaining:
        components+=1;stack=[remaining.pop()]
        while stack:
            for e in stack.pop().link_edges:
                for v in e.verts:
                    if v in remaining:remaining.remove(v);stack.append(v)
    volume=bm.calc_volume(signed=True);bm.free()
    if ne or components!=1 or volume<=0:
        raise RuntimeError(f"{o.name}: non-manifold edges {ne}; components {components}; volume {volume}")
    print(f"VALIDATED {o.name}: closed single solid; {volume:.1f} mm^3",flush=True)
    return round(volume,3)

# Store per-object print transforms in local assembly coordinates.
flip=Matrix.Rotation(math.pi,4,"X")
# For base: local Y is vertical, rotate to print in global Z.
base_print=Matrix.Rotation(math.pi/2,4,"X")
# Bobbin axis X vertical: print on one flange, supports may still be needed.
spool_print=Matrix.Rotation(-math.pi/2,4,"Y")
parts=[
 ("01_Drive_Rotor",drive,Matrix.Identity(4),1),
 ("02_Generator_Cup",gen,flip,1),
 ("03_Generator_Stator",gen_plate,flip,1),
 ("04_Drive_Stator",drv_plate,Matrix.Identity(4),1),
 ("05_Common_Base",base,base_print,1),
 ("06_Generator_Bobbin",gen_template,spool_print,24),
 ("07_Drive_Bobbin_4Mag_Sleeve",drv_template,spool_print,8),
]
report={"revision":"R03","printable_parts":[]}
for name,o,orient,qty in parts:
    report["printable_parts"].append({"name":name,"quantity":qty,"mesh_volume_mm3":inspect(o)})

# Small independent fit test coupon includes shaft, bearing and magnet bore sizes.
coupon=box("R03_FIT_COUPON",(0,0,0),(92,25,5),templates,M_BOB)
for x,d in [(10,14.9),(28,15.0),(46,15.15),(61,8.0),(71,8.10),(80,3.0),(86,3.1)]:
    boolean(coupon,cyl("Coupon hole",d,6,(x,12.5,2.5),n=64))
parts.append(("08_Fit_Coupon",coupon,Matrix.Identity(4),1))
report["printable_parts"].append({"name":"08_Fit_Coupon","quantity":1,"mesh_volume_mm3":inspect(coupon)})

# Geometry/clearance report. The inner magnet face is flat, the outside magnet
# corners sweep farther out than its pole-face centre; never use the face gap alone.
report.update({
 "assembly":{"shaft_horizontal":True,"shaft_diameter_mm":SHAFT_D,
    "shaft_length_reference_mm":round(shaft_end-shaft_start,3),
    "bearing_od_mm":BEARING_OD,"bearing_width_assumed_mm":BEARING_W,
    "rotor_od_mm":ROTOR_OD,"rotor_gap_mm":ROTOR_GAP,
    "generator_base_mm":GEN_BASE,"generator_rim_mm":RIM_H,
    "drive_thickness_mm":DRIVE_H,"plate_diameter_mm":2*PLATE_R,
    "base_dimensions_mm":[round(BASE_MAX-BASE_MIN,3),BASE_WIDTH,BASE_THICK]},
 "counts":{"inner_generator_coils":8,"outer_generator_coils":16,"drive_coils":8,
           "iron_cores":len(cores.objects),"magnets":len(magnets.objects)},
 "nominal_clearances_mm":{"inner_core_to_swept_envelope":round(INNER_CORE_SWEEP,3),
   "outer_core_to_swept_envelope":OUTER_SWEEP_GAP,
   "inner_core_to_aligned_pole_face":INNER_POLE_GAP,
   "outer_core_to_aligned_pole_face":round(OUTER_POLE_GAP,3),
   "inner_flange_to_swept_envelope":round(INNER_FLANGE_SWEEP,3),
   "adjacent_inner_bobbins":round(INNER_SPOOL_GAP,3),
   "adjacent_outer_bobbins":round(OUTER_SPOOL_GAP,3),
   "adjacent_magnet_edges":round(MAG_EDGE_GAP,3),"rotor_to_stator_axial":AXIAL_CLEARANCE},
 "qualification":"CAD topology and nominal geometry checks only; no operating RPM or retention qualification."
})
assert len(gen_spools.objects)==24 and len(drv_spools.objects)==8
assert len(cores.objects)==32 and len(magnets.objects)==64
bpy.context.view_layer.update()
# Verify physical references against their intended radial frames. Check actual
# vertex coordinates, not only design arithmetic, to catch transform errors.
for kind,i,T in placements:
    key=f"{kind}{i:02}"
    direction=(T.to_3x3()@Vector((1,0,0))).normalized()
    iron=cores.objects[key+"_IRON_CORE"]
    axis=(iron.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
    center=T@Vector(((SPOOL_LEN-CORE_PROTRUSION)/2,0,H))
    assert abs(axis.dot(direction))>0.9999, f"{key} core axis not radial"
    assert (iron.matrix_world.translation-center).length<0.001, f"{key} core position"
    radial=[math.hypot((iron.matrix_world@v.co).x,(iron.matrix_world@v.co).y)
            for v in iron.data.vertices]
    clearance=(INNER_R-max(radial)) if kind=="GI" else (min(radial)-R)
    assert clearance>0.49, f"{key} inadequate modeled swept clearance {clearance}"
    if kind=="D":
        for layer in range(4):
            m=magnets.objects[key+f"_BACK_MAGNET_{layer+1}"]
            ma=(m.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
            mc=T@Vector((SPOOL_LEN+(layer+.5)*MAG_T,0,H))
            assert abs(ma.dot(direction))>0.9999, key+" backing magnet axis"
            assert (m.matrix_world.translation-mc).length<0.001, key+" backing magnet placement"
report["placement_validation"]="32 radial core axes, actual mesh swept clearances and all 32 backing magnet axes/positions verified."
print(json.dumps(report,indent=2),flush=True)

# Generate independent, bed-oriented parts in separate print scene.
print_scene=bpy.data.scenes.new("AI Pulse Motor R03 | PRINT PARTS")
setup_scene(print_scene);print_col=collection("Print each named part independently",print_scene)
print_objs=[]
for index,(name,o,orient,qty) in enumerate(parts):
    transform=orient@o.matrix_world
    mesh=o.data.copy()
    mesh.transform(transform)
    low=Vector(tuple(min(v.co[i] for v in mesh.vertices) for i in range(3)))
    high=Vector(tuple(max(v.co[i] for v in mesh.vertices) for i in range(3)))
    shift=Vector((-(low.x+high.x)/2,-(low.y+high.y)/2,-low.z))
    mesh.transform(Matrix.Translation(shift));mesh.update()
    p=bpy.data.objects.new(name+f"__QTY_{qty}",mesh);print_col.objects.link(p)
    # Layout for visual inspection only (not a single print bed).
    p.location=((index%3)*185,(index//3)*185,0)
    p["quantity"]=qty;p["dimensions_mm"]=tuple(round(high[i]-low[i],3) for i in range(3))
    print_objs.append((name,p,qty))
    report["printable_parts"][index]["dimensions_mm"]=list(p["dimensions_mm"])

# Convert assembly into horizontal shaft orientation. Remove source templates
# from assembly without destroying linked per-coil geometry.
for c in (rotors,stators,gen_spools,drv_spools,windings,cores,magnets,hardware):
    for o in c.objects:o.matrix_world=WORLD@o.matrix_world
for o in list(templates.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.data.collections.remove(templates)
if len(tmp.objects):raise RuntimeError("Unremoved temporary geometry")
bpy.data.collections.remove(tmp)

def camera(scene,at,target,ortho):
    data=bpy.data.cameras.new("Assembly inspection");cam=bpy.data.objects.new("Assembly inspection",data)
    scene.collection.objects.link(cam);cam.location=at
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    data.type="ORTHO";data.ortho_scale=ortho;data.clip_end=2000;scene.camera=cam
camera(scene,(97,-320,210),(DRV_OUT/2,0,SHAFT_HEIGHT-15),292)
scene.render.engine="BLENDER_WORKBENCH"
scene.render.resolution_x=1600;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
sh=scene.display.shading;sh.light="STUDIO";sh.studiolight_rotate_z=.2
sh.color_type="MATERIAL";sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type="BOTH"
sh.show_specular_highlight=True;sh.background_type="WORLD";scene.world.color=(.12,.12,.12)

scene["revision"]="R03";scene["air_gap_note"]="Nominal geometric clearance, verify runout and fit; not a safe RPM rating"
scene["counts"]="32 coils, 32 iron cores, 64 magnets"
scene["design_report"]=json.dumps(report)
# Helpful initial view and project instruction inside .blend.
notes=bpy.data.texts.new("READ_ME_R03")
notes.write("""AI PULSE MOTOR R03 - HORIZONTAL SHAFT\n
Use ASSEMBLY to inspect the motor. Hide collections to expose hidden components.
Use PRINT PARTS for separate, bed-oriented print meshes; quantity is in the name.
All models in millimetres. Individual STL files use numeric mm, no scene scale.
32 coils and 64 magnets; coil winding geometry is an envelope, not actual turns.
Review README and design_report.json in the print package for clearances and BOM.
Prototype CAD only. Verify physical tolerances, bearing width, retention,
temperature, clearance, balancing and guarding before powering rotation.
""")
bpy.context.window.scene=scene
bpy.ops.object.select_all(action="DESELECT")
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=="VIEW_3D":
            sp=area.spaces.active;sp.clip_start=.01;sp.clip_end=5000
            sp.shading.type="SOLID";sp.shading.color_type="MATERIAL"
            sp.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=285;sp.region_3d.view_location=(DRV_OUT/2,0,SHAFT_HEIGHT-7)
            sp.region_3d.view_perspective="ORTHO"

def stl_export(o,path):
    # Mesh data is already bed-oriented + centered; ignore print layout position.
    me=o.data;me.calc_loop_triangles()
    triangles=[]
    for tri in me.loop_triangles:
        vs=[me.vertices[i].co for i in tri.vertices]
        cross=(vs[1]-vs[0]).cross(vs[2]-vs[0])
        if len({tuple(v) for v in vs})==3:
            triangles.append((cross.normalized(),vs))
    with open(path,"wb") as f:
        f.write(b"AI Pulse Motor R03; dimensions mm".ljust(80,b"\0"))
        f.write(struct.pack("<I",len(triangles)))
        for n,vs in triangles:
            f.write(struct.pack("<12fH",*n,*vs[0],*vs[1],*vs[2],0))

args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
if "--out" in args:
    out=Path(args[args.index("--out")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
    (out/"STL").mkdir(exist_ok=True)
    for name,o,qty in print_objs:stl_export(o,out/"STL"/(name+f"_QTY{qty}.stl"))
    (out/"design_report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    with (out/"BOM.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["Part","Quantity","Specification / status"])
        for name,o,qty in print_objs:w.writerow([name,qty,"3D printed; fit validation required"])
        w.writerows([["Magnet",64,"15 x 3 mm disc neodymium; grade and polarity TBD"],
            ["Iron core",32,f"{CORE_D} mm diameter x {CORE_LEN} mm soft iron rod (proposed)"],
            ["Axle",1,f"{SHAFT_D} mm stainless rod, {shaft_end-shaft_start:.1f} mm reference cut length"],
            ["Bearings",2,"3 mm ID x 8 mm OD, width assumed 4 mm"],
            ["Shaft collars",2,"3 mm ID, commercial hardware; dimensions to verify"],
            ["Retaining pins",64,"1.2 mm suitable wire/pin, cut to bridge tab slots"],
            ["Mount fasteners",4,"M4 through bolts/nuts/washers, length fit to assembly"],
            ["Copper winding wire",32,"Coil wound on each bobbin; gauge and turns TBD"],
            ["Shims and adhesive",1,"Calibrate radial tab positions and approved magnet/core retention"]])
    (out/"README.md").write_text(f"""# AI Pulse Motor — R03\n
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
- Inner core to aligned pole face: {INNER_POLE_GAP:.2f} mm.
- Inner core to complete swept envelope: {INNER_CORE_SWEEP:.2f} mm.
- Outer/drive core to complete swept envelope: {OUTER_SWEEP_GAP:.2f} mm.
- Outer/drive core to aligned magnet face: {OUTER_POLE_GAP:.2f} mm.
  A flat radial magnet's edges sweep a greater radius than its face centre;
  choosing a smaller nominal outer face gap would risk collision.
- Shaft and bearing runout, print tolerance, deflection and thermal effects
  are NOT included. Increase gaps if measured clearance is inadequate.

BOM.csv contains hardware references; no winding or power electronics design.
design_report.json records validated mesh topology and nominal clearances.
""",encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"AI_Pulse_Motor_Complete_R03.blend"))
    if "--render" in args:
        scene.render.filepath=str(out/"Assembly_Preview.png")
        bpy.ops.render.render(write_still=True)
