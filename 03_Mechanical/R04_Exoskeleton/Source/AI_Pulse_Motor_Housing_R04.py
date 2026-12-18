"""
AI PULSE MOTOR | R04 EXOSKELETON
Modular honeycomb enclosure for the existing R03 horizontal-shaft assembly.
Blender 4.x. Numeric mesh coordinates are millimetres.

Open R03 .blend, then run this script in Scripting; original R03 scenes are
preserved. Alternatively the script locates an adjacent R03 .blend or accepts
--motor PATH. Without R03 it creates the complete stand-alone housing.
Headless:
 blender -b -P AI_Pulse_Motor_Housing_R04.py -- --motor /path/R03.blend --out ./R04 --render

Prototype mechanical design, not a certified rotating machinery guard.
Honeycomb is ventilation, not impact/fragment containment. Do not operate
without independently validated magnet retention, speed/balance, clearances,
electrical/thermal safe operation and suitable physical containment.
No FEA, load rating or physical fit validation has been performed.
"""
import math,sys,json,csv,struct
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector

# ----------------- R03 interface and R04 parameters (mm) ----------------
MOTOR_X_MIN,MOTOR_X_MAX=-16.,103.
MOTOR_Y_HALF=78.
MOTOR_BASE_BOTTOM=-6.
MOTOR_AXIS_Z=74.
MOTOR_PLATE_R=70.
MOTOR_GEN_BACK=0.
MOTOR_DRV_BACK=87.
MOTOR_BASE_MOUNTS=[(x,y) for x in(-10.,97.) for y in(-72.,72.)]
BASE_EDGE_CLEARANCE=.40
LEFT_IN=MOTOR_X_MIN-BASE_EDGE_CLEARANCE
RIGHT_IN=MOTOR_X_MAX+BASE_EDGE_CLEARANCE
FRAME_T=10.
LEFT_OUT=LEFT_IN-FRAME_T
RIGHT_OUT=RIGHT_IN+FRAME_T
X_CENTER=(LEFT_IN+RIGHT_IN)/2
RAIL_LEN=RIGHT_IN-LEFT_IN
FRAME_HALF=90.
FRAME_Z_MIN=-6.
FRAME_Z_MAX=160.
RAIL_SIZE=12.
BASE_T=8.
BASE_MIN_X=LEFT_OUT-6.
BASE_MAX_X=RIGHT_OUT+6.
BASE_HALF_Y=90.
PANEL_T=4.
M4_CLEAR=4.4
M4_INSERT_D=5.4     # provisional: measure actual inserts; drill/ream as needed
M4_INSERT_DEPTH=8.
M3_CLEAR=3.4
M3_INSERT_D=4.5     # provisional: measure actual inserts
M3_INSERT_DEPTH=5.0
REGISTER_RADIAL_GAP=.30
REGISTER_AXIAL_SHIM=.25
REGISTER_LIP=4.
HEX_FLATS=8.
HEX_WEB=2.8
SEG=72
EPS=.4
# ------------------------------------------------------------------------

args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
def arg(flag,default=None):return args[args.index(flag)+1] if flag in args else default
root=Path(__file__).resolve().parent
source=arg("--motor")
candidates=[Path(source).expanduser().resolve()] if source else [
    root/"AI_Pulse_Motor_Complete_R03.blend",root/"R03_build"/"AI_Pulse_Motor_Complete_R03.blend"]
motor_scene=next((s for s in bpy.data.scenes if "R03 | ASSEMBLY" in s.name),None)
if motor_scene is None:
    for candidate in candidates:
        if candidate.is_file():
            with bpy.data.libraries.load(str(candidate),link=False) as (fr,to):
                names=[name for name in fr.scenes if "R03 | ASSEMBLY" in name]
                to.scenes=names[:1]
            motor_scene=next((s for s in to.scenes if s is not None),None)
            if motor_scene:break

scene=bpy.data.scenes.new("AI Pulse Motor | R04 CLOSED HOUSING")
if bpy.context.window is None:raise RuntimeError("Run from Blender or background mode.")
bpy.context.window.scene=scene
def units(s):
    s.unit_settings.system="METRIC";s.unit_settings.scale_length=.001;s.unit_settings.length_unit="MILLIMETERS"
    s.world=bpy.data.worlds.new(s.name+" World");s.world.color=(.12,.12,.12)
units(scene)
motor_cols=list(motor_scene.collection.children) if motor_scene else []
for c in motor_cols:scene.collection.children.link(c)

def collection(name,s=scene):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c
frame_col=collection("R04 | structural end portals and skid")
rail_col=collection("R04 | eight longitudinal tie rails")
side_near=collection("R04 | right service panel and badge")
side_far=collection("R04 | left service panel and badge")
roof_col=collection("R04 | top and bevel ventilation panels")
end_left=collection("R04 | generator end grille")
end_right=collection("R04 | drive end grille")
references=collection("R04 | fastener references")
temp=collection("R04 | temporary cutters")
templates=collection("R04 | template masters")

def mat(name,rgb,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*rgb,1)
    bs.inputs["Metallic"].default_value=metal;bs.inputs["Roughness"].default_value=.38
    return m
FRAME=mat("R04 | carbon graphite structural polymer",(.085,.105,.13))
SKID=mat("R04 | dark chassis",(.055,.075,.095))
PANEL=mat("R04 | gunmetal honeycomb",(.18,.21,.25))
RAIL=mat("R04 | anodized-look cyan polymer",(.02,.44,.49))
BADGE=mat("R04 | cyan badge",(.015,.49,.54))
LETTER=mat("R04 | bone white raised brand",(.94,.96,.91))
METAL=mat("R04 | steel fastener",(.55,.60,.66),.7)

def move(o,c):
    if c not in list(o.users_collection):c.objects.link(o)
    for old in list(o.users_collection):
        if old!=c:old.objects.unlink(o)
    return o
def material(o,m):
    if m:o.data.materials.clear();o.data.materials.append(m);o.color=m.diffuse_color
    return o
def mesh_obj(name,vs,fs,c=templates,m=None):
    me=bpy.data.meshes.new(name+"_mesh");me.from_pydata(vs,[],fs);me.validate();me.update()
    o=bpy.data.objects.new(name,me);c.objects.link(o);return material(o,m)
def prism(name,outline,z0,z1,c=templates,m=None):
    n=len(outline);vs=[(x,y,z) for z in(z0,z1) for x,y in outline]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return mesh_obj(name,vs,fs,c,m)
def active(o):
    bpy.ops.object.select_all(action="DESELECT");o.select_set(True);bpy.context.view_layer.objects.active=o
def cube(name,lo,hi,c=temp,m=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=tuple((a+b)/2 for a,b in zip(lo,hi)))
    o=bpy.context.object;o.name=name;o.dimensions=tuple(b-a for a,b in zip(lo,hi))
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return material(move(o,c),m)
def cyl(name,d,h,p,axis=(0,0,1),c=temp,m=None,n=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=d/2,depth=h,location=p)
    o=bpy.context.object;o.name=name
    o.matrix_world=Matrix.Translation(Vector(p))@Vector(axis).to_track_quat("Z","Y").to_matrix().to_4x4()
    material(move(o,c),m);bpy.context.view_layer.update();return o
def boolean(o,c,operation="DIFFERENCE"):
    active(o);md=o.modifiers.new(operation+" "+c.name,"BOOLEAN")
    md.operation=operation;md.solver="EXACT";md.object=c
    # preserve transferred materials on the raised lettering.
    try:md.material_mode="TRANSFER"
    except Exception:pass
    result=bpy.ops.object.modifier_apply(modifier=md.name)
    if "FINISHED" not in result:raise RuntimeError("Failed Boolean "+c.name)
    bpy.data.objects.remove(c,do_unlink=True)
def join(objs):
    if len(objs)==1:return objs[0]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0];bpy.ops.object.join()
    return objs[0]
def cut(o,items):
    if items:boolean(o,join(items))
def chamfer_rect(x0,x1,y0,y1,e=5):
    return [(x0+e,y0),(x1-e,y0),(x1,y0+e),(x1,y1-e),
            (x1-e,y1),(x0+e,y1),(x0,y1-e),(x0,y0+e)]
def polygon_area(poly):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))/2
def point_inside(poly,p,inset=0):
    # Convex CCW polygon; positive clearance to every straight boundary.
    return all(((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))/math.hypot(b[0]-a[0],b[1]-a[1])>=inset-1e-8
               for a,b in zip(poly,poly[1:]+poly[:1]))

# Base: same R03 mounting holes, and four separately bolted end-portal feet.
base_outline=chamfer_rect(BASE_MIN_X,BASE_MAX_X,-BASE_HALF_Y,BASE_HALF_Y,9)
base=prism("R04_BASE_SKID",base_outline,-BASE_T,0,templates,SKID)
base_holes=[(x,y) for x,y in MOTOR_BASE_MOUNTS]+[(x,y) for x in(LEFT_OUT+FRAME_T/2,RIGHT_OUT-FRAME_T/2) for y in(-62,62)]
external_holes=[(BASE_MIN_X+13,-78),(BASE_MIN_X+13,78),(BASE_MAX_X-13,-78),(BASE_MAX_X-13,78)]
cut(base,[cyl("M4 base through hole",M4_CLEAR,BASE_T+2*EPS,(x,y,-BASE_T/2))
          for x,y in base_holes+external_holes])
cut(base,[cyl("Recess underside for M4 screw head",8.3,3.1+EPS,(x,y,-BASE_T+(3.1-EPS)/2))
          for x,y in base_holes])

# End portal template in panel-local coordinates: X=transverse Y, Y=world Z,
# local Z=depth INTO motor; fixing both portals by a 180-degree rotation in XY.
OUTLINE=[(-84,-6),(84,-6),(90,0),(90,142),(72,160),(-72,160),(-90,142),(-90,0)]
APERTURE=[(-64,12),(64,12),(73,21),(73,129),(58,144),(-58,144),(-73,129),(-73,21)]
frame=prism("R04_END_PORTAL",OUTLINE,0,FRAME_T,templates,FRAME)
boolean(frame,prism("Central service aperture",APERTURE,-EPS,FRAME_T+EPS,temp))
# Radial register sectors wrap three stator rim regions; no contact on bearing
# seat, retaining pins, coils, or R03 cable ports. Shim axial interface to fit.
def sector(r0,r1,heading,half):
    aa=[math.radians(heading-half+2*half*i/24) for i in range(25)]
    return [(r1*math.cos(a),MOTOR_AXIS_Z+r1*math.sin(a)) for a in aa]+[
            (r0*math.cos(a),MOTOR_AXIS_Z+r0*math.sin(a)) for a in reversed(aa)]
stand_off=MOTOR_GEN_BACK-LEFT_OUT-FRAME_T
assert abs(stand_off-(RIGHT_OUT-MOTOR_DRV_BACK-FRAME_T))<1e-6
for heading in (0,90,180):
    boolean(frame,prism("Solid axial register brace",sector(66.2,75.0,heading,21),
                         FRAME_T-.6,FRAME_T+stand_off-REGISTER_AXIAL_SHIM,temp),"UNION")
    boolean(frame,prism("Radial locating lip",sector(MOTOR_PLATE_R+REGISTER_RADIAL_GAP,75.0,heading,21),
                         FRAME_T+stand_off-REGISTER_AXIAL_SHIM-.6,
                         FRAME_T+stand_off+REGISTER_LIP,temp),"UNION")
# Beam positions; corners and upper shoulders are tied by 8 identical beams.
# Each triple: global transverse Y, global Z, beam rotation about global X.
B=6/math.sqrt(2)
rail_specs=[(-82,8,math.pi),(82,8,0),(-82,130,math.pi),(82,130,0),
            (-60,154,math.pi/2),(60,154,math.pi/2),
            (-81+B,151-B,3*math.pi/4),(81-B,151-B,math.pi/4)]
cut(frame,[cyl("M4 axial rail fixing",M4_CLEAR,FRAME_T+2*EPS,(y,z,FRAME_T/2))
           for y,z,angle in rail_specs])
# Foot bolt axis vertical; cutter deliberately extends above aperture bottom.
cut(frame,[cyl("M4 portal foot bolt",M4_CLEAR,28,(y,4,FRAME_T/2),axis=(0,1,0))
           for y in(-62,62)])
# End grille fixing patterns: sufficiently clear of rail and foot bolts.
END_SCREWS=[(-79,34),(79,34),(-79,115),(79,115),(-42,151),(42,151),(-40,5),(40,5)]
cut(frame,[cyl("M3 end grille insert pocket",M3_INSERT_D,M3_INSERT_DEPTH+EPS,
               (y,z,(M3_INSERT_DEPTH-EPS)/2)) for y,z in END_SCREWS])

# Identical longitudinal tie beam. Axial blind insert pockets; side holes face
# +local Y so the same beam can be rotated for sides, roof and shoulder trims.
rail=cube("R04_TIE_RAIL",(-RAIL_LEN/2,-RAIL_SIZE/2,-RAIL_SIZE/2),
         (RAIL_LEN/2,RAIL_SIZE/2,RAIL_SIZE/2),templates,RAIL)
for sign in(-1,1):
    boolean(rail,cyl("M4 rail end heat-set pocket",M4_INSERT_D,M4_INSERT_DEPTH+EPS,
                     (sign*(RAIL_LEN/2-(M4_INSERT_DEPTH-EPS)/2),0,0),axis=(1,0,0)))
PANEL_BOLT_X=[-RAIL_LEN/2+14,0,RAIL_LEN/2-14]
for x in PANEL_BOLT_X:
    boolean(rail,cyl("M3 panel heat-set pocket",M3_INSERT_D,M3_INSERT_DEPTH+EPS,
                     (x,RAIL_SIZE/2-(M3_INSERT_DEPTH-EPS)/2,0),axis=(0,1,0)))
rail["hardware"]="M4 end inserts, M3 side inserts: dimensions provisional; check supplier dimensions."

# Hex holes generated as a single disconnected cutter mesh. This avoids hundreds
# of individual Boolean operations; all border / fastener exclusion rules are exact.
def hex_cutters(poly,inset,reserved,holes,web=HEX_WEB,flat=HEX_FLATS):
    rr=flat/math.sqrt(3)
    pitch=flat+web
    step_x=pitch
    step_y=pitch*math.sqrt(3)/2
    lo_x=min(v[0] for v in poly);hi_x=max(v[0] for v in poly)
    lo_y=min(v[1] for v in poly);hi_y=max(v[1] for v in poly)
    polys=[]
    j=0; yy=lo_y+step_y/2
    while yy<hi_y:
        xx=lo_x+step_x/2+(j%2)*step_x/2
        while xx<hi_x:
            h=[(xx+rr*math.cos(math.pi/6+math.tau*k/6),yy+rr*math.sin(math.pi/6+math.tau*k/6)) for k in range(6)]
            good=all(point_inside(poly,p,inset) for p in h)
            # conservative bounding circle exclusion; fastener and reserved areas remain solid
            if good:
                for x0,x1,y0,y1 in reserved:
                    if xx+rr+1>x0 and xx-rr-1<x1 and yy+rr+1>y0 and yy-rr-1<y1:good=False;break
            if good and any(math.hypot(xx-x,yy-y)<rr+rad+2.5 for x,y,rad in holes):good=False
            if good:polys.append(h)
            xx+=step_x
        j+=1;yy+=step_y
    # Multiple disjoint prisms in one cutter.
    verts=[];faces=[]
    for h in polys:
        k=len(verts);verts.extend([(x,y,z) for z in(-EPS,PANEL_T+EPS) for x,y in h])
        faces.append(tuple(k+i for i in reversed(range(6))))
        faces.append(tuple(k+6+i for i in range(6)))
        faces.extend((k+i,k+(i+1)%6,k+(i+1)%6+6,k+i+6) for i in range(6))
    return (mesh_obj("HEX_CUTTER_ARRAY",verts,faces,temp),len(polys)) if polys else (None,0)

def panel(name,poly,screws,reserved=(),inset=5.5,flat=HEX_FLATS,web=HEX_WEB,extra_cut=None):
    if polygon_area(poly)<=0:raise RuntimeError("Panel profile not CCW")
    p=prism(name,poly,0,PANEL_T,templates,PANEL)
    honey,num=hex_cutters(poly,inset,reserved,[(x,y,M3_CLEAR/2) for x,y in screws],web,flat)
    if honey:boolean(p,honey)
    cut(p,[cyl("M3 panel hole",M3_CLEAR,PANEL_T+2*EPS,(x,y,PANEL_T/2)) for x,y in screws])
    if extra_cut:boolean(p,extra_cut)
    p["hex_openings"]=num;p["nominal_honeycomb_web_mm"]=web
    print(f"{name}: {num} hex cells",flush=True)
    return p

# Side panels: 119 x 148 nominal; split honeycomb by solid badge stripe.
# Reserve a dedicated wiring slot and preserve screw lands on rails.
SIDE_Z_C=(FRAME_Z_MIN+142)/2
SIDE_Y0=FRAME_Z_MIN-SIDE_Z_C
SIDE_Y1=142-SIDE_Z_C
side_poly=chamfer_rect(-RAIL_LEN/2,RAIL_LEN/2,SIDE_Y0,SIDE_Y1,5)
SIDE_SCREWS=[(x,z-SIDE_Z_C) for x in PANEL_BOLT_X for z in(8,130)]
BADGE_Z=76.
BADGE_Y=BADGE_Z-SIDE_Z_C
BADGE_SCREWS=[(-43,BADGE_Y),(43,BADGE_Y)]
CABLE_X=40.;CABLE_Y=32-SIDE_Z_C
side=panel("R04_SIDE_HONEYCOMB",side_poly,SIDE_SCREWS+BADGE_SCREWS,
    reserved=[(-54,54,BADGE_Y-11,BADGE_Y+11),(CABLE_X-11,CABLE_X+11,CABLE_Y-6,CABLE_Y+6)],
    inset=5.5,extra_cut=cube("Wire grommet slot",(CABLE_X-8,CABLE_Y-3.5,-EPS),
                    (CABLE_X+8,CABLE_Y+3.5,PANEL_T+EPS)))
# Captive badge is separately printable and screwed on solid center band.
badge=prism("R04_NAMEPLATE",chamfer_rect(-51,51,-10,10,3),0,3,templates,BADGE)
cut(badge,[cyl("Badge through hole",M3_CLEAR,4,(x,0,1.5)) for x in(-43,43)])
# Native solid pixel-stencil lettering. Each glyph is a manifold extruded
# grid rather than font triangulation, avoiding hairline text mesh defects.
glyphs={
 "A":["11111","10001","10001","11111","10001","10001","10001"],
 "I":["111","010","010","010","010","010","111"],
 "P":["11111","10001","10001","11111","10000","10000","10000"],
 "U":["10001","10001","10001","10001","10001","10001","11111"],
 "L":["10000","10000","10000","10000","10000","10000","11111"],
 "S":["11111","10000","10000","11111","00001","00001","11111"],
 "E":["11111","10000","10000","11111","10000","10000","11111"],
 "M":["10001","11011","11111","10101","10001","10001","10001"],
 "O":["11111","10001","10001","10001","10001","10001","11111"],
 "T":["11111","00100","00100","00100","00100","00100","00100"],
 "R":["11111","10001","10001","11111","10110","10011","10001"]
}
phrase="AI PULSE MOTOR";cells=set();cursor=0
for char in phrase:
    if char==" ":cursor+=3;continue
    g=glyphs[char]
    for j,row in enumerate(g):
        for i,val in enumerate(row):
            if val=="1":cells.add((cursor+i,6-j))
    cursor+=len(g[0])+1
step=min(1.05,77/(cursor-1));verts=[];faces=[];idx={}
def gv(x,y,k):
    key=(x,y,k)
    if key not in idx:
        idx[key]=len(verts);verts.append(((x-(cursor-1)/2)*step,(y-3.5)*step,2.55 if k==0 else 3.9))
    return idx[key]
for x,y in cells:
    corners=[(x,y),(x+1,y),(x+1,y+1),(x,y+1)]
    faces.append(tuple(gv(*a,0) for a in reversed(corners)))
    faces.append(tuple(gv(*a,1) for a in corners))
    for i,n in enumerate([(x,y-1),(x+1,y),(x,y+1),(x-1,y)]):
        if n not in cells:
            a,b=corners[i],corners[(i+1)%4]
            faces.append((gv(*a,0),gv(*b,0),gv(*b,1),gv(*a,1)))
label=mesh_obj("AI PULSE MOTOR solid lettering",verts,faces,temp,LETTER)
boolean(badge,label,"UNION")
# Roof and shoulders are separately removable, supported by identical rails.
top=panel("R04_ROOF_HONEYCOMB",chamfer_rect(-RAIL_LEN/2,RAIL_LEN/2,-72,72,4),
          [(x,y) for x in PANEL_BOLT_X for y in(-60,60)],inset=5.5)
shoulder_width=18*math.sqrt(2)
shoulder=panel("R04_BEVEL_HONEYCOMB",chamfer_rect(-RAIL_LEN/2,RAIL_LEN/2,-shoulder_width/2,shoulder_width/2,2),
               [(x,0) for x in PANEL_BOLT_X],inset=4.0,flat=6.5,web=2.5)
# End grille overlaps portal opening; remove it for bearings, shaft collars and pins.
end_poly=[(-79,0),(79,0),(84,5),(84,140),(69,156),(-69,156),(-84,140),(-84,5)]
end=panel("R04_END_HONEYCOMB",end_poly,END_SCREWS,inset=5.0)
# -------------------------- geometry checks -------------------------------
parts=[
("01_R04_Reinforced_Skid",base,1),("02_R04_End_Portal",frame,2),
("03_R04_Tie_Rail",rail,8),("04_R04_Side_Honeycomb",side,2),
("05_R04_Roof_Honeycomb",top,1),("06_R04_Bevel_Honeycomb",shoulder,2),
("07_R04_End_Honeycomb",end,2),("08_R04_AI_Pulse_Nameplate",badge,2)]
def validate(o):
    bm=bmesh.new();bm.from_mesh(o.data);bad=sum(not e.is_manifold for e in bm.edges)
    pending=set(bm.verts);components=0
    while pending:
        components+=1;todo=[pending.pop()]
        while todo:
            for e in todo.pop().link_edges:
                for v in e.verts:
                    if v in pending:pending.remove(v);todo.append(v)
    vol=bm.calc_volume(signed=True)
    if bad: print("BAD EDGE DETAILS",o.name,[(tuple(e.verts[0].co),tuple(e.verts[1].co),len(e.link_faces)) for e in bm.edges if not e.is_manifold][:20],flush=True)
    bm.free()
    if bad or components!=1 or vol<=0:raise RuntimeError(f"{o.name} invalid: {bad} bad edges {components} shells {vol} vol")
    print(f"VALIDATED {o.name}, {vol:.2f} mm^3",flush=True);return round(vol,3)
report={"revision":"R04","interface":"R03","r03_loaded":bool(motor_scene),
        "qualification":"Nominal geometry and topology only; no FEA, physical fit, operating-speed or containment rating.",
        "outer_dimensions_mm":[BASE_MAX_X-BASE_MIN_X,185.65,FRAME_Z_MAX+PANEL_T-(MOTOR_BASE_BOTTOM-BASE_T)],
        "register_radial_clearance_mm":REGISTER_RADIAL_GAP,"register_axial_shim_mm":REGISTER_AXIAL_SHIM,
        "parts":[]}
for name,o,qty in parts:report["parts"].append({"name":name,"quantity":qty,"volume_mm3":validate(o),"hex_openings":o.get("hex_openings",0)})
# ------------------------ assemble housing -------------------------
# local frame plane coords (transverse, vertical, inward); basis maps onto world.
def basis(x,y,z,t):
    m=Matrix((Vector(x),Vector(y),Vector(z))).transposed().to_4x4();m.translation=Vector(t);return m
def duplicate(src,name,transform,c):
    o=src.copy();o.data=src.data;o.name=name;c.objects.link(o)
    o.matrix_world=transform@src.matrix_world;return o
duplicate(base,"R04 REINFORCED SKID",Matrix.Translation((0,0,MOTOR_BASE_BOTTOM)),frame_col)
# +X into motor on generator side, -X into motor on drive side.
duplicate(frame,"GENERATOR END PORTAL",basis((0,1,0),(0,0,1),(1,0,0),(LEFT_OUT,0,0)),frame_col)
duplicate(frame,"DRIVE END PORTAL",basis((0,-1,0),(0,0,1),(-1,0,0),(RIGHT_OUT,0,0)),frame_col)
for i,(y,z,a) in enumerate(rail_specs):
    m=Matrix.Translation((X_CENTER,y,z))@Matrix.Rotation(a,4,"X")
    duplicate(rail,f"STRUCTURAL TIE RAIL {i+1:02}",m,rail_col)
# Panel frame: local +Z always points OUT; front/outward face is at PANEL_T.
for sign,col in ((-1,side_near),(1,side_far)):
    m=basis((-sign,0,0),(0,0,1),(0,sign,0),(X_CENTER,sign*88,SIDE_Z_C))
    duplicate(side,f"{'FRONT' if sign==-1 else 'REAR'} SIDE VENT",m,col)
    m2=basis((-sign,0,0),(0,0,1),(0,sign,0),(X_CENTER,sign*(88+PANEL_T),BADGE_Z))
    duplicate(badge,f"{'FRONT' if sign==-1 else 'REAR'} AI PULSE MOTOR",m2,col)
duplicate(top,"TOP SERVICE VENT",Matrix.Translation((X_CENTER,0,160)),roof_col)
for sign in(-1,1):
    normal=Vector((0,sign/math.sqrt(2),1/math.sqrt(2)))
    along=Vector((0,1/math.sqrt(2),-sign/math.sqrt(2)))
    # X cross along = outward normal for both sides after flipping X when needed.
    xaxis=along.cross(normal)
    m=basis(xaxis,along,normal,(X_CENTER,sign*81,151))
    duplicate(shoulder,f"{'FRONT' if sign==-1 else 'REAR'} SHOULDER VENT",m,roof_col)
duplicate(end,"GENERATOR REMOVABLE END GRILLE",basis((0,-1,0),(0,0,1),(-1,0,0),(LEFT_OUT,0,0)),end_left)
duplicate(end,"DRIVE REMOVABLE END GRILLE",basis((0,1,0),(0,0,1),(1,0,0),(RIGHT_OUT,0,0)),end_right)

# Visible fastener head references aligned to actual panel and structural holes.
def screw_head(name,p,axis,d=6):
    return cyl(name,d,1.6,p,axis=axis,c=references,m=METAL,n=32)
for sign in(-1,1):
    for x,z in SIDE_SCREWS:
        screw_head("M3 side screw",(X_CENTER-sign*x,sign*(88+PANEL_T+.7),z+SIDE_Z_C),(0,sign,0))
    for x in(-43,43):
        screw_head("M3 badge screw",(X_CENTER-sign*x,sign*(88+PANEL_T+3+.7),BADGE_Z),(0,sign,0))
    for y,z in END_SCREWS:
        screw_head("M3 grille screw",(LEFT_OUT-PANEL_T-.7 if sign==-1 else RIGHT_OUT+PANEL_T+.7,sign*y,z),(sign,0,0))
    for x in PANEL_BOLT_X:
        screw_head("M3 roof screw",(X_CENTER+x,sign*60,160+PANEL_T+.7),(0,0,1))
    for x in PANEL_BOLT_X:
        screw_head("M3 shoulder screw",(X_CENTER+x,sign*(81+(PANEL_T+.7)/math.sqrt(2)),151+(PANEL_T+.7)/math.sqrt(2)),(0,sign/math.sqrt(2),1/math.sqrt(2)))
# Head references are visual only; hardware is not part of print mesh.

# R04 structural supports must remain free of all R03 components except intended
# contact interfaces and captured plate rim. Check actual assembly BVH collisions:
# BVH face overlap can report touching edges, so report candidates, not proof of fit.
bpy.context.view_layer.update()
from mathutils.bvhtree import BVHTree
def bvh(o):
    me=o.data;me.calc_loop_triangles()
    vs=[o.matrix_world@v.co for v in me.vertices];fs=[tuple(t.vertices) for t in me.loop_triangles]
    return BVHTree.FromPolygons(vs,fs,all_triangles=True,epsilon=0)
def bounds(o):
    pts=[o.matrix_world@Vector(p) for p in o.bound_box]
    return [(min(p[k] for p in pts),max(p[k] for p in pts)) for k in range(3)]
def bbox_overlap(a,b):
    return all(min(x[1],y[1])-max(x[0],y[0])>0.0005 for x,y in zip(a,b))
if motor_scene:
    motor_objects=[o for c in motor_cols for o in c.all_objects if o.type=="MESH"]
    watched=[o for c in(frame_col,rail_col,side_near,side_far,roof_col,end_left,end_right) for o in c.objects if o.type=="MESH"]
    motor_bounds={o:bounds(o) for o in motor_objects};hits=[]
    for a in watched:
        ab=bounds(a);cands=[o for o in motor_objects if bbox_overlap(ab,motor_bounds[o])]
        if not cands:continue
        av=bvh(a)
        for b in cands:
            if av.overlap(bvh(b)):hits.append((a.name,b.name))
    report["r03_surface_intersection_candidates"]=hits
    print("R03 surface intersections:",hits,flush=True)

# Separate print scene: bed orient; no assembly position baked into STL.
print_scene=bpy.data.scenes.new("AI Pulse Motor | R04 PRINT PARTS");units(print_scene)
pc=collection("R04 | print all parts individually",print_scene);print_objs=[]
for i,(name,o,qty) in enumerate(parts):
    me=o.data.copy();me.transform(o.matrix_world)
    lo=Vector(tuple(min(v.co[k] for v in me.vertices) for k in range(3)))
    hi=Vector(tuple(max(v.co[k] for v in me.vertices) for k in range(3)))
    me.transform(Matrix.Translation((-(lo.x+hi.x)/2,-(lo.y+hi.y)/2,-lo.z)));me.update()
    po=bpy.data.objects.new(f"{name}__QTY_{qty}",me);pc.objects.link(po)
    po.location=((i%3)*205,(i//3)*205,0)
    po["quantity"]=qty;po["print_dimensions_mm"]=tuple(round(hi[k]-lo[k],3) for k in range(3))
    report["parts"][i]["print_dimensions_mm"]=list(po["print_dimensions_mm"])
    print_objs.append((name,po,qty))
for o in list(templates.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.data.collections.remove(templates)
if temp.objects:raise RuntimeError("Temporary geometry remains")
bpy.data.collections.remove(temp)

# Service scene shares the mechanism and structural skeleton; covers removed
# on viewer-facing side plus top. No destructive changes to R03.
service=bpy.data.scenes.new("AI Pulse Motor | R04 OPEN SERVICE");units(service)
for c in motor_cols+[frame_col,rail_col,side_far,end_left]:service.collection.children.link(c)
def render_setup(sc,at,target,scale):
    cd=bpy.data.cameras.new(sc.name+" camera");cam=bpy.data.objects.new(sc.name+" camera",cd)
    sc.collection.objects.link(cam);cam.location=at
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cd.type="ORTHO";cd.ortho_scale=scale;cd.clip_end=2000;sc.camera=cam
    sc.render.engine="BLENDER_WORKBENCH";sc.render.resolution_x=1600;sc.render.resolution_y=1250
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG"
    sh=sc.display.shading;sh.light="STUDIO";sh.color_type="MATERIAL";sh.show_shadows=True
    sh.show_cavity=True;sh.cavity_type="BOTH";sh.show_specular_highlight=True;sh.background_type="WORLD"
render_setup(scene,(236,-305,236),(X_CENTER,0,75),335)
render_setup(service,(190,-320,220),(X_CENTER,0,67),335)
scene["R04_design_report"]=json.dumps(report)
text=bpy.data.texts.new("READ_ME_R04")
text.write("R04 EXOSKELETON | CLOSED HOUSING / OPEN SERVICE / PRINT PARTS\n"
           "Retain R03 internals. Removable honeycomb cover panels; 8 structural rails.\n"
           "Prototype only: honeycomb is not validated fragment containment. Read README.\n")
bpy.context.window.scene=scene;bpy.ops.object.select_all(action="DESELECT")
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type=="VIEW_3D":
            sp=a.spaces.active;sp.clip_start=.01;sp.clip_end=5000;sp.shading.type="SOLID";sp.shading.color_type="MATERIAL"
            sp.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_location=(X_CENTER,0,75);sp.region_3d.view_distance=315;sp.region_3d.view_perspective="ORTHO"

def export_stl(o,path):
    me=o.data;me.calc_loop_triangles();triangles=[]
    for tri in me.loop_triangles:
        v=[me.vertices[i].co for i in tri.vertices]
        if len({tuple(a) for a in v})!=3:continue
        n=(v[1]-v[0]).cross(v[2]-v[0]).normalized();triangles.append((n,v))
    with path.open("wb") as f:
        f.write(b"AI PULSE MOTOR R04 | millimetres".ljust(80,b"\0"))
        f.write(struct.pack("<I",len(triangles)))
        for n,v in triangles:f.write(struct.pack("<12fH",*n,*v[0],*v[1],*v[2],0))

if arg("--out"):
    out=Path(arg("--out")).resolve();out.mkdir(parents=True,exist_ok=True);(out/"STL").mkdir(exist_ok=True)
    for name,o,qty in print_objs:export_stl(o,out/"STL"/f"{name}_QTY{qty}.stl")
    (out/"R04_design_report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    with (out/"R04_BOM.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["Item","Quantity","Specification / note"])
        for name,o,q in print_objs:w.writerow([name,q,"Printed polymer; verify material, fit and load"])
        w.writerows([["M4 heat-set inserts",16,"Provisional 5.4 mm pocket, 8 mm deep; verify chosen insert"],
          ["M4 rail bolts",16,"M4 x 18 mm nominal; verify insert engagement"],["M4 base/portal bolts",8,"Through bolts and washers/nuts; verify length"],
          ["M3 heat-set inserts",40,"24 in rails + 16 in end portals; provisional 4.5 x 5 mm"],
          ["M3 panel screws",40,"M3 x 8 mm nominal; confirm fit"],
          ["M3 badge fasteners",4,"M3 through bolts/nuts or short screws with suitable thread engagement"],
          ["Register shims",6,"fit shimmed three-point stator rim registers per actual fit"],
          ["R03 motor assembly",1,"Original 32 coils / 64 magnets; unchanged"],
          ["Suitable independent containment",1,"Required before powered operation; printed vents are not containment"]])
    (out/"README_R04.md").write_text(f"""# AI PULSE MOTOR — R04 EXOSKELETON

Designed as a modular bolt-together housing around the **R03** motor. The
original R03 rotor, coils, stator plates, bearings and 119 x 156 mm base are
preserved. The enclosure is a separate mechanical revision, not a motor redesign.

## Architecture
- 8 mm skid with R03 chassis hole pattern plus end-frame and external mount holes.
- Two 10 mm structural portals, each with three integral rim register braces
  and locating lips around the R03 140 mm stator. Radial clearance {REGISTER_RADIAL_GAP}
  mm; axial shim gap {REGISTER_AXIAL_SHIM} mm nominal. Fit shims after measuring.
- Eight 12 x 12 mm longitudinal tie beams fixed with M4 hardware.
- Individual 4 mm honeycomb side, roof, chamfer and end panels. Nominal cell
  opening {HEX_FLATS} mm across flats and {HEX_WEB} mm web; shoulders use 6.5 mm cells.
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
""",encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"AI_Pulse_Motor_Housing_R04.blend"))
    if "--render" in args:
        for sc,fn in [(scene,"R04_Closed_Preview.png"),(service,"R04_Service_Preview.png")]:
            bpy.context.window.scene=sc;sc.render.filepath=str(out/fn);bpy.ops.render.render(write_still=True)
        bpy.context.window.scene=scene
