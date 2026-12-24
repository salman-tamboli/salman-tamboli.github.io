"""Pune's icons as stacked 3D slices on their real footprints -> landmarks.geojson, icons.json, landmark_exclude.json
usage: landmarks.py <raw dir> <atlas dir> <out dir>"""
import sys,json,math
import numpy as np, duckdb, shapely, shapely.ops
from shapely.geometry import shape,Polygon,Point,box as sbox,LineString
from shapely.affinity import rotate,translate,scale
RAW,ATLAS,OUT=sys.argv[1:4]
O=np.array([73.85,18.52]); K=np.array([105567.,110650.])
m=lambda g:shapely.transform(shapely.force_2d(g),lambda a:(a-O)*K); ll=lambda g:shapely.transform(g,lambda a:a/K+O)
db=duckdb.connect()
F=[];ICON=[];EX=[]
GOLD='#e0a92e';BASALT='#7d766f';BRICK='#a5523c';TILE='#b4573a';CREAM='#efe2c4';WHITE='#f4f0e6';WOOD='#6b4632';SAFF='#f08a24';LAWN='#8dbb6a'
def night(c):                                    # warm floodlight version of a colour
    r,g,b=[int(c[i:i+2],16) for i in(1,3,5)]; return '#%02x%02x%02x'%(min(255,int(r*.95+38)),min(255,int(g*.72+22)),min(255,int(b*.42+14)))
class L:
    def __init__(s,id,name,mr,lon,lat,rot=0,clear=None,z=17.2,pitch=58,lift=18,cat='Landmark'):
        s.id=id;s.o=(np.array([lon,lat])-O)*K;s.r=rot;s.c=(lon,lat);s.lift=lift
        ICON.append({'id':id,'n':name,'mr':mr,'lon':round(lon,6),'lat':round(lat,6),'z':z,'h':lift,'cat':cat,**({'r':round(clear*1.5)} if isinstance(clear,(int,float)) and clear>16 else {})})
        if clear: EX.append(clear if isinstance(clear,list) else np.asarray(ll(Point(*s.o).buffer(clear)).exterior.coords).round(6).tolist())
    def put(s,g,b,h,c,world=False):
        if not world: g=translate(rotate(g,s.r,origin=(0,0)),*s.o)
        for p in shapely.get_parts(g):
            if p.geom_type=='Polygon' and p.area>.02: F.append((ll(p),{'id':s.id,'b':round(b,2),'h':round(h,2),'c':c,'cn':night(c)}))
    def box(s,x,y,w,d,b,h,c): s.put(sbox(x-w/2,y-d/2,x+w/2,y+d/2),b,h,c)
    def ring(s,x,y,w,d,t,b,h,c): s.put(sbox(x-w/2,y-d/2,x+w/2,y+d/2).difference(sbox(x-w/2+t,y-d/2+t,x+w/2-t,y+d/2-t)),b,h,c)
    def ng(s,x,y,r,b,h,c,n=8,a=None):
        t=(math.pi/n if a is None else a)+np.arange(n)*2*math.pi/n; s.put(Polygon(np.c_[x+r*np.cos(t),y+r*np.sin(t)]),b,h,c)
    def rev(s,x,y,b,h,f,c,n=16,k=12):              # solid of revolution; f(0..1) -> radius
        for i in range(k):
            r=f((i+.5)/k)
            if r>.04: s.ng(x,y,r,b+(h-b)*i/k,b+(h-b)*(i+1)/k,c,n)
    def dome(s,x,y,r,b,h,c,n=18,k=10): s.rev(x,y,b,h,lambda t:r*math.sqrt(max(0,1-t*t)),c,n,k)
    def onion(s,x,y,r,b,h,c,n=16,k=12): s.rev(x,y,b,h,lambda t:r*(math.sin(math.pi*(.28+.72*t))**.8+.02),c,n,k)
    def hip(s,x,y,w,d,b,h,c,k=9,ridge=None):
        r=min(w,d)/2
        for i in range(k):
            o=r*i/k; s.box(x,y,max(w-2*o,.3),max(d-2*o,.3),b+(h-b)*i/k,b+(h-b)*(i+1)/k,c)
    def gable(s,x,y,w,d,b,h,c,k=8):                # ridge along x
        for i in range(k): s.box(x,y,w,d*(1-i/k),b+(h-b)*i/k,b+(h-b)*(i+1)/k,c)
    def kalash(s,x,y,b,h,r=.5): s.rev(x,y,b,h,lambda t:r*(1.2 if t<.12 else .55 if t<.25 else 1.15 if t<.55 else .5 if t<.7 else .22),GOLD,8,8)
    def shikhar(s,x,y,w,b,h,c,trim=GOLD,tiers=5):   # Maratha (Peshwa-era) tiered spire: niches, balconies, ribbed bulb, kalash
        H=(h-b)*.72
        for i in range(tiers):
            r=w/2*(1-.62*(i/tiers)**.9); z0=b+H*i/tiers; z1=b+H*(i+1)/tiers
            s.ng(x,y,r*1.06,z0,z0+(z1-z0)*.72,c,12); s.ng(x,y,r*1.2,z0+(z1-z0)*.72,z0+(z1-z0)*.84,trim,12); s.ng(x,y,r*1.0,z0+(z1-z0)*.84,z1,c,12)
            if i<tiers-1:
                for a in range(8):
                    t=a*math.pi/4+math.pi/8; px,py=x+r*1.04*math.cos(t),y+r*1.04*math.sin(t); s.dome(px,py,r*.2,z1-(z1-z0)*.1,z1+(z1-z0)*.5,trim if a%2 else c,8,4)
        r=w/2*.42; s.onion(x,y,r,b+H,b+H+(h-b)*.17,c,16,9); s.kalash(x,y,b+H+(h-b)*.15,h,r*.42)
    def arcade(s,x,y,w,d,b,h,c,dark='#4b4038',step=3.2):   # wall with dark openings on all sides
        s.box(x,y,w,d,b,h,c); hh=(h-b)
        for nx,ln,oy in((1,w,d/2),(1,w,-d/2),(0,d,w/2),(0,d,-w/2)):
            k=max(1,int(ln/step))
            for i in range(k):
                t=-ln/2+ln*(i+.5)/k
                if nx: s.box(x+t,y+oy,ln/k*.5,.3,b+hh*.14,b+hh*.74,dark)
                else: s.box(x+oy,y+t,.3,ln/k*.5,b+hh*.14,b+hh*.74,dark)
    def flag(s,x,y,b,h,c=SAFF): s.ng(x,y,.16,b,h,'#dddddd',6); s.put(Polygon([(x,y-.08),(x+2.6,y-.08),(x+1.7,y+.02),(x+2.6,y+.1),(x,y+.1)]),h-1.9,h,c)
B=db.execute(f"select nm,class,g from '{RAW}/building.parquet' where bbox.xmin between 73.69 and 73.96").fetchall(); BG=m(shapely.from_geojson([b[2] for b in B])); BT=shapely.STRtree(BG)
def fp(lon,lat,r=60,amin=60,name=None):
    p=Point(*((np.array([lon,lat])-O)*K)); c=[i for i in BT.query(p.buffer(r)) if BG[i].area>amin and (not name or name in (B[i][0] or ''))]
    i=min(c,key=lambda i:BG[i].distance(p)); return BG[i]
def rect(g):
    r=list(g.minimum_rotated_rectangle.exterior.coords); a,b=math.dist(r[0],r[1]),math.dist(r[1],r[2]); i=0 if a>=b else 1
    c=ll(g.minimum_rotated_rectangle.centroid); return c.x,c.y,max(a,b),min(a,b),math.degrees(math.atan2(r[i+1][1]-r[i][1],r[i+1][0]-r[i][0]))%180
ringof=lambda g,b=0:np.asarray(ll(shapely.simplify(g.buffer(b),.5)).exterior.coords).round(6).tolist()
atl=lambda f,n,poly=False:[m(shape(x['geometry'])) for x in json.load(open(f'{ATLAS}/{f}.geojson'))['features'] if x['properties']['label']==n and (not poly or x['geometry']['type']!='Point')]

# --- Shaniwar Wada: real outline, 9 bastions, Delhi Darwaja, lawns, plinths, Hazari fountain
g=fp(73.85465,18.51938,20,1200); g=max(shapely.get_parts(g),key=lambda p:p.area); g=Polygon(g.exterior)
s=L('shaniwar','Shaniwar Wada','शनिवार वाडा',73.85552,18.51943,0,ringof(g,3),17.1,lift=20); c=g.centroid; s.o=np.array([c.x,c.y]); s.c=None
c=ll(c); ICON[-1].update(r=128,h=46,lon=round(c.x,6),lat=round(c.y,6))
STONE='#8a7a68';inner=g.buffer(-6.5); core=inner.buffer(-3)
s.put(g.difference(inner),0,4.6,'#7a6d60',1); s.put(g.difference(inner),4.6,9.2,'#a3694c',1); s.put(g.difference(g.buffer(-1.2)),9.2,10.6,'#935c43',1); s.put(inner,0,.35,LAWN,1)
r=rect(g); hull=g.minimum_rotated_rectangle; q=list(hull.exterior.coords)
pts=[]
for i in range(4):
    pts+= [q[i],((q[i][0]+q[i+1][0])/2,(q[i][1]+q[i+1][1])/2)]
gate=(np.array([73.85530,18.52007])-O)*K; ext=g.exterior
gp=np.array(ext.interpolate(ext.project(Point(*gate))).coords[0]); 
def tower(p,R,h):
    p=np.array(p); 
    for i in range(6): s.put(Point(*p).buffer(R*(1.08-.03*i)),h*i/6,h*(i+1)/6,'#7a6d60' if i<3 else '#a3694c',1)
    s.put(Point(*p).buffer(R*.98).difference(Point(*p).buffer(R*.8)),h,h+1.4,'#935c43',1)
for p in pts:
    e=np.array(ext.interpolate(ext.project(Point(*p))).coords[0])
    if np.hypot(*(e-gp))>22: tower(e,7.2,11)
u=np.array(ext.interpolate(ext.project(Point(*gp))+2).coords[0])-gp; u/=np.hypot(*u); a=math.degrees(math.atan2(u[1],u[0]))
D=L('shaniwar_gate','Delhi Darwaja','दिल्ली दरवाजा',*(gp/K+O),a,None,18.6,lift=22,cat='Gate')
for x in(-12.5,12.5): 
    for i in range(6): D.ng(x,0,8.4*(1.08-.025*i),12.4*i/6,12.4*(i+1)/6,'#7a6d60' if i<3 else '#a3694c',16)
    D.put(Point(x,0).buffer(8.3).difference(Point(x,0).buffer(6.9)),12.4,13.8,'#935c43')
D.box(0,0,12,9,0,13,'#c0b4a0'); D.box(0,0,6.2,9.6,0,8.2,'#3b2c22'); D.box(0,0,17,10,13,13.6,WOOD)
D.arcade(0,0,16,9,13.6,17.2,'#8a5a3c','#2f221a',2.2); D.hip(0,0,19,12,17.2,20.4,TILE); D.flag(0,0,20,27)
for dx,dy,w,d in((-18,18,46,20),(26,14,30,26),(-22,-22,40,24),(24,-26,34,22)):
    s.r=r[4]; s.box(dx,dy,w,d,.35,1.5,'#9a8b78'); s.box(dx,dy,w-5,d-5,1.5,1.7,'#b8a78f')
s.rev(0,0,.35,1.6,lambda t:5.5*(1-.3*t),'#c9b9a0',16,3); s.ng(0,0,4.2,1.2,1.7,'#79b7c9',16)

# --- Ganpatis and temples
def temple(id,n,mr,lon,lat,rot,w,d,h,c,trim=GOLD,clear=16,z=18,wall=5,hall=None,cat='Temple',body=None):
    t=L(id,n,mr,lon,lat,rot,clear,z,lift=h+4,cat=cat); body=body or c
    t.box(0,0,w+5,d+5,0,1,'#a59a8c'); t.arcade(0,0,w,d,1,wall,body,'#5a3d28',2.6); t.box(0,0,w+1.4,d+1.4,wall,wall+.6,trim); k=min(w,d)*.72
    t.shikhar(w/2-k*.62,0,k,wall+.6,h,c,trim)
    if w>k*1.5: t.dome(-w/2+k*.45,0,k*.34,wall+.6,wall+k*.42,c); t.kalash(-w/2+k*.45,0,wall+k*.4,wall+k*.62,.3)
    return t
g=fp(73.85611,18.51643,15); x=rect(g); temple('dagdusheth','Dagdusheth Halwai Ganpati','दगडूशेठ हलवाई गणपती',x[0],x[1],x[4],20,18,27,'#e9b84a','#c8502e',ringof(g,1.5),18.3,7,body='#f0dcae')
temple('kasba','Kasba Ganpati','कसबा गणपती',73.85727,18.51902,91,18,11,15,'#e88a3a','#b5372b',11,18.4,4.6,body='#c9543a')
temple('saras','Sarasbaug Ganpati','सारसबाग गणपती',73.85301,18.50090,90,22,18,17,WHITE,GOLD,16,17.6,5)
temple('chatur','Chaturshringi Temple','चतु:शृंगी मंदिर',73.82929,18.53942,20,20,14,18,'#f3e2c0','#d9622b',15,17,5)
t=temple('omk','Omkareshwar Temple','ओंकारेश्वर मंदिर',73.84911,18.51995,0,24,20,19,WHITE,'#d8b56a',22,17.8,5.5)
for a in range(8): t.shikhar(14*math.cos(a*math.pi/4)*1.25,13*math.sin(a*math.pi/4),4.2,3,8.5,WHITE,'#d8b56a',3)
p=L('parvati','Parvati Hill Temple','पर्वती',73.84707,18.49757,2,32,16.6,lift=30,cat='Temple')
p.box(0,0,44,40,0,5.5,BASALT); p.ring(0,0,44,40,1.2,5.5,7.4,'#6e665e'); p.box(0,0,16,15,5.5,10.5,'#d9b48a'); p.box(0,0,18,17,10.5,11.2,GOLD); p.shikhar(0,0,13,11.2,27,'#f0a33c','#d4622a',6)
for a,b in((-13.5,-12),(13.5,-12),(-13.5,12),(13.5,12)): p.box(a,b,7.5,7.5,5.5,9.3,'#d9b48a'); p.shikhar(a,b,6.4,9.3,16.5,'#f0a33c','#d4622a',4)
x=rect(fp(73.88071,18.44791,30,400)); t=L('iskcon','ISKCON NVCC Temple','इस्कॉन मंदिर',x[0],x[1],x[4],34,17.2,lift=40,cat='Temple')
t.box(0,0,x[2]+6,x[3]+6,0,2,'#c9a58c'); t.arcade(0,0,x[2],x[3],2,14,'#c4775a','#5a2f22',4); t.box(0,0,x[2]+2,x[3]+2,14,15,WHITE)
for a,h in((0,38),(-18,29),(18,29)): t.shikhar(a,0,15 if a==0 else 11,15,h,'#cf8668',WHITE,6)
t=L('baps','Swaminarayan Temple','स्वामीनारायण मंदिर',73.83724,18.44226,0,38,17,lift=30,cat='Temple')
t.box(0,0,60,46,0,2.4,'#dcc3a5'); t.arcade(0,0,48,34,2.4,11,'#e6c39c','#7c5a40',3)
for a,b,w,h in((8,0,13,29),(8,11,9,23),(8,-11,9,23),(-3,0,9,20)): t.shikhar(a,b,w,11,h,'#e6c39c',WHITE,6)
for b in(-9,9,0): t.dome(-15,b,5,11,15.5,'#e6c39c'); t.flag(-15,b,15,19)
t=L('patal','Pataleshwar Cave Temple','पाताळेश्वर लेणी',73.84985,18.52693,0,9,18.6,lift=9,cat='Rock-cut temple')
t.ng(0,0,8,0,.8,'#5d5751',18)
for a in range(12): t.box(6.4*math.cos(a*math.pi/6),6.4*math.sin(a*math.pi/6),1,1,.8,4,'#4c4742')
t.ng(0,0,7.8,4,5.2,'#5d5751',18); t.box(0,0,3,3,.8,4,'#4c4742')
t=L('sallah','Sheikh Salla Dargah','शेख सल्ला दर्गा',73.85442,18.52146,9,10,18.4,lift=16,cat='Dargah')
t.arcade(0,0,14,13,0,5,WHITE,'#3f6b57',2.6); t.box(0,0,15,14,5,5.6,'#2f8f63'); t.onion(0,0,4.8,5.6,12,'#3aa374',18,12); t.kalash(0,0,11.7,13.6,.35)
for a in(-6.6,6.6):
    for b in(-6.1,6.1): t.ng(a,b,.8,5.6,9.5,WHITE,8); t.onion(a,b,1,9.5,11.6,'#3aa374',8,6)

# --- Wadas and palaces
g=fp(73.85660,18.51872,15,300); x=rect(g); t=L('lalmahal','Lal Mahal','लाल महाल',x[0],x[1],x[4],ringof(g,1.5),18.4,lift=18,cat='Palace')
t.box(0,0,21,21,0,1.2,'#8f867b'); t.arcade(0,0,19,19,1.2,5.4,WHITE,BRICK,2.4); t.box(0,0,20,20,5.4,6,BRICK); t.arcade(0,0,19,19,6,10,WHITE,BRICK,2.4); t.box(0,0,20,20,10,10.6,BRICK); t.hip(0,0,22,22,10.6,14,TILE)
for a,b in((9,9),(-9,9),(9,-9)): t.arcade(a,b,5,5,0,13,WHITE,BRICK,1.6); t.hip(a,b,6.4,6.4,13,16,TILE)
g=fp(73.85343,18.51385,15,900); x=rect(g); t=L('vishram','Vishrambaug Wada','विश्रामबाग वाडा',x[0],x[1],x[4],ringof(g,1.5),17.8,lift=17,cat='Palace'); w,d=x[2],x[3]
body=sbox(-w/2,-d/2,w/2,d/2)
for a in(-w*.3,0,w*.3): body=body.difference(sbox(a-7,-5.5,a+7,5.5))
t.put(body,0,4,'#8c5a48'); t.put(body.buffer(.5,join_style='mitre'),4,4.5,WOOD); t.put(body,4.5,8,'#c87f77'); t.put(body.buffer(.5,join_style='mitre'),8,8.5,WOOD); t.put(body,8.5,11,'#c87f77')
for i in range(7): t.put(body.buffer(.8-i*.62,join_style='mitre'),11+i*.42,11.42+i*.42,TILE)
for e in(-1,1):
    t.box(e*w/2,0,3,9,4,9,WOOD); t.dome(e*w/2,0,4.2,9,12,'#54382a',12)
    for q in(-1,0,1): t.kalash(e*w/2,q*3,11.6,13.6,.3)
    for i in range(6): t.box(e*(w/2+.2),-d/2+d*(i+.5)/6,.5,1.8,5.1,7.4,'#f1e3d6')
g=fp(73.90148,18.55233,20,700); x=rect(g); t=L('agakhan','Aga Khan Palace','आगाखान पॅलेस',x[0],x[1],x[4],ringof(g,5),17.4,lift=28,cat='Palace'); w,d=x[2],x[3]
t.box(0,0,w+9,d+9,0,.9,'#cdbd9d'); t.arcade(0,0,w+5,d+5,.9,5,CREAM,'#6b5a48',3.2); t.box(0,0,w+6,d+6,5,5.6,WHITE); t.ring(0,0,w+5,d+5,.4,5.6,6.6,WHITE); t.arcade(0,0,w,d,5.6,11,CREAM,'#6b5a48',3.2); t.box(0,0,w+1,d+1,11,11.5,WHITE)
for a in(-w/2+7,w/2-7): t.arcade(a,0,13,d+4,5,13,CREAM,'#6b5a48',3); t.hip(a,0,15,d+6,13,17.5,TILE)
t.gable(0,0,w*.5,d*.8,11.5,15.5,TILE); t.arcade(0,0,12,12,11,21,CREAM,'#6b5a48',3); t.box(0,0,13,13,21,21.7,WHITE); t.hip(0,0,9,9,21.7,25,TILE)
for a in(-6,6):
    for b in(-6,6): t.rev(a,b,21.7,26,lambda k:.7*(1-k)+.1,WHITE,8,6)
for a in np.linspace(-w/2,w/2,8):
    for b in(-d/2,d/2): t.rev(a,b,11.5,14.6,lambda k:.6*(1-k)+.1,WHITE,8,5)

# --- British-era stone
x=rect(fp(73.82464,18.55326,30,900)); t=L('univ','Savitribai Phule Pune University','सावित्रीबाई फुले पुणे विद्यापीठ',x[0],x[1],x[4],46,17.3,lift=40,cat='University'); w,d=x[2],x[3]; G='#8d8072'
t.box(0,0,w+8,d+6,0,.8,'#b3a895'); t.arcade(0,0,w,14,.8,10.5,G,'#3f372f',3.4); t.box(0,0,w+1,15,10.5,11.2,'#c4b59c'); t.gable(0,0,w,14,11.2,14.5,TILE)
for a in(-w/2+7,w/2-7): t.arcade(a,0,14,d*.92,.8,10.5,G,'#3f372f',3.4); t.hip(a,0,15,d*.95,10.5,14.5,TILE)
t.arcade(0,7,8,8,0,25,G,'#3f372f',2.6)
for z in(11,18,25): t.box(0,7,9.2,9.2,z,z+.7,'#c4b59c')
t.arcade(-2,7,4.6,4.6,25,32,G,'#3f372f',2); t.box(-2,7,5.6,5.6,32,32.6,'#c4b59c'); t.dome(-2,7,2.3,32.6,35.5,G); t.flag(-2,7,35,42)
x=rect(fp(73.85630,18.51292,20,1500)); t=L('mandai','Mahatma Phule Mandai','महात्मा फुले मंडई',x[0],x[1],x[4],42,17.5,lift=34,cat='Market')
for a in range(8):
    q=a*math.pi/4; c,n=math.cos(q),math.sin(q); R=lambda pts:Polygon([(u*c-v*n,u*n+v*c) for u,v in pts])
    ln=37 if a%2==0 else 33
    t.put(R([(9,-5),(ln,-5),(ln,5),(9,5)]),0,5.2,'#8b7d6c')
    for i in range(8): e=5.7*(1-i/8); t.put(R([(9,-e),(ln+.7,-e),(ln+.7,e),(9,e)]),5.2+i*.5,5.7+i*.5,TILE)
t.ng(0,0,13.5,0,8.5,'#8b7d6c',8)
for i in range(9): t.ng(0,0,15.5-i*.85,8.5+i*.42,8.92+i*.42,TILE,8)
t.ng(0,0,7.9,11,21,'#7c7164',8)
for a in range(8):
    q=a*math.pi/4; t.put(translate(rotate(sbox(-1.1,-.3,1.1,.3),math.degrees(q)+90,origin=(0,0)),7.35*math.cos(q),7.35*math.sin(q)),13,18.6,'#e9e2d2')
    t.rev(8*math.cos(q+math.pi/8),8*math.sin(q+math.pi/8),19,25,lambda k:.75*(1-k)+.1,'#c9bda6',8,6)
t.ng(0,0,8.6,21,21.7,'#c9bda6',8); t.rev(0,0,21.7,33,lambda k:8.4*(1-k)**1.08,TILE,8,18); t.kalash(0,0,32,35.5,.45)
g=fp(73.87459,18.51936,20,300); x=rect(g); t=L('ohel','Ohel David Synagogue','लाल देऊळ',x[0],x[1],x[4],ringof(g,1.5),18,lift=34,cat='Synagogue'); w,d=x[2],x[3]
t.arcade(0,0,w*.92,d*.6,0,10,BRICK,'#f0e4d0',3.2); t.gable(0,0,w*.94,d*.64,10,16,'#7d4334'); t.arcade(4,0,9,d*.95,0,10,BRICK,'#f0e4d0',3)
for i in range(8): t.box(4,0,9.4*(1-i/8),d*.97,10+i*.7,10.7+i*.7,'#7d4334')
t.arcade(-w/2+3,0,7,7,0,23,BRICK,'#f0e4d0',2.4); t.box(-w/2+3,0,8,8,23,23.8,'#e6d8c0'); t.rev(-w/2+3,0,23.8,33,lambda k:4.9*(1-k),'#7d4334',4,14)
t=L('panch','Panch Haud Church Tower','पंच हौद',73.86090,18.50516,9,9,18.4,lift=38,cat='Church')
for i in range(5): t.arcade(0,0,9-i*.35,9-i*.35,i*6,i*6+5.5,'#8f7a68','#3d322a',2.8); t.box(0,0,9.8-i*.35,9.8-i*.35,i*6+5.5,i*6+6,'#c9b9a0')
t.rev(0,0,30,38,lambda k:5.4*(1-k),TILE,4,12)
st=[(BG[i],B[i][0]) for i in BT.query(Point(*((np.array([73.8740,18.5284])-O)*K)).buffer(190)) if BG[i].area>1200]
x=rect(max(st,key=lambda q:q[0].minimum_rotated_rectangle.length)[0]) if st else (73.8741,18.5285,120,18,4)
t=L('station','Pune Junction','पुणे जंक्शन',73.8742,18.52865,4,None,17,lift=22,cat='Railway station'); g0=translate(rotate(sbox(-62,-9,62,9),4),*t.o); EX.append(ringof(g0,2))
t.arcade(0,0,120,15,0,5,'#e8dcc0','#5b4a3a',4); t.box(0,0,122,17,5,5.5,'#b0562f'); t.arcade(0,0,118,13,5.5,10,'#e8dcc0','#5b4a3a',4); t.gable(0,0,121,16,10,13,TILE)
t.arcade(0,-1,24,18,0,14.5,'#e8dcc0','#5b4a3a',4); t.hip(0,-1,27,21,14.5,19,TILE); t.box(0,-10.3,14,.5,10.8,13.4,'#20489b')
x=rect(fp(73.83902,18.52275,20,500)); t=L('fergusson','Fergusson College','फर्ग्युसन महाविद्यालय',x[0],x[1],x[4],27,17.6,lift=22,cat='College'); w,d=x[2],x[3]
t.arcade(0,0,w,d*.6,0,9,'#8d8478','#3f372f',3.2); t.gable(0,0,w+1,d*.64,9,13,TILE); t.arcade(0,0,12,d,0,10,'#8d8478','#3f372f',3); t.hip(0,0,13.5,d+1.5,10,15,TILE); t.ng(0,0,2.4,14,17,'#c9bda6',8); t.dome(0,0,2.6,17,19.5,'#b7a98f'); t.kalash(0,0,19.3,21,.25)
t=L('shinde','Shinde Chhatri','शिंदे छत्री',73.89736,18.49150,2,None,17.6,lift=24,cat='Memorial'); g0=translate(rotate(sbox(-36,-24,36,24),2),*t.o); EX.append(ringof(g0,1))
t.ring(0,0,74,48,1,0,3,BASALT); t.box(0,0,44,22,0,1.4,'#8f867b'); t.arcade(-8,0,26,18,1.4,10,'#d6a25c','#5c3a24',3); t.box(-8,0,27.5,19.5,10,10.8,WHITE); t.arcade(13,0,13,13,1.4,9,'#8a7f72','#3d332b',2.4); t.shikhar(13,0,11,9,23,'#8a7f72',GOLD,5)
for a in(-20,4):
    for b in(-8.5,8.5): t.ng(a,b,1.3,10.8,13,WHITE,8); t.dome(a,b,1.6,13,14.8,'#d6a25c',8,5)

# --- Memorials, modern icons
t=L('warmem','National War Memorial','राष्ट्रीय युद्ध स्मारक',73.88966,18.52307,0,14,18,lift=30,cat='Memorial')
t.ng(0,0,12,0,.8,'#d8d0c2',24); t.ng(0,0,6,.8,2.4,'#e8e2d6',6)
for i in range(22):
    k=i/22; w=1.1+3.6*(1-k)**4+2.4*max(0,k-.55)**1.4*2.4
    for a in(0,120,240): t.put(rotate(sbox(0,-.42,w,.42),a+30,origin=(0,0)),2.4+k*24,2.4+(i+1)/22*24,'#8e4a37')
t=L('osho','Osho Auditorium','ओशो आश्रम',73.88870,18.53690,0,24,17.8,lift=28,cat='Landmark'); t.box(0,0,46,46,0,.6,'#59707c'); t.rev(0,0,.6,25,lambda k:26*(1-k),'#22262b',4,26)
x=rect(fp(73.84869,18.52199,20,400)); t=L('balg','Bal Gandharva Rang Mandir','बालगंधर्व रंगमंदिर',x[0],x[1],x[4],26,17.8,lift=20,cat='Theatre'); w,d=x[2],x[3]
t.box(0,0,w,d,0,8,'#d9c8ac'); t.box(w*.18,0,w*.5,d*.9,8,15,'#b98d63'); t.arcade(-w/2+3,0,8,d*.95,0,6,'#e8dcc4','#4b4038',3)
t=L('trump','Trump Towers','ट्रम्प टॉवर्स',73.90528,18.55018,10,48,16.8,lift=95,cat='Towers')
for a in(-22,22):
    t.box(a,0,34,26,0,8,'#d8dadb')
    for i in range(23): t.box(a,0,28,20,8+i*3.5,10.8+i*3.5,'#7f9bb0'); t.box(a,0,29.4,21.4,10.8+i*3.5,11.5+i*3.5,'#eef1f2')
    t.box(a,0,16,12,88.5,93,'#c8ced2')
def bowl(id,n,mr,lon,lat,rot,rx,ry,h,seat,roof):
    t=L(id,n,mr,lon,lat,rot,max(rx,ry)+6,15.8,lift=h+8,cat='Stadium'); E=lambda k:scale(Point(0,0).buffer(1,quad_segs=16),rx*k,ry*k)
    t.put(E(.64),0,.4,'#79b356'); t.put(E(.6),.4,.45,'#86c162'); t.box(0,0,3.2,22,.45,.55,'#d8c08a')
    for i in range(12): a=.66+i*.028; t.put(E(a+.028).difference(E(a)),0,1.5+h*(i/11)**1.15,seat[i//4%len(seat)])
    r=E(1.03).difference(E(.86)); 
    for a in roof: t.put(r.intersection(rotate(Polygon([(0,0),(400,-260),(400,260)]),a,origin=(0,0))),h+5,h+6,'#f3f5f6')
bowl('mca','MCA Stadium, Gahunje','एमसीए स्टेडियम, गहुंजे',73.70638,18.67371,77,138,128,24,['#3d6fb5','#e9edf0','#d9583f'],(0,180))
bowl('balew','Balewadi Stadium','बालेवाडी स्टेडियम',73.76171,18.57382,94,112,84,14,['#e0862f','#4a86c4'],(90,))

# --- Metro stations: every mapped elevated station gets concourse + barrel canopy
sub=db.execute(f"select nm,g,rail_flags from '{RAW}/segment.parquet' where class='subway'").fetchall()
up=[(('aqua' if 'Aqua' in (n or '') or 'Line 2' in (n or '') else 'purple' if 'Purple' in (n or '') or 'Line 1' in (n or '') else 'pink'),m(shapely.from_geojson(g))) for n,g,f in sub if not any('is_tunnel' in q['values'] for q in f or [])]
LC={'aqua':'#2aa9c9','purple':'#8a3fa8','pink':'#e25a93'}; ns=0
for n,g in db.execute(f"select nm,g from '{RAW}/building.parquet' where class='train_station'").fetchall():
    g=m(shapely.from_geojson(g)); near=[(l,x) for l,x in up if x.distance(g.centroid)<14]
    if g.area<1300 or not near: continue
    x=rect(g); l=near[0][0]; c=ll(g.centroid); ns+=1
    t=L(f'st{ns}',(n or 'Metro station'),'',c.x,c.y,x[4],ringof(g,.5),17,lift=24,cat='Metro'); ICON.pop(); w,d=x[2],min(x[3],24)
    for a in np.arange(-w/2+8,w/2-4,14):
        for b in(-d*.3,d*.3): t.box(a,b,1.8,1.8,0,5.5,'#b9bcbd')
    t.box(0,0,w*.7,d,5.5,10.2,'#dfe3e4'); t.box(0,0,w*.7+.4,d+.4,7.2,8.6,LC[l]); t.box(0,0,w,d*.86,10.2,12.4,'#c5cacc')
    for b in(-1,1): t.box(0,b*d*.42,w,.5,12.4,14,LC[l])
    pg=n and any(k in n for k in('Deccan','Sambhaji'))   # these two stations wear a Maratha pagdi-style roof
    for i in range(9):
        k=i/9; yy=d*.5*math.sqrt(1-k*k); y2=d*.5*math.sqrt(max(0,1-((i+1.15)/9)**2)) if i<8 else 0
        q=sbox(-w/2,-yy,w/2,yy).difference(sbox(-w/2,-y2,w/2,y2)) if y2 else sbox(-w/2,-yy,w/2,yy)
        t.put(q,16+k*(7 if pg else 5),16+(i+1)/9*(7 if pg else 5),('#c8452f' if i%3 else GOLD) if pg else('#eef1f2' if i%4 else LC[l]))
    for a in np.arange(-w/2+4,w/2,12):
        for b in(-1,1): t.box(a,b*d*.46,.5,.5,12.4,16.4,'#8f979a')

# --- Sinhagad ramparts follow the hill, dam wall
t=L('sinhagad','Sinhagad Fort','सिंहगड किल्ला',73.7555,18.3655,0,None,14.6,lift=25,cat='Fort')
for g in atl('monuments','Sinhagad Fort',True):
    ln=g if 'Line' in g.geom_type else g.boundary
    for l in shapely.get_parts(ln):
        for a in np.arange(0,l.length,14):
            q=shapely.ops.substring(l,a,a+14.6); t.put(q.buffer(1.7,cap_style='flat'),0,5.5,'#6f675e',1)
            if int(a/14)%9==0: t.put(l.interpolate(a).buffer(5.5),0,7.5,'#7d746a',1)
t.box(60,60,4,4,0,4,'#b23b32'); 
for i in range(18): t.ng(60,60,2.2-i*.11,4+i*3,7+i*3,'#d8483e' if i%2 else '#f4f4f4',6)
for g in atl('landmarks','Khadakwasla Dam'):
    t=L('khadak','Khadakwasla Dam','खडकवासला धरण',73.76838,18.44176,0,None,15,lift=16,cat='Dam')
    for l in shapely.get_parts(shapely.line_merge(g) if g.geom_type!='LineString' else g):
        for a in np.arange(0,l.length,30): t.put(shapely.ops.substring(l,a,min(a+30.5,l.length)).buffer(4.2,cap_style='flat'),0,9,'#b9b2a5',1); t.put(shapely.ops.substring(l,a,min(a+30.5,l.length)).buffer(4.8,cap_style='flat'),9,9.8,'#d6d0c4',1)
for n,mr,lon,lat,z,cat in [('Khadakwasla Lake','खडकवासला तलाव',73.745,18.435,13.6,'Lake'),('Vetal Tekdi','वेताळ टेकडी',73.8186,18.5253,14.4,'Hill'),('Hinjawadi IT Park','हिंजवडी आयटी पार्क',73.7290,18.5905,15,'IT park'),('EON IT Park, Kharadi','ईऑन आयटी पार्क, खराडी',73.9512,18.5518,16,'IT park'),('Magarpatta Cybercity','मगरपट्टा सायबरसिटी',73.9270,18.5155,15.8,'IT park'),('Swargate','स्वारगेट',73.8583,18.5005,16.6,'Transport hub'),('Pune Airport','पुणे विमानतळ',73.9090,18.5800,15,'Airport'),('Katraj Lake','कात्रज तलाव',73.8605,18.4555,15.6,'Lake')]:
    ICON.append({'id':'','n':n,'mr':mr,'lon':lon,'lat':lat,'z':z,'h':20,'cat':cat})
js=shapely.to_geojson(np.array([f[0] for f in F],dtype=object))
import re
js=[re.sub(r'(\d+\.\d{7})\d+',r'\1',j) for j in js]
open(f'{OUT}/landmarks.geojson','w').write('{"type":"FeatureCollection","features":[\n'+',\n'.join('{"type":"Feature","properties":%s,"geometry":%s}'%(json.dumps(f[1],separators=(',',':')),j) for f,j in zip(F,js))+'\n]}')
open(f'{OUT}/icons.json','w').write('[\n'+',\n'.join(json.dumps(i,ensure_ascii=False) for i in ICON)+'\n]'); json.dump(EX,open(f'{OUT}/landmark_exclude.json','w'))
print('slices',len(F),'icons',len(ICON),'metro stations',ns)
import shapely.ops
