#!/usr/bin/env python3
"""Generate the AI Pulse Motor static project archive. Python 3 stdlib only.

Run from a checked-out repository: python website/build.py
Optional --snapshot-data path.json accepts a pre-read repository snapshot.
"""
import argparse
import csv
import html
import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
REPO = 'https://github.com/joemullen0461-wq/Ai_Pulse_Motor'
RAW = 'https://raw.githubusercontent.com/joemullen0461-wq/Ai_Pulse_Motor/main/'
P = '03_Mechanical/'
R03 = P+'R03_Complete_Motor/'
R04 = P+'R04_Exoskeleton/'
R05 = P+'R05_Electromagnet_Study/'
R06 = P+'R06_Detailed_Drive_Coil/'
revs = [
('R01','Axial rotor concept','The first coaxial rotor design, with axial magnet orientation, eight poles per rotor, and separate open-centre generator geometry.','R01_Axial_Rotors','Historical source'),
('R02','Radial-flux rotors','Radial pole orientation, stacked Ø15 × 3 mm discs, and a 19 mm open generator cup rim.','R02_Radial_Rotors','Historical source'),
('R03','Complete motor assembly','Full horizontal-shaft mechanical assembly with 32 coils, 64 disc magnets and printable stators, rotors, bobbins and base.','R03_Complete_Motor','CAD & print kit'),
('R04','Modular exoskeleton','Bolt-together honeycomb enclosure around the unchanged R03 motor. Includes skid, portals, rails, removable covers and service access.','R04_Exoskeleton','CAD & print kit'),
('R05','Electromagnet study','37-rod steel core, conformal direct winding, wire-gauge comparisons and estimated winding volume. Standalone prototype, not integrated into R03/R04.','R05_Electromagnet_Study','Concept study'),
('R06','Detailed drive coil','37 individually insulated rods, 1,310 explicitly modeled turns, four backing magnets and printable end-flange mounts; eight-pole clearance study. Requires new stator and housing integration.','R06_Detailed_Drive_Coil','CAD & print kit')
]
def e(s): return html.escape(str(s),quote=True)
def path_url(path): return quote(path,safe='/')
def blob(path): return REPO+'/blob/main/'+path_url(path)
def link(target,label,cls=''): return f'<a class="{e(cls)}" href="{e(target)}">{e(label)}</a>'
def data_from_git():
    paths=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
    paths=[p for p in paths if p and p!='index.html' and not p.startswith(('website/','.github/'))]
    files=[{'path':p,'size':(ROOT/p).stat().st_size} for p in paths if (ROOT/p).is_file()]
    docs={}
    for f in files:
        p=f['path']
        if p.endswith(('.md','.csv','.json')): docs[p]=(ROOT/p).read_text(encoding='utf-8')
        elif p.endswith('.py') and ('R01_' in p or 'R02_' in p):
            docs[p]='\n'.join((ROOT/p).read_text(encoding='utf-8').splitlines()[:60])
    return {'snapshot':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip(),'files':files,'docs':docs}
def doc_link(root,target):
    if target.startswith(('https://','http://')): return target
    return path_url(str(PurePosixPath(root).parent / target))
def inline(s,source):
    # Escape all source text; support the small Markdown subset in repository notes.
    s=e(s)
    s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',lambda m:f'<a href="{e(doc_link(source,html.unescape(m.group(2))))}">{m.group(1)}</a>',s)
    s=re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',s)
    s=re.sub(r'`([^`]+)`',r'<code>\1</code>',s)
    return s
def md(source,content):
    out=[]; mode=None; p=[]
    def flush():
        if p: out.append('<p>'+inline(' '.join(p),source)+'</p>');p.clear()
    def close():
        nonlocal mode
        if mode:out.append(f'</{mode}>');mode=None
    for l in content.splitlines():
        if not l.strip(): flush();close();continue
        if re.match(r'^#{1,6} ',l):
            flush();close();level=min(5,len(l)-len(l.lstrip('#'))+2)
            out.append(f'<h{level}>{inline(l.lstrip("# "),source)}</h{level}>')
        elif re.match(r'^- |^\d+\. ',l):
            flush();want='ul' if l.startswith('- ') else 'ol'
            if want!=mode:close();out.append('<'+want+'>');mode=want
            out.append('<li>'+inline(re.sub(r'^- |^\d+\. ','',l),source)+'</li>')
        elif mode and l.startswith('  '):
            out.append('<li class="continuation">'+inline(l.strip(),source)+'</li>')
        else: close();p.append(l)
    flush();close();return ''.join(out)
def table(rows):
    return '<div class="table-scroll"><table><thead><tr>'+''.join('<th scope="col">'+e(a)+'</th>' for a in rows[0])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(a)+'</td>' for a in row)+'</tr>' for row in rows[1:])+'</tbody></table></div>' if rows else ''
def csv_table(text):return table(list(csv.reader(text.splitlines())))
def section_details(path,content):
    title=Path(path).name
    if path.endswith('.md'): body=md(path,content)
    elif path.endswith('.csv'):body=csv_table(content)
    elif path.endswith('.json'):
        try:
            jd=json.loads(content)
            body='<pre>'+e(json.dumps(jd,indent=2))+'</pre>'
        except Exception:body='<pre>'+e(content)+'</pre>'
    else:body='<pre>'+e(content)+'</pre>'
    return '<details class="doc"><summary>'+e(title)+' <span>Open source document</span></summary><div class="doc-body">'+body+'<p>'+link(blob(path),'View original file on GitHub','text-link')+'</p></div></details>'
def img(path,alt,cls=''):
    return f'<img class="{e(cls)}" src="{e(path_url(path))}" data-raw="{e(RAW+path_url(path))}" alt="{e(alt)}" loading="lazy">'
def gallery(path,label,sub):
    return '<article class="gallery-card"><a class="gallery-img" href="'+e(path_url(path))+'" data-preview="'+e(path_url(path))+'">'+img(path,label)+'</a><div class="gallery-copy"><h3>'+e(label)+'</h3><p>'+e(sub)+'</p><a class="text-link" href="'+e(path_url(path))+'" target="_blank" rel="noopener">Open full-size drawing ↗</a></div></article>'
def rev_assets(files,folder):
    fs=[f for f in files if f['path'].startswith(P+folder+'/')]
    if not fs:return ''
    arr=[]
    for f in fs:
        p=f['path']; ext=Path(p).suffix.lower()
        if ext in ('.zip','.blend','.py','.stl'):
            arr.append('<li>'+link(path_url(p),Path(p).name,'asset-name')+'<span>'+human(f['size'])+'</span></li>')
    return '<details class="doc"><summary>Model, code and print files <span>'+str(len(arr))+' files</span></summary><ul class="asset-list">'+''.join(arr)+'</ul></details>' if arr else ''
def human(n):return f'{n/1048576:.2f} MB' if n>=1048576 else f'{n/1024:.1f} KB' if n>=1024 else f'{n} B'
def kind(p):
    ext=Path(p).suffix.lower()
    return {'.png':'Drawing','.stl':'3D print','.blend':'Editable CAD','.zip':'Print kit','.py':'Source code','.md':'Documentation','.csv':'Data table','.json':'Validation data'}.get(ext,'Other')
def revision(p):
    m=re.search(r'/R(0[1-6])_',p);return 'R'+m.group(1) if m else 'Project'
def generate(data):
    files=data['files'];docs=data['docs'];snapshot=data['snapshot']
    imgs={f['path'] for f in files if f['path'].endswith('.png')}
    cards=''.join(f'<a class="revision-card" href="#{r.lower()}"><span class="revision-tag">{r}</span><span class="rev-status">{e(status)}</span><h3>{e(title)}</h3><p>{e(desc)}</p><span class="text-link">Explore revision →</span></a>' for r,title,desc,folder,status in revs)
    rsections=''
    for r,title,desc,folder,status in revs:
        prefix=P+folder+'/'
        sub_docs=[(x,v) for x,v in docs.items() if x.startswith(prefix)]
        images=[]
        if r=='R03':images=[gallery(R03+'Previews/Assembly_Preview.png','Complete R03 assembly','Drive and generator rotors, stators and coil placement.')]
        if r=='R04':images=[gallery(R04+'Previews/R04_Closed_Preview.png','Closed housing','Bolt-together honeycomb enclosure.'),gallery(R04+'Previews/R04_Service_Preview.png','Service access','Removable panels and integrated motor.')]
        if r=='R05':images=[gallery(R05+'Drawings/Pulse_Electromagnet_Direct_Wound_Core.png','Direct-wound core','Preferred concept; 1,310 turns estimated on a reduced-plastic bundle.'),gallery(R05+'Drawings/Pulse_Electromagnet_Spool_Section.png','Rigid spool section','40 mm rod bundle and Ø15 × 6 mm magnet.'),gallery(R05+'Drawings/Pulse_Electromagnet_Winding_Options.png','Winding options','Gauge, diameter, turns and cold resistance estimates.'),gallery(R05+'Drawings/TIG_Rod_Circular_vs_Hexagonal_Bore.png','Circular versus hexagonal','31 versus 37 rods.'),gallery(R05+'Drawings/TIG_Rod_31_Piece_10mm_Cross_Section.png','31-rod circular packing','Nominal 10 mm bore and empty space.')]
        if r=='R06':images=[gallery(R06+'Previews/R06_Drive_Coil_Detail.png','Detailed drive coil','Modeled 14-layer winding and 37 individual rod tips.'),gallery(R06+'Previews/R06_Exploded_View.png','Exploded construction','Four backing magnets, removable cap, winding and mounting flanges.'),gallery(R06+'Previews/R06_Eight_Coil_Fit.png','Eight-pole fit study','Horizontal axle; new drive stator required.'),gallery(R06+'Previews/R06_Print_Parts.png','Printable components','Front flange, rear carrier, retaining cap and bore fit coupon.')]
        # Put readable engineering notes first, then key tables and exact reports.
        sub_docs.sort(key=lambda x:(0 if x[0].endswith('.md') else 1 if x[0].endswith('.csv') else 2,x[0]))
        primary=''
        if r=='R03':primary=f'<div class="actions">{link(path_url(R03+"Release/AI_Pulse_Motor_R03_Print_Kit.zip"),"Download R03 print kit","primary")}{link(path_url(R03+"CAD/AI_Pulse_Motor_Complete_R03.blend"),"Blender CAD","secondary")}</div>'
        if r=='R04':primary=f'<div class="actions">{link(path_url(R04+"Release/AI_Pulse_Motor_R04_Housing_Print_Kit.zip"),"Download R04 print kit","primary")}{link(path_url(R04+"CAD/AI_Pulse_Motor_Housing_R04.blend"),"Blender CAD","secondary")}</div>'
        if r=='R06':primary=f'<div class="actions">{link(path_url(R06+"Release/AI_Pulse_Motor_R06_Drive_Coil_Kit.zip"),"Download R06 drive-coil kit","primary")}{link(path_url(R06+"CAD/AI_Pulse_Motor_Drive_Coil_R06.blend"),"Blender CAD","secondary")}</div>'
        rsections+=f'<section class="revision-detail" id="{r.lower()}"><div class="section-top"><div><div class="eyebrow">{r} · {e(status)}</div><h2>{e(title)}</h2><p>{e(desc)}</p></div>{primary}</div>'+ ('<div class="gallery-grid '+('study-grid' if r in ('R05','R06') else '')+'">'+''.join(images)+'</div>' if images else '')+''.join(section_details(p,v) for p,v in sub_docs)+rev_assets(files,folder)+'</section>'
    rows=''
    for f in files:
        p=f['path']; rev=revision(p); k=kind(p)
        rows+=f'<tr data-rev="{e(rev)}" data-kind="{e(k)}" data-search="{e((p+" "+rev+" "+k).lower())}"><td><a href="{e(blob(p))}"><strong>{e(Path(p).name)}</strong></a><small>{e(str(PurePosixPath(p).parent))}</small></td><td>{e(rev)}</td><td>{e(k)}</td><td>{human(f["size"])}</td><td><a href="{e(path_url(p))}" download>Download ↓</a></td></tr>'
    changelog=md('CHANGELOG.md',docs.get('CHANGELOG.md',''))
    projectdocs=''.join(section_details(p,docs[p]) for p in ('README.md','AGENTS.md') if p in docs)
    css='''<style>
:root{--bg:#0d151b;--panel:#14222c;--panel2:#1a2c37;--line:#30444f;--muted:#a7bac4;--text:#f0f6f7;--accent:#79efbf;--accent2:#63c8ef;--radius:14px;--max:1300px}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:95px}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.65 system-ui,-apple-system,Segoe UI,sans-serif}a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}button,input,select{font:inherit}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid var(--accent2);outline-offset:3px}
header{position:sticky;top:0;background:#0d151bf0;border-bottom:1px solid var(--line);z-index:5;backdrop-filter:blur(12px)}.nav{max-width:var(--max);margin:auto;display:flex;align-items:center;justify-content:space-between;padding:14px 28px;gap:18px}.brand{font-weight:800;color:var(--text);letter-spacing:.055em;white-space:nowrap}.brand-mark{display:inline-grid;place-items:center;background:var(--accent);color:#0c2520;width:32px;height:32px;border-radius:9px;margin-right:10px;font-size:19px}.nav-links{display:flex;gap:22px;align-items:center}.nav-links a{color:var(--muted);font-size:14px;white-space:nowrap}.nav-links a:hover{color:var(--text)}
main{max-width:var(--max);margin:auto;padding:28px 28px 70px}.hero{display:grid;grid-template-columns:1.03fr 1fr;gap:30px;align-items:center;min-height:440px}.eyebrow{font-size:12px;font-weight:800;letter-spacing:.13em;color:var(--accent);text-transform:uppercase}.hero h1{font-size:clamp(42px,6.4vw,83px);line-height:.98;letter-spacing:-.065em;margin:18px 0 24px}.hero p{font-size:18px;color:var(--muted);max-width:560px}.hero-visual{position:relative;border-radius:var(--radius);overflow:hidden;border:1px solid var(--line);background:#21313c;box-shadow:0 25px 70px #0005}.hero-visual img{width:100%;min-height:280px;max-height:465px;object-fit:contain;display:block}.hero-visual .caption{position:absolute;bottom:0;left:0;right:0;background:linear-gradient(transparent,#0d151be6);padding:28px 16px 12px;font-size:13px;color:#e5f0f3}.actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}.primary,.secondary{display:inline-flex;align-items:center;justify-content:center;min-height:43px;padding:10px 16px;font-weight:700;border-radius:8px}.primary{background:var(--accent);color:#0c2420}.secondary{border:1px solid var(--line);color:var(--text);background:var(--panel)}.primary:hover,.secondary:hover{text-decoration:none;filter:brightness(1.12)}
.notice{padding:14px 17px;border-left:3px solid #f3b86d;background:#2b2520;border-radius:6px;margin:26px 0;color:#f8dfbd}.notice strong{color:#ffce92}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);border:1px solid var(--line);border-radius:12px;overflow:hidden;margin:24px 0 44px}.stat{background:var(--panel);padding:22px}.stat b{display:block;font-size:29px;line-height:1.2;color:var(--accent)}.stat span{color:var(--muted);font-size:13px}.section-intro h2,.section-top h2{font-size:clamp(26px,3.8vw,42px);line-height:1.15;margin:7px 0 12px;letter-spacing:-.035em}.section-intro p,.section-top p{color:var(--muted);margin:0 0 16px;max-width:820px}.revision-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;margin:24px 0 52px}.revision-card{color:var(--text);border:1px solid var(--line);background:var(--panel);border-radius:12px;padding:18px;display:flex;flex-direction:column;min-height:240px}.revision-card:hover{text-decoration:none;border-color:var(--accent)}.revision-tag{display:inline-block;align-self:flex-start;padding:4px 7px;border-radius:5px;background:#203b39;color:var(--accent);font-size:12px;font-weight:800}.rev-status{font-size:12px;color:var(--muted);margin-top:12px}.revision-card h3{font-size:18px;line-height:1.2;margin:8px 0}.revision-card p{color:var(--muted);font-size:13px;margin:0 0 16px}.revision-card .text-link{margin-top:auto}.text-link{font-weight:700;color:var(--accent);font-size:13px}
.revision-detail{border-top:1px solid var(--line);padding:35px 0 40px}.section-top{display:flex;align-items:flex-start;justify-content:space-between;gap:20px;margin-bottom:19px}.section-top .actions{margin:0;flex-shrink:0}.gallery-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:18px 0 24px}.gallery-grid:has(.gallery-card:only-child){grid-template-columns:1fr}.study-grid{grid-template-columns:repeat(3,minmax(0,1fr))}.gallery-card{border:1px solid var(--line);border-radius:12px;background:var(--panel);overflow:hidden}.gallery-img{display:flex;justify-content:center;align-items:center;min-height:165px;background:#22323e}.gallery-img img{width:100%;max-height:470px;object-fit:contain;display:block}.study-grid .gallery-img{background:#e7eaeb;min-height:235px;height:285px}.study-grid .gallery-img img{height:100%;object-fit:contain}.gallery-copy{padding:17px}.gallery-copy h3{margin:0 0 5px;font-size:18px}.gallery-copy p{font-size:14px;color:var(--muted);margin:0 0 10px}
.doc{border:1px solid var(--line);border-radius:10px;background:var(--panel);margin:10px 0;overflow:hidden}.doc summary{font-weight:700;cursor:pointer;padding:14px 18px;list-style-position:inside}.doc summary span{float:right;color:var(--muted);font-size:12px;font-weight:400}.doc[open] summary{border-bottom:1px solid var(--line)}.doc-body{padding:18px 22px;color:#dbe5e8}.doc-body h3,.doc-body h4,.doc-body h5{color:var(--text);margin:24px 0 8px}.doc-body p,.doc-body li{max-width:1000px}.doc-body ul,.doc-body ol{padding-left:22px}.doc-body .continuation{list-style-type:none}.doc-body pre{background:#0d151b;border:1px solid var(--line);padding:14px;max-height:620px;overflow:auto;white-space:pre;font-size:12px;color:#c7d6dd}code{background:#20313d;border-radius:4px;padding:1px 4px;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.9em}.asset-list{list-style:none;padding:8px 18px;margin:0}.asset-list li{display:flex;gap:20px;justify-content:space-between;border-bottom:1px solid var(--line);padding:10px 0}.asset-list li:last-child{border-bottom:0}.asset-name{overflow-wrap:anywhere}.asset-list li span{white-space:nowrap;color:var(--muted)}
.r05-focus{border:1px solid #385f56;border-radius:14px;padding:23px;background:linear-gradient(135deg,#17352f,#17242d);margin:0 0 44px}.r05-focus h2{font-size:27px;line-height:1.2;margin:7px 0 14px}.r05-metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:20px 0 0}.r05-metrics div{padding:15px;border:1px solid #38594f;border-radius:8px}.r05-metrics b{font-size:25px;display:block;line-height:1.1;color:var(--accent)}.r05-metrics span{font-size:13px;color:var(--muted)}
.table-scroll{overflow-x:auto;border:1px solid var(--line);border-radius:8px;max-width:100%}table{border-collapse:collapse;width:100%;text-align:left;min-width:590px;font-size:13px}th,td{padding:11px 13px;border-bottom:1px solid var(--line);vertical-align:top}th{background:#203340;color:#e8f1f3;font-size:12px;white-space:nowrap;position:sticky;top:0}tr:last-child td{border-bottom:0}tbody tr:nth-child(even){background:#172630}td small{display:block;font-size:11px;color:var(--muted);overflow-wrap:anywhere;margin-top:4px}td a strong{overflow-wrap:anywhere}td a[download]{white-space:nowrap}.archive{margin-top:34px;padding-top:34px;border-top:1px solid var(--line)}.filters{display:grid;grid-template-columns:2fr 1fr 1fr;gap:12px;margin:18px 0 12px}.filters label{display:flex;flex-direction:column;gap:4px;color:var(--muted);font-size:12px}.filters input,.filters select{background:var(--panel);border:1px solid var(--line);border-radius:7px;padding:11px;color:var(--text);min-width:0;width:100%}.archive-count{font-size:13px;color:var(--muted);margin:8px 0 12px}.footer{padding-top:32px;margin-top:28px;border-top:1px solid var(--line);color:var(--muted);font-size:13px}.footer a{font-size:13px}
dialog{border:1px solid var(--line);border-radius:12px;max-width:94vw;max-height:92vh;padding:0;background:#091114;color:var(--text)}dialog::backdrop{background:#000c}.lightbox-head{display:flex;justify-content:space-between;align-items:center;padding:10px 14px;background:var(--panel);gap:12px}.lightbox-head button{background:transparent;color:var(--text);border:1px solid var(--line);border-radius:6px;padding:6px 10px;cursor:pointer}.lightbox-image{max-width:90vw;max-height:80vh;display:block;object-fit:contain;margin:auto}.skip{position:absolute;left:-9999px}.skip:focus{left:10px;top:10px;z-index:9;background:var(--panel);padding:12px}
@media(max-width:1050px){.revision-grid{grid-template-columns:repeat(3,1fr)}.section-top{flex-direction:column}.study-grid{grid-template-columns:repeat(2,1fr)}}@media(max-width:760px){html{scroll-padding-top:118px}.nav{padding:12px 16px;display:block}.nav-links{gap:16px;margin-top:8px;overflow:auto}.nav-links a{font-size:12px}.brand-mark{width:25px;height:25px;font-size:16px}.hero{display:flex;flex-direction:column;gap:20px;align-items:stretch;min-height:0}.hero h1{margin-top:10px}.hero p{font-size:16px}.hero-visual img{min-height:0}.stats{grid-template-columns:repeat(2,1fr)}.stat{padding:16px}.stat b{font-size:23px}main{padding:22px 16px 48px}.revision-grid{grid-template-columns:1fr 1fr;gap:10px}.revision-card{padding:14px;min-height:210px}.r05-metrics{grid-template-columns:1fr 1fr}.gallery-grid,.study-grid{grid-template-columns:1fr}.study-grid .gallery-img{height:340px}.filters{grid-template-columns:1fr 1fr}.filters label:first-child{grid-column:1/-1}.doc summary{padding:13px;font-size:14px}.doc summary span{float:none;display:block;margin:4px 0 0 16px}.doc-body{padding:12px}.doc-body pre{font-size:11px}.section-top h2{font-size:28px}.asset-list{padding:8px 12px}.asset-list li{font-size:12px}.actions{gap:8px}.primary,.secondary{font-size:13px}.footer{font-size:12px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
</style>'''
    js='''<script>
const search=document.getElementById('search'),rev=document.getElementById('revFilter'),kind=document.getElementById('typeFilter'),rows=[...document.querySelectorAll('#archiveRows tr')],count=document.getElementById('resultsCount');
function filter(){const q=search.value.trim().toLowerCase();let n=0;for(const row of rows){const visible=(!q||row.dataset.search.includes(q))&&(!rev.value||row.dataset.rev===rev.value)&&(!kind.value||row.dataset.kind===kind.value);row.hidden=!visible;if(visible)n++}count.textContent=n+' of '+rows.length+' project files'}
[search,rev,kind].forEach(el=>el.addEventListener('input',filter));filter();
const dialog=document.getElementById('lightbox'),full=document.getElementById('fullImage'),caption=document.getElementById('fullCaption'),close=document.getElementById('closeLightbox');
for(const a of document.querySelectorAll('[data-preview]')){a.addEventListener('click',ev=>{if(!dialog.showModal)return;ev.preventDefault();const im=a.querySelector('img');full.src=im.currentSrc||im.src;full.alt=im.alt;caption.textContent=im.alt;dialog.showModal()})}close.addEventListener('click',()=>dialog.close());dialog.addEventListener('click',ev=>{if(ev.target===dialog)dialog.close()});
for(const im of document.querySelectorAll('img[data-raw]')){im.addEventListener('error',()=>{if(!im.dataset.retried){im.dataset.retried='1';im.src=im.dataset.raw}})}
</script>'''
    types=''.join('<option>'+e(k)+'</option>' for k in sorted(set(kind(f['path']) for f in files)))
    revopts=''.join('<option>'+e(r)+'</option>' for r in ['Project','R01','R02','R03','R04','R05','R06'])
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="AI Pulse Motor engineering project — revision archive, CAD, print files and winding study."><title>AI Pulse Motor | Project Archive</title>{css}</head><body><a class="skip" href="#main">Skip to content</a><header><nav class="nav" aria-label="Main navigation"><a class="brand" href="#top"><span class="brand-mark">ϟ</span>AI PULSE MOTOR</a><div class="nav-links"><a href="#revisions">Revisions</a><a href="#r05">Electromagnet</a><a href="#archive">Files</a><a href="{REPO}">GitHub ↗</a></div></nav></header><main id="main"><section id="top" class="hero"><div><div class="eyebrow">Open engineering project</div><h1>AI Pulse<br>Motor.</h1><p>Experimental horizontal-shaft pulse motor and radial-flux generator. Explore the mechanical development, printable hardware and coil design from the first rotor concept through the direct-wound electromagnet study.</p><div class="actions"><a class="primary" href="#revisions">Explore project revisions</a><a class="secondary" href="#archive">Browse all files</a></div></div><div class="hero-visual">{img(R04+'Previews/R04_Closed_Preview.png','R04 closed motor exoskeleton')}<div class="caption">R04 · Modular housing surrounding the R03 motor assembly</div></div></section><div class="notice"><strong>Experimental prototype.</strong> CAD topology and nominal geometry only. No operating RPM, thermal, magnet-retention or fragment-containment rating is established. Printed ventilation panels are not rated machinery guards.</div><div class="stats"><div class="stat"><b>5</b><span>Design revisions</span></div><div class="stat"><b>32</b><span>Coils in R03 assembly</span></div><div class="stat"><b>64</b><span>Disc magnets in R03</span></div><div class="stat"><b>{len(files)}</b><span>Archived project files</span></div></div><section class="section-intro" id="revisions"><div class="eyebrow">Development history</div><h2>From rotor to electromagnet.</h2><p>Every historical revision is preserved. Open a revision to inspect its documentation and downloadable artifacts.</p></section><div class="revision-grid">{cards}</div><section class="r05-focus"><div class="eyebrow">Latest detailed model · R06</div><h2>Direct-wound drive electromagnet</h2><p>37 insulated 1/16-inch TIG rods form a 40 mm core. A conformal coil uses a thin insulating wrap rather than a thick central plastic barrel; R06 contains the detailed 3D module and four printable parts; a new stator and housing integration are still required.</p><div class="r05-metrics"><div><b>37</b><span>Core rods</span></div><div><b>1,310</b><span>Modeled turns</span></div><div><b>62.66 m</b><span>Estimated wire / coil</span></div><div><b>21.32 Ω</b><span>Estimated cold resistance</span></div></div><div class="actions"><a class="primary" href="#r06">View detailed coil</a><a class="secondary" href="{path_url(R05+'winding_options.csv')}" download>Winding calculations CSV</a></div></section>{rsections}<section class="archive" id="archive"><div class="section-intro"><div class="eyebrow">Repository inventory</div><h2>All project files</h2><p>Search or filter the archive. File names open on GitHub; downloads point to the source files in this project's repository.</p></div><div class="filters"><label>Search<input id="search" type="search" placeholder="Search file name, revision, type"></label><label>Revision<select id="revFilter"><option value="">All revisions</option>{revopts}</select></label><label>File type<select id="typeFilter"><option value="">All file types</option>{types}</select></label></div><div class="archive-count" id="resultsCount" aria-live="polite">{len(files)} project files</div><div class="table-scroll"><table><thead><tr><th scope="col">File</th><th scope="col">Revision</th><th scope="col">Type</th><th scope="col">Size</th><th scope="col">Action</th></tr></thead><tbody id="archiveRows">{rows}</tbody></table></div></section><section class="archive" id="project-notes"><div class="section-intro"><h2>Project notes and changelog</h2></div><div class="doc-body">{changelog}</div>{projectdocs}</section><footer class="footer"><p>AI Pulse Motor · Repository documentation snapshot <a href="{REPO}/commit/{e(snapshot)}"><code>{e(snapshot[:7])}</code></a>. All measurements are nominal unless stated. Source of truth: <a href="{REPO}">GitHub repository</a>.</p><p>Generated from archived files. To refresh after a project revision, run <code>python website/build.py</code> in the repository and commit the resulting <code>index.html</code>.</p></footer></main><dialog id="lightbox" aria-label="Drawing viewer"><div class="lightbox-head"><span id="fullCaption">Drawing</span><button id="closeLightbox" aria-label="Close full-size drawing">Close ×</button></div><img id="fullImage" class="lightbox-image" alt="Engineering drawing"></dialog>{js}</body></html>'''
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--snapshot-data');args=ap.parse_args()
    data=json.loads(Path(args.snapshot_data).read_text()) if args.snapshot_data else data_from_git()
    (ROOT/'index.html').write_text(generate(data),encoding='utf-8')
    print(f"Generated index.html with {len(data['files'])} project files")
