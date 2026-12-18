"""AI Pulse Motor R06 — parametric direct-wound drive electromagnet.
Blender 4.3+: blender -b -t 4 -P AI_Pulse_Motor_Drive_Coil_R06.py -- --out R06_build
All geometric coordinates in millimetres. Scene units = mm. STL coordinates = mm.
R05 electrical concept; not an electrically or mechanically qualified assembly.
"""
import bpy, bmesh, math, csv, json, argparse, sys, struct
from mathutils import Vector, Matrix
from pathlib import Path
from math import sin, cos, pi, sqrt
p=argparse.ArgumentParser()
p.add_argument('--out',default='R06_build')
p.add_argument('--no-render',action='store_true')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT=Path(args.out).absolute(); OUT.mkdir(parents=True,exist_ok=True)
STL=OUT/'STL'; STL.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene; scene.name='01 | Detailed drive coil'
def setup(s):
    s.unit_settings.system='METRIC'; s.unit_settings.scale_length=.001
    s.unit_settings.length_unit='MILLIMETERS'
    s.render.engine='BLENDER_WORKBENCH'
    s.render.resolution_x=1600; s.render.resolution_y=1100; s.render.resolution_percentage=100
    sh=s.display.shading; sh.light='STUDIO'; sh.studiolight_rotate_z=.4
    sh.color_type='MATERIAL'; sh.show_shadows=True; sh.show_cavity=True
    sh.cavity_type='BOTH'; sh.curvature_ridge_factor=1.2; sh.curvature_valley_factor=.8
    sh.show_specular_highlight=True; sh.background_type='WORLD'
    s.world=bpy.data.worlds.new(s.name+' background'); s.world.color=(.065,.075,.09)
    s.render.image_settings.file_format='PNG'
    s.view_settings.view_transform='Standard'
setup(scene)
def mat(name,c,metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*c,1)
    m.use_nodes=True; n=m.node_tree.nodes.get('Principled BSDF'); n.inputs['Base Color'].default_value=(*c,1); n.inputs['Metallic'].default_value=metal
    n.inputs['Roughness'].default_value=.32
    return m
STEEL=mat('ER70S-6 | steel rod',(.43,.48,.54),.75)
INS=mat('Individual rod electrical insulation',(.14,.22,.29))
WRAP=mat('Dielectric tape | 0.25 mm',(.94,.72,.24))
COPPER=mat('Enamelled copper | 30 AWG',(.76,.29,.095),.75)
COPPER2=mat('Copper | alternating layer',(.88,.39,.13),.75)
POLY=mat('Printed polymer | deep navy',(.055,.12,.19))
RETAIN=mat('Printed retainer | teal',(.06,.43,.46))
MAG=[mat('NdFeB | nickel plating A',(.76,.8,.85),.9),mat('NdFeB | nickel plating B',(.52,.58,.65),.9)]
ROTOR=mat('Rotor reference | graphite',(.19,.23,.28))
OLD=mat('R03 envelope reference',(.25,.31,.36))
RED=mat('Air gap witness | orange',(.96,.27,.07))
def collection(name,parent):
    c=bpy.data.collections.new(name); parent.children.link(c); return c
assembly=collection('DRIVE COIL | complete module',scene.collection)
corecol=collection('01 | 37 individually insulated rods',assembly)
wrapcol=collection('02 | dielectric wrap',assembly)
windcol=collection('03 | 14 winding layers / 1310 turns',assembly)
leadcol=collection('04 | interlayer links + lead-outs',assembly)
printcol=collection('05 | printable flange + carrier + cap',assembly)
magcol=collection('06 | four backing magnets',assembly)
def mesh_obj(name,verts,faces,col,material):
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
    bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(mesh); bm.free()
    obj=bpy.data.objects.new(name,mesh); col.objects.link(obj)
    if material: mesh.materials.append(material)
    return obj
def move_to(obj,col):
    for c in list(obj.users_collection): c.objects.unlink(obj)
    col.objects.link(obj)
def cyl(name,r,length,at,axis,col,material,n=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=length)
    o=bpy.context.object; o.name=name; move_to(o,col)
    o.matrix_world=Matrix.Translation(Vector(at))@Vector(axis).to_track_quat('Z','Y').to_matrix().to_4x4()
    if material:o.data.materials.append(material)
    bpy.context.view_layer.update()
    return o
def box(name,lo,hi,col,material):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o=bpy.context.object; o.name=name; move_to(o,col)
    o.dimensions=Vector(hi)-Vector(lo); o.location=(Vector(lo)+Vector(hi))/2
    bpy.context.view_layer.update(); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if material:o.data.materials.append(material)
    return o
def prism(name,contour,x0,x1,col,material):
    n=len(contour); v=[(x,y,z) for x in (x0,x1) for y,z in contour]
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh_obj(name,v,f,col,material)
def tube(name,outer,inner,x0,x1,col,material):
    n=len(outer); assert n==len(inner)
    v=[(x,y,z) for x in (x0,x1) for contour in (outer,inner) for y,z in contour]
    f=[]
    for i in range(n):
        j=(i+1)%n
        f.extend([(i,j,2*n+j,2*n+i),(n+i,3*n+i,3*n+j,n+j),
                  (i,n+i,n+j,j),(2*n+i,2*n+j,3*n+j,3*n+i)])
    return mesh_obj(name,v,f,col,material)
def circle(r,n=96,center=(0,0)):
    return [(center[0]+r*cos(2*pi*i/n),center[1]+r*sin(2*pi*i/n)) for i in range(n)]
def boolean(a,b,op='DIFFERENCE'):
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); a.select_set(True); bpy.context.view_layer.objects.active=a
    m=a.modifiers.new(op,'BOOLEAN'); m.operation=op; m.solver='EXACT'; m.object=b
    bpy.ops.object.modifier_apply(modifier=m.name); bpy.data.objects.remove(b,do_unlink=True)
def drill(obj,r,length,at,axis):
    boolean(obj,cyl('tool',r,length,at,axis,printcol,None))
def curve(name,points,r,col,material):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.resolution_u=1; c.bevel_depth=r; c.bevel_resolution=1; c.use_fill_caps=True
    spl=c.splines.new('POLY'); spl.points.add(len(points)-1)
    spl.points.foreach_set('co',[v for xyz in points for v in (*xyz,1)])
    o=bpy.data.objects.new(name,c); col.objects.link(o); c.materials.append(material)
    return o
D=1.5875; COAT=.01; pitch=D+2*COAT; wrap=.25; wire=.28; layers=14; coreL=40
# Rounded offset of the hexagonal convex hull of the 37 rod centre positions.
def rounded_hex(r,seg=8):
    pts=[]
    for i in range(6):
        angle=i*pi/3; cy=3*pitch*cos(angle); cz=3*pitch*sin(angle)
        for j in range(seg+1):
            a=angle-pi/6+j*pi/(3*seg)
            pts.append((cy+r*cos(a),cz+r*sin(a)))
    return pts
# Hex packing uses axial lattice coordinates, 1 + 6 + 12 + 18.
idx=0; rods=[]
for q in range(-3,4):
    for r in range(-3,4):
        if max(abs(q),abs(r),abs(q+r))>3: continue
        y=pitch*(q+r/2); z=pitch*sqrt(3)/2*r; idx+=1
        rod=cyl(f'Core rod {idx:02d} | Ø1.5875 × 40',D/2,40,(20,y,z),(1,0,0),corecol,STEEL,48)
        rods.append(rod)
        tube(f'Insulating sleeve {idx:02d}',circle(D/2+COAT,48,(y,z)),circle(D/2,48,(y,z)),.08,39.92,corecol,INS)
assert idx==37
r0=pitch/2
tape=tube('Conformal dielectric wrap | 0.25 radial',rounded_hex(r0+wrap),rounded_hex(r0),3.4,36.6,wrapcol,WRAP)
# One explicit helix per layer; equally spaced axial turns, direction alternates.
# Path follows rounded hex perimeter rather than circular bobbin, with arc-length parameterization.
winding=[]; total_length=0.; ends=[]; turns=[94]*8+[93]*6
for k,nturn in enumerate(turns):
    outline=rounded_hex(r0+wrap+(k+.5)*wire,8)
    outline.append(outline[0]); seglen=[math.dist(a,b) for a,b in zip(outline,outline[1:])]
    cum=[0.]
    for L in seglen:cum.append(cum[-1]+L)
    perimeter=cum[-1]; st=3.64 if k%2==0 else 36.36; en=36.36 if k%2==0 else 3.64
    points=[]
    for j in range(nturn):
        for i,(y,z) in enumerate(outline[:-1]):
            points.append((st+(en-st)*(j+cum[i]/perimeter)/nturn,y,z))
    points.append((en,*outline[0]))
    total_length+=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
    o=curve(f'Layer {k+1:02d} | {nturn} turns',points,wire/2,windcol,COPPER if k%2 else COPPER2); o['turn_count']=nturn; winding.append(o)
    ends.append((points[0],points[-1]))
for k in range(layers-1):
    a=ends[k][1]; b=ends[k+1][0]
    total_length+=math.dist(a,b); curve(f'Interlayer link {k+1:02d}',[a,b],wire/2,leadcol,COPPER)
# The actual winding is schematic at its start/end feedthroughs; no claimed fabrication routing.
curve('Start lead | illustrative routing',[ends[0][0],(3.55,7.2,0.0),(2.5,7.5,-.8),(1.1,7.5,-.8),(1.1,8.6,-2.8),(1.1,12,-6)],wire/2,leadcol,COPPER)
curve('Finish lead | illustrative routing',[ends[-1][1],(3.55,9.3,-2.2),(2.5,9.3,-2.2),(1.1,9.3,-2.2),(1.1,12,-5)],wire/2,leadcol,COPPER)
# End flange is also the mounting foot. Retainer cap traps the four rear discs.
AF=10.8; boreR=AF/sqrt(3)
hex_bore=[(boreR*cos(i*pi/3),boreR*sin(i*pi/3)) for i in range(6)]
def flange(name,x0,x1,footx1):
    # build one intersecting solid from disc + flat D base + extended mounting foot
    o=prism(name,circle(11),x0,x1,printcol,POLY)
    boolean(o,box('D base',(x0-.01,-10.5,-13),(x1+.01,10.5,-8),printcol,None),'UNION')
    boolean(o,box('Integrated mounting foot',(x0,-10.5,-13),(footx1,10.5,-10.25),printcol,None),'UNION')
    return o
front=flange('P01 | front flange / mounting foot',1.5,3.5,8.5)
boolean(front,prism('hex bore',hex_bore,1.0,4.0,printcol,None))
for y in (-7.,7.):drill(front,1.65,10,(5.75,y,-12),(0,0,1))
for y,z in ((7.5,-.8),(9.3,-2.2)):drill(front,.65,6,(2.5,y,z),(1,0,0))
rear=flange('P02 | rear flange / magnet carrier / mounting foot',36.5,38.5,43.5)
boolean(rear,prism('carrier shell',circle(11),38.1,52.4,printcol,None),'UNION')
boolean(rear,prism('hex bore',hex_bore,36.0,40.02,printcol,None))
drill(rear,7.65,12.8,(46.4,0,0),(1,0,0))
holes=[(9.35*cos(a*pi/180),9.35*sin(a*pi/180)) for a in (90,210,330)]
for y,z in holes:drill(rear,.85,5.7,(50.0,y,z),(1,0,0))
for y in (-7.,7.):drill(rear,1.65,10,(40.5,y,-12),(0,0,1))
cap=prism('P03 | rear magnet retaining cap',circle(11),52.4,54.6,printcol,RETAIN)
drill(cap,5.5,4,(53.5,0,0),(1,0,0))
for y,z in holes:drill(cap,1.1,5,(53.5,y,z),(1,0,0))
magnets=[]
for k in range(4):
    o=cyl(f'Magnet {k+1} | NdFeB Ø15 × 3',7.5,3,(41.5+3*k,0,0),(1,0,0),magcol,MAG[k%2],96)
    magnets.append(o)
# A separate fit coupon allows actual printed bore calibration before winding the coil.
couponcol=collection('Fit coupon | separate printable calibration part',scene.collection)
coupon=box('P04 | hex bore fit coupon',(0,-10,-28),(3,10,28),couponcol,RETAIN)
for z,af in ((-18,10.6),(0,10.8),(18,11.0)):
    r=af/sqrt(3)
    boolean(coupon,prism('hex cutter',[(r*cos(i*pi/3),z+r*sin(i*pi/3)) for i in range(6)],-1,4,couponcol,None))
# Export and objectively validate each print solid; rotate X extrusion to print Z.
def export_stl(obj,filename):
    bpy.context.view_layer.update()
    bm=bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    nonmanifold=sum(not e.is_manifold for e in bm.edges)
    unseen=set(bm.verts); components=0
    while unseen:
        stack=[unseen.pop()]; components+=1
        while stack:
            v=stack.pop()
            for e in v.link_edges:
                u=e.other_vert(v)
                if u in unseen: unseen.remove(u); stack.append(u)
    volume=bm.calc_volume(signed=True)
    if nonmanifold or components!=1 or volume<=0:
        raise RuntimeError(f'Invalid print {obj.name}: nm={nonmanifold} comp={components} vol={volume}')
    bmesh.ops.triangulate(bm,faces=list(bm.faces)); m=Matrix.Rotation(-pi/2,4,'Y')@obj.matrix_world
    coords=[m@v.co for v in bm.verts]
    low=Vector(tuple(min(v[k] for v in coords) for k in range(3))); hi=Vector(tuple(max(v[k] for v in coords) for k in range(3)))
    shift=Vector((-(low.x+hi.x)/2,-(low.y+hi.y)/2,-low.z))
    with (STL/filename).open('wb') as f:
        f.write(b'AI Pulse Motor R06 | mm'.ljust(80,b'\0')); f.write(struct.pack('<I',len(bm.faces)))
        for face in bm.faces:
            a,b,c=[m@v.co+shift for v in face.verts]; normal=(b-a).cross(c-a).normalized()
            f.write(struct.pack('<12fH',*normal,*a,*b,*c,0))
    count=len(bm.faces); bm.free()
    return dict(file=filename,nonmanifold_edges=nonmanifold,components=components,volume_mm3=round(volume,3),triangles=count,print_size_mm=[round(v,3) for v in hi-low])
print_parts=[(front,'P01_Front_Flange.stl'),(rear,'P02_Rear_Magnet_Carrier.stl'),(cap,'P03_Retaining_Cap.stl'),(coupon,'P04_Hex_Bore_Fit_Coupon.stl')]
validation=[export_stl(o,f) for o,f in print_parts]
# Coupon is shown only in its own scene.
couponcol.objects.unlink(coupon)
print_scene=bpy.data.scenes.new('04 | Printable parts'); setup(print_scene)
pc=collection('Print kit / native orientation',print_scene.collection)
for (o,f) in print_parts:
    ob=o.copy(); ob.data=o.data.copy(); pc.objects.link(ob)
    m=Matrix.Rotation(-pi/2,4,'Y')@o.matrix_world
    verts=[m@v.co for v in ob.data.vertices]
    low=Vector(tuple(min(v[k] for v in verts) for k in range(3))); hi=Vector(tuple(max(v[k] for v in verts) for k in range(3)))
    loc=(len(pc.objects)-1)*37 if len(pc.objects)<4 else 130
    ob.matrix_world=Matrix.Translation(Vector((loc-(low.x+hi.x)/2,-(low.y+hi.y)/2,-low.z)))@m
bpy.data.objects.remove(coupon,do_unlink=True)
# Exploded view: deliberately separated subassemblies, full winding retained.
exp=bpy.data.scenes.new('02 | Exploded construction'); setup(exp)
ec=collection('Exploded parts',exp.collection)
def copy_shift(o,delta,col):
    n=o.copy(); col.objects.link(n); n.matrix_world=Matrix.Translation(Vector(delta))@o.matrix_world
    return n
for o in corecol.objects:copy_shift(o,(0,0,0),ec)
for o in wrapcol.objects:copy_shift(o,(0,0,23),ec)
for o in windcol.objects:copy_shift(o,(0,0,23),ec)
copy_shift(front,(-12,0,0),ec); copy_shift(rear,(13,0,0),ec)
for k,o in enumerate(magnets):copy_shift(o,(34+5*k,0,0),ec)
copy_shift(cap,(65,0,0),ec)
# Eight-module clearance study. Rotor reference only: no new housing or stator claims.
fit=bpy.data.scenes.new('03 | Eight-pole fit study'); setup(fit)
fc=collection('R06 array | exact module instances',fit.collection)
bpy.context.window.scene=fit
for k in range(8):
    ang=k*pi/4
    inst=bpy.data.objects.new(f'Drive coil {k+1} | radial',None); fc.objects.link(inst)
    inst.instance_type='COLLECTION'; inst.instance_collection=assembly
    inst.matrix_world=Matrix.Translation(Vector((38.75*cos(ang),38.75*sin(ang),0)))@Matrix.Rotation(ang,4,'Z')
ref=collection('R03 rotor + old 140 mm stator outline | references',fit.collection)
# Rotor facets clipped to r=37 at each pole, axial width 19 reference.
contour=[]
for k in range(192):
    a=2*pi*k/192; nearest=round(a/(pi/4))*pi/4
    r=min(38.1,37/cos(a-nearest)); contour.append((r*cos(a),r*sin(a)))
rotor=prism('R03 rotor outline | reference',contour,-9.5,9.5,ref,ROTOR)
rotor.matrix_world=Matrix.Rotation(-pi/2,4,'Y')
boolean(rotor,cyl('axle bore',1.5,22,(0,0,0),(0,0,1),ref,None))
cyl('3 mm stainless axle reference',1.5,55,(0,0,0),(0,0,1),ref,STEEL)
# Prism local yz -> world plane axes: world x=-z, y=y after rotation.
for k in range(8):
    a=k*pi/4; ax=(cos(a),sin(a),0)
    # visually represented flush faces; pocket subtraction prevents overlapping solid.
    cutter=cyl('rotor pocket cutter',7.55,6.5,(34*ax[0],34*ax[1],0),ax,ref,None)
    boolean(rotor,cutter)
    for j in range(2):
        o=cyl(f'Rotor pole {k+1} disc {j+1}',7.5,3,((32.5+3*j)*ax[0],(32.5+3*j)*ax[1],0),ax,ref,MAG[j],64)
# Thin ring at old stator radius as reference, below the coil feet.
old=tube('Old R03 plate outline Ø140 — reference only',circle(70,192),circle(69.2,192),-16,-15.5,ref,OLD)
old.matrix_world=Matrix.Rotation(-pi/2,4,'Y')
new=tube('Proposed minimum envelope Ø200 — reference only',circle(100,256),circle(99.3,256),-16,-15.5,ref,RETAIN)
new.matrix_world=Matrix.Rotation(-pi/2,4,'Y')
# Convert the full fit scene to the horizontal-shaft orientation.
fit_rotation=Matrix.Rotation(pi/2,4,'X')
for o in list(fc.objects)+list(ref.objects):
    o.matrix_world=fit_rotation@o.matrix_world
# Camera setup.
def camera(s,look,offset,scale):
    bpy.context.window.scene=s
    c=bpy.data.cameras.new('Inspection camera'); o=bpy.data.objects.new('Inspection camera',c); s.collection.objects.link(o)
    o.location=Vector(look)+Vector(offset); o.rotation_euler=(Vector(look)-o.location).to_track_quat('-Z','Y').to_euler(); c.type='ORTHO'; c.ortho_scale=scale; c.clip_end=10000; s.camera=o
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                a.spaces.active.region_3d.view_location=Vector(look); a.spaces.active.region_3d.view_distance=scale
                a.spaces.active.region_3d.view_rotation=o.rotation_euler.to_quaternion()
                a.spaces.active.clip_end=10000
                a.spaces.active.shading.color_type='MATERIAL'
camera(scene,(26,0,-.5),(-76,-105,65),69)
camera(exp,(53,0,9),(-65,-155,85),152)
camera(fit,(0,0,0),(55,-235,130),235)
fit.render.resolution_x=1200; fit.render.resolution_y=1200
camera(print_scene,(68,0,6),(35,-120,105),184)
# Report includes assumptions and precise geometry.
bare=7*D; coated=6*pitch+pitch; maxOD=coated+2*wrap+2*layers*wire; afWrap=6*pitch*cos(pi/6)+pitch+2*wrap
max_r=math.hypot(38.75+54.6,11)
report={
 'revision':'R06','based_on':'R05 direct-wound option B; commits 93ccc54b and R03/R04 references',
 'units':'mm unless stated','core':{'rod_count':37,'rod_diameter':D,'rod_length':40,'assumed_insulation_radial':COAT,'coated_pitch':pitch,'bare_corner_envelope':bare,'coated_corner_envelope':coated,'wrapped_AF':afWrap,'flange_bore_AF':AF},
 'winding':{'layers':14,'turns_per_layer':turns,'total_turns':sum(turns),'assumed_wire_OD':wire,'winding_window':33,'max_corner_envelope':maxOD,'explicit_polyline_wire_m_excluding_leadouts':round(total_length/1000,3),'estimated_DCR_20C_ohm_excluding_leads':round(total_length/1000*103.7/304.8,2),'R05_nominal_wire_m':62.2,'R05_nominal_DCR_20C_ohm':21.1},
 'mounting':{'foot_bottom_z':-13,'M3_hole_diameter':3.3,'front_hole_x':5.75,'rear_hole_x':40.5,'hole_y':[-7,7],'rear_magnet_well_D':15.3,'magnet_count':4,'magnet_D':15,'magnet_thickness':3,'stack_length':12,'magnet_stack_x':[40,52],'cap_x':[52.4,54.6],'cap_axial_allowance':.4,'cap_screws':'3 × M2 (pilot Ø1.7, cap clearance Ø2.2); length selected after physical fit'},
 'integration':{'rotor_face_radius':37,'core_face_radius':38.75,'aligned_face_gap':1.75,'R03_swept_clearance_reference':.65,'module_length':54.6,'max_radial_envelope_diameter':round(max_r*2,2),'old_stator_OD':140,'new_reference_OD':200,'status':'fit study only; new stator, bearing support, enclosure and balancing required'},
 'stl_mesh_validation':validation,'qualification':'Unvalidated prototype; dielectric, thermal, magnetic, dynamic and fastener retention checks outstanding. Print and measure coupon first. No RPM/current rating.'}
(OUT/'R06_design_report.json').write_text(json.dumps(report,indent=2))
with (OUT/'R06_BOM.csv').open('w',newline='') as f:
    w=csv.writer(f); w.writerow(['Item','Description','Per coil','Eight coils','Notes'])
    w.writerows([['Core rod','ER70S-6 TIG Ø1.5875 ×40 mm',37,296,'Individually electrically insulated'],
       ['Wire','30 AWG enamelled copper',round(total_length/1000,2),round(8*total_length/1000,2),'m excluding lead allowance and winding scrap'],
       ['Dielectric','0.25 mm radial wrap',1,8,'Actual measured thickness and thermal class TBD'],
       ['Back magnet','NdFeB Ø15×3 mm',4,32,'Backing stack polarity TBD; flush core interface'],
       ['P01','Front flange / integrated mount',1,8,'Printed'],['P02','Rear carrier / integrated mount',1,8,'Printed'],
       ['P03','Retaining cap',1,8,'Printed'],['P04','Fit coupon',1,1,'Print once per printer/material/process'],
       ['Hardware','M3 mounting screw',4,32,'Length TBD with stator plate'],['Hardware','M2 cap screw',3,24,'Length and thread engagement TBD']])
bpy.context.window.scene=scene
bpy.ops.object.select_all(action='DESELECT')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'AI_Pulse_Motor_Drive_Coil_R06.blend'),compress=True)
if not args.no_render:
    for s,name in ((scene,'R06_Drive_Coil_Detail.png'),(exp,'R06_Exploded_View.png'),(fit,'R06_Eight_Coil_Fit.png'),(print_scene,'R06_Print_Parts.png')):
        bpy.context.window.scene=s; s.render.filepath=str(OUT/name); bpy.ops.render.render(write_still=True)
print('R06 complete',json.dumps(report,indent=2))
