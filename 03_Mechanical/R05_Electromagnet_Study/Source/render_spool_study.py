from PIL import Image,ImageDraw,ImageFont
from math import pi,sqrt,floor,cos,sin
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent/'Drawings'; OUT.mkdir(exist_ok=True)
S=2
NAVY='#142c3e'; MUTED='#506779'; EDGE='#2b4050'; STEEL='#778c9c'; PLASTIC='#e2e9ed'; COPPER='#c47c45'; GAP='#dbe6ef'; MAG='#437caa'
def canvas(w,h):
    im=Image.new('RGB',(w*S,h*S),'#ffffff'); return im,ImageDraw.Draw(im)
def F(size,bold=False): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',size*S)
def t(d,x,y,s,sz=22,bold=False,fill=NAVY,anchor='mm'):
    d.text((x*S,y*S),s,font=F(sz,bold),fill=fill,anchor=anchor)
def rect(d,b,fill,outline=None,width=1):
    d.rectangle(tuple(v*S for v in b),fill=fill,outline=outline,width=width*S)
def line(d,p,fill=EDGE,width=2):
    d.line([(x*S,y*S) for x,y in p],fill=fill,width=width*S)
def circ(d,x,y,r,fill,outline=EDGE,width=2):
    d.ellipse(tuple(v*S for v in (x-r,y-r,x+r,y+r)),fill=fill,outline=outline,width=width*S)
def poly(d,pts,fill,outline=EDGE,width=2):
    p=[(x*S,y*S) for x,y in pts];d.polygon(p,fill=fill);d.line(p+[p[0]],fill=outline,width=width*S,joint='curve')
def dimh(d,a,b,y,label,sz=20):
    line(d,[(a,y-7),(a,y+7)]);line(d,[(b,y-7),(b,y+7)]);line(d,[(a,y),(b,y)])
    line(d,[(a+9,y-4),(a,y),(a+9,y+4)]);line(d,[(b-9,y-4),(b,y),(b-9,y+4)])
    mid=(a+b)/2
    t(d,mid,y-14,label,sz,True,anchor='ms')
def dimv(d,x,a,b,label,side='right',sz=20):
    line(d,[(x-7,a),(x+7,a)]);line(d,[(x-7,b),(x+7,b)]);line(d,[(x,a),(x,b)])
    line(d,[(x-4,a+9),(x,a),(x+4,a+9)]);line(d,[(x-4,b-9),(x,b),(x+4,b-9)])
    t(d,x+(12 if side=='right' else -12),(a+b)/2,label,sz,True,anchor='lm' if side=='right' else 'rm')
def save(im,w,h,name): im.resize((w,h),Image.Resampling.LANCZOS).save(OUT/name)
def hexcore(d,x,y,p):
    # Front section; layers outside core are circular.
    R=10.2/sqrt(3)*p
    poly(d,[(x+R*cos(i*pi/3),y+R*sin(i*pi/3)) for i in range(6)],GAP)
    for a in range(-3,4):
        for b in range(-3,4):
            if max(abs(a),abs(b),abs(a+b))<=3:
                xx=x+1.5875*(a+b/2)*p; yy=y+1.5875*sqrt(3)/2*b*p
                circ(d,xx,yy,1.5875*p/2,STEEL,'#405867',1)
def dashed_circle(d,cx,cy,r):
    box=tuple(v*S for v in (cx-r,cy-r,cx+r,cy+r))
    for a in range(0,360,15): d.arc(box,a,a+8,fill=MAG,width=3*S)
def head(d,title,sub,w=1200):
    t(d,w/2,44,title,34,True);t(d,w/2,88,sub,20,False,MUTED)
# Sheet 1: physical concept, scale within each view.
w,h=1200,1510
im,d=canvas(w,h)
head(d,'Pulse electromagnet — spool geometry','Standalone concept · 37 insulated rods · dimensions in millimetres')
t(d,56,135,'LONGITUDINAL SECTION',20,True,anchor='lm')
p=17
cy=380; mx=135; mag1=mx; mag2=mx+6*p; core0=mag2+1.75*p; core1=core0+40*p
sp0=core0+1.5*p; sp1=core1-1.5*p; w0=sp0+2*p; w1=sp1-2*p
R=11*p; rbar=7*p; rw=10*p; rc=11.1125/2*p
# magnet, core, sectional end flanges and winding.
rect(d,(mag1,cy-7.5*p,mag2,cy+7.5*p),'#4a83b0',EDGE,2)
t(d,(mag1+mag2)/2,cy-12,'N',28,True,'white')
t(d,(mag1+mag2)/2,cy+20,'S / N',16,False,'white')
# remove dubious poles text: magnet faces are left/right, label only face.
rect(d,(mag1+3,cy-7.5*p+3,mag2-3,cy+7.5*p-3),'#4a83b0')
t(d,(mag1+mag2)/2,cy,'MAGNET',13,True,'white')
rect(d,(core0,cy-rc,core1,cy+rc),STEEL,EDGE,2)
for i in range(-2,3):
    line(d,[(core0+1,cy+i*31),(core1-1,cy+i*31)],'#9db0bb',1)
# plastic sleeve and flange sections, no plastic through steel.
for ylo,yhi in [(cy-rbar,cy-rc),(cy+rc,cy+rbar)]:
    rect(d,(sp0,ylo,sp1,yhi),PLASTIC,EDGE,1)
for a,b in [(sp0,w0),(w1,sp1)]:
    rect(d,(a,cy-R,b,cy-rbar),PLASTIC,EDGE,2)
    rect(d,(a,cy+rbar,b,cy+R),PLASTIC,EDGE,2)
# winding area, illustrative cross-hatch.
for a,b in [(cy-rw,cy-rbar),(cy+rbar,cy+rw)]:
    rect(d,(w0,a,w1,b),COPPER,EDGE,2)
    for k in range(1,10):
        yy=a+(b-a)*k/10;line(d,[(w0+2,yy),(w1-2,yy)],'#9f542f',1)
    for x in range(int(w0+3),int(w1),12): line(d,[(x,a+1),(x,b-1)],'#9f542f',1)
# Centerline omitted for label clarity.
dimh(d,mag1,mag2,180,'6 mm')
dimh(d,core0,core1,180,'40 mm core')
dimv(d,110,cy-7.5*p,cy+7.5*p,'Ø15','left',19)
dimv(d,core1+24,cy-R,cy+R,'Ø22',sz=19)
dimh(d,sp0,sp1,600,'37 mm bobbin')
dimh(d,w0,w1,642,'33 mm winding window')
# air gap callout
gapmid=(mag2+core0)/2
line(d,[(gapmid,cy+rc+3),(gapmid,548),(137,548)],MAG,2)
t(d,137,569,'1.75 mm gap*',17,True,MAG,anchor='lm')
# move callout to lower row by covering previous label if needed; label can be near left below magnet
# Short keys and end views
line(d,[(56,688),(1144,688)],'#dbe3e8',2)
t(d,56,720,'END SECTION — ENLARGED',20,True,anchor='lm')
# end view
cx,ey=338,1030; e=22
circ(d,cx,ey,11*e,PLASTIC,EDGE,2)
circ(d,cx,ey,10*e,COPPER,EDGE,2)
circ(d,cx,ey,7*e,PLASTIC,EDGE,2)
hexcore(d,cx,ey,e)
dashed_circle(d,cx,ey,7.5*e)
# actual dimensions text on right
t(d,626,805,'Design dimensions',29,True,anchor='lm')
rows=[('Rotor magnet','Ø15 × 6 mm'),('Core','37 × 1.5875 × 40 mm'),('Hex bore','10.2 mm across flats'),('Plastic barrel','Ø14 mm'),('Winding envelope','Ø20 mm'),('Flange envelope','Ø22 mm'),('Winding length','33 mm'),('Min. barrel wall','1.11 mm at hex corners')]
for i,(a,b) in enumerate(rows):
    y=854+i*49
    t(d,626,y,a,20,False,MUTED,anchor='lm');t(d,1146,y,b,20,True,anchor='rm')
    line(d,[(626,y+23),(1146,y+23)],'#e6ebef',1)
t(d,626,1262,'- - -  Ø15 magnet face projection',19,True,MAG,anchor='lm')
t(d,626,1295,'Magnet diameter does not set winding OD.',19,False,MUTED,anchor='lm')
# legend
for x,col,label in [(85,STEEL,'Insulated steel rods'),(385,COPPER,'Copper winding'),(680,PLASTIC,'Printed spool')]:
    rect(d,(x,1325,x+22,1347),col,EDGE,1); t(d,x+32,1336,label,19,anchor='lm')
t(d,600,1390,'*Illustrated aligned face gap only; verify complete rotor swept clearance.',19,False,MUTED)
t(d,600,1423,'R03 motor mount is not compatible as-is; no fit, thermal or magnetic validation.',19,False,MUTED)
t(d,600,1460,'Prototype study · not a release drawing',17,True,MUTED)
save(im,w,h,'Pulse_Electromagnet_Spool_Section.png')
# Sheet 2: winding options and spool diameter comparison
w,h=1200,1510; im,d=canvas(w,h)
head(d,'How much magnet wire fits?','33 mm winding length · Ø14 mm printed barrel · 80% of ideal layer capacity')
t(d,56,140,'WINDING OD OPTIONS — SAME SCALE',20,True,anchor='lm')
def winding(od,awg):
    pitch,R={30:(.28,103.7/304.8),32:(.23,162/304.8),34:(.18,261.3/304.8)}[awg]
    a=floor(33/pitch); b=floor((od-14)/2/pitch)
    n=floor(a*b*.8); l=n*pi*(14+b*pitch)/1000
    return n,l,l*R,a,b,pitch
for x,od in zip([182,460,738,1016],[16,18,20,22]):
    y=321; p=10
    circ(d,x,y,(od+2)/2*p,PLASTIC,EDGE,1)
    circ(d,x,y,od/2*p,COPPER,EDGE,2)
    circ(d,x,y,7*p,PLASTIC,EDGE,1)
    hexcore(d,x,y,p)
    n,l,R,*_=winding(od,30)
    t(d,x,472,f'Ø{od} winding',22,True)
    t(d,x,507,f'{n:,} turns · {l:.0f} m',20,False,MUTED)
    t(d,x,538,f'Ø{od+2} flange',18,False,MUTED)
t(d,600,582,'All four use 30 AWG as the comparison wire.',20,False,MUTED)
line(d,[(56,619),(1144,619)],'#dbe3e8',2)
t(d,56,650,'Ø20 MM WINDING — WIRE GAUGE OPTIONS',20,True,anchor='lm')
cols=[72,265,505,735,950,1130]
headers=['AWG','Coated Ø*','Turns','Wire length','DCR at 20°C']
for x,a in zip(cols[:5],headers):t(d,x,706,a,19,True,anchor='lm')
for i,g in enumerate([30,32,34]):
    n,l,r,a,b,pitch=winding(20,g)
    y=755+i*66
    if i==0:rect(d,(56,y-29,1144,y+29),'#edf4ed')
    for x,ss in zip(cols[:5],[str(g),f'{pitch:.2f} mm',f'{n:,}',f'{l:.1f} m',f'{r:.1f} Ω']):t(d,x,y,ss,23,i==0,anchor='lm')
    line(d,[(56,y+32),(1144,y+32)],'#e5eaed',1)
t(d,56,957,'*Assumed enamel OD; measure the actual purchased wire.',19,False,MUTED,anchor='lm')
line(d,[(56,998),(1144,998)],'#dbe3e8',2)
t(d,56,1032,'STARTING PROTOTYPE: 30 AWG · Ø20 MM WINDING',22,True,anchor='lm')
n,l,r,*_=winding(20,30)
for i,(a,b) in enumerate([('Turns',f'≈ {n:,}'),('Copper length',f'≈ {l:.0f} m'),('Cold resistance',f'≈ {r:.1f} Ω'),('Flange diameter','22 mm')]):
    x=66+(i%2)*560;y=1104+(i//2)*100
    t(d,x,y,a,19,False,MUTED,anchor='lm');t(d,x,y+37,b,33,True,anchor='lm')
t(d,56,1330,'Electrical choice depends on pulse voltage, current limit, pulse duration and duty cycle.',20,True,anchor='lm')
t(d,56,1367,'Example only: 12 V / 16.8 Ω = 0.71 A steady state; ~8.6 W if held on.',20,False,MUTED,anchor='lm')
t(d,56,1401,'Not a continuous-current rating. Test one coil using current limiting and temperature monitoring.',19,False,MUTED,anchor='lm')
t(d,56,1462,'Wire estimates: nominal copper resistance from Essex 2017 AWG reference; winding allowances assumed.',17,False,MUTED,anchor='lm')
save(im,w,h,'Pulse_Electromagnet_Winding_Options.png')
