from PIL import Image,ImageDraw,ImageFont
from math import cos,sin,pi,sqrt,floor
from pathlib import Path
p=Path(__file__).resolve().parent.parent/'Drawings'/'Pulse_Electromagnet_Direct_Wound_Core.png'
W,H,S=1200,1500,2
im=Image.new('RGB',(W*S,H*S),'white'); d=ImageDraw.Draw(im)
NAVY='#142c3e'; MUTED='#526779'; EDGE='#263d50'; STEEL='#8196a5'; PLASTIC='#e3ebef'; COPPER='#c47c45'; INS='#f0be54'; MAG='#437caa'; GAP='#dae5ec'
def font(n,b=False):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n*S)
def t(x,y,s,n=22,b=False,c=NAVY,anchor='mm'):d.text((x*S,y*S),s,fill=c,font=font(n,b),anchor=anchor)
def e(x,y,r,c,o=EDGE,w=1):d.ellipse(tuple(v*S for v in (x-r,y-r,x+r,y+r)),fill=c,outline=o,width=w*S)
def rect(b,c,o=None,w=1):d.rectangle(tuple(v*S for v in b),fill=c,outline=o,width=w*S)
def line(pts,c=EDGE,w=2):d.line([(x*S,y*S) for x,y in pts],fill=c,width=w*S)
def poly(pts,c):d.polygon([(x*S,y*S) for x,y in pts],fill=c)
def dim(a,b,y,label):
    line([(a,y-8),(a,y+8)]);line([(b,y-8),(b,y+8)]);line([(a,y),(b,y)])
    line([(a+9,y-4),(a,y),(a+9,y+4)]);line([(b-9,y-4),(b,y),(b-9,y+4)])
    t((a+b)/2,y-14,label,20,True,anchor='ms')
def dv(x,y1,y2,label):
    line([(x-8,y1),(x+8,y1)]);line([(x-8,y2),(x+8,y2)]);line([(x,y1),(x,y2)])
    t(x+12,(y1+y2)/2,label,19,True,anchor='lm')
D=1.5875; r=D/2; wrap=.25; pitch=.28; axial=33; layers=14; wind=layers*pitch
N=floor(floor(axial/pitch)*layers*.8)
Dcore=7*D; Dwrap=Dcore+2*wrap; Dwind=Dwrap+2*wind
length=N*(18*D+2*pi*(r+wrap+wind/2))/1000
ohms=length*103.7/304.8
# Rounded hex is the convex hull of 6 outer rod centers + offset radius.
def rounded_hex(cx,cy,base,offset,c,scale):
    pts=[(cx+base*scale*cos(k*pi/3),cy+base*scale*sin(k*pi/3)) for k in range(6)]
    poly(pts,c)
    off=offset*scale
    for k in range(6):
        a=pts[k];b=pts[(k+1)%6]
        dx,dy=b[0]-a[0],b[1]-a[1]; le=sqrt(dx*dx+dy*dy); nx,ny=-dy/le*off,dx/le*off
        poly([(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)],c)
        e(a[0],a[1],off,c,c)
def rods(cx,cy,scale):
    for a in range(-3,4):
        for b in range(-3,4):
            if max(abs(a),abs(b),abs(a+b))<=3:
                e(cx+D*(a+b/2)*scale,cy+D*sqrt(3)/2*b*scale,r*scale,STEEL,'#3a5263',1)
t(600,41,'Pulse electromagnet — direct-wound core',34,True)
t(600,84,'Reduced plastic · 37 × 1/16-inch rods · same maximum winding envelope',20,False,MUTED)
t(55,141,'1   END SECTION — SAME SCALE',22,True,anchor='lm')
pa=20; cy=430; old=310; new=890
t(old,182,'Previous design',26,True); t(new,182,'Direct winding',26,True)
e(old,cy,11*pa,PLASTIC,EDGE,2);e(old,cy,10*pa,COPPER,EDGE,2);e(old,cy,7*pa,PLASTIC,EDGE,2)
Rhex=10.2/sqrt(3)*pa
poly([(old+Rhex*cos(k*pi/3),cy+Rhex*sin(k*pi/3)) for k in range(6)],GAP)
rods(old,cy,pa)
# flange behind the cross section
e(new,cy,11*pa,PLASTIC,EDGE,2)
# true rounded hex winding, layered contour
rounded_hex(new,cy,3*D,r+wrap+wind,EDGE,pa)
rounded_hex(new,cy,3*D,r+wrap+wind-.035,COPPER,pa)
for i in range(layers-1,0,-1):
    rounded_hex(new,cy,3*D,r+wrap+i*pitch,'#92522d',pa)
    rounded_hex(new,cy,3*D,r+wrap+i*pitch-.035,COPPER,pa)
rounded_hex(new,cy,3*D,r+wrap,INS,pa)
rounded_hex(new,cy,3*D,r,GAP,pa)
rods(new,cy,pa)
# annotation leader and dimension
t(old,681,'Ø14 mm rigid barrel',21,True);t(old,711,'936 turns · 49.4 m',21,False,MUTED)
t(new,681,'0.25 mm insulation wrap*',21,True);t(new,711,f'{N:,} turns · {length:.1f} m',21,False,MUTED)
line([(600,180),(600,742)],'#d8e1e8',2)
line([(55,754),(1145,754)],'#d8e1e8',2)
t(55,785,'2   LONGITUDINAL SECTION',22,True,anchor='lm')
scale=16; cy2=1030; mag0=120; mag1=mag0+6*scale; c0=mag1+1.75*scale; c1=c0+40*scale
s0=c0+1.5*scale;s1=c1-1.5*scale;w0=s0+2*scale;w1=s1-2*scale
hc=Dcore/2*scale; hi=Dwrap/2*scale; hw=Dwind/2*scale; hf=11*scale
rect((mag0,cy2-7.5*scale,mag1,cy2+7.5*scale),MAG,EDGE,2)
t((mag0+mag1)/2,cy2,'MAGNET',13,True,'white')
rect((c0,cy2-hc,c1,cy2+hc),STEEL,EDGE,2)
for yy in [-2,-1,0,1,2]:line([(c0+1,cy2+yy*25),(c1-1,cy2+yy*25)],'#a9bac5',1)
# wrap over active winding and through flange thickness.
for a,b in [(cy2-hi,cy2-hc),(cy2+hc,cy2+hi)]:rect((s0,a,s1,b),INS,'#a77a26',1)
for a,b in [(s0,w0),(w1,s1)]:
    rect((a,cy2-hf,b,cy2-hi),PLASTIC,EDGE,2);rect((a,cy2+hi,b,cy2+hf),PLASTIC,EDGE,2)
for a,b in [(cy2-hw,cy2-hi),(cy2+hi,cy2+hw)]:
    rect((w0,a,w1,b),COPPER,EDGE,2)
    for k in range(1,layers):
        yy=a+(b-a)*k/layers; line([(w0+1,yy),(w1-1,yy)],'#93502c',1)
dim(mag0,mag1,838,'6 mm');dim(c0,c1,838,'40 mm core')
dv(c1+25,cy2-hw,cy2+hw,'19.45 mm')
dim(w0,w1,1240,'33 mm winding window')
# gap callout below magnet, place in clear region
gm=(mag1+c0)/2;line([(gm,cy2+hc+5),(gm,1161),(130,1161)],MAG,2);t(130,1180,'Gap (verify)',18,True,MAG,anchor='lm')
t(120,cy2-7.5*scale-17,'Ø15',19,True,anchor='lm')
# metrics footer
line([(55,1280),(1145,1280)],'#d8e1e8',2)
for x,a,b in [(190,'Wire gauge','30 AWG'),(600,'Cold resistance',f'≈ {ohms:.1f} Ω'),(1000,'Turn increase','+40%')]:
    t(x,1309,a,19,False,MUTED);t(x,1349,b,31,True)
for x,col,name in [(85,STEEL,'Steel bundle'),(370,INS,'Insulation wrap'),(680,COPPER,'Copper'),(930,PLASTIC,'Flanges')]:
    rect((x,1390,x+19,1409),col,EDGE);t(x+28,1400,name,18,anchor='lm')
t(600,1444,'*Assumes 0.25 mm total wrap thickness and 0.28 mm coated wire OD; verify insulation rating.',18,False,MUTED)
t(600,1474,'Estimated 80% layer utilization. Confirm actual packing, winding tension and temperature on prototype.',17,False,MUTED)
im.resize((W,H),Image.Resampling.LANCZOS).save(p)
print(N,length,ohms,Dwind)
