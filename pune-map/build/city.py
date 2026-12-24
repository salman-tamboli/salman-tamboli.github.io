"""raw open data -> GeoJSON layers for tippecanoe.  usage: city.py <raw dir> <atlas dir> <out dir> <step>
steps (independent, run side by side): ground | roads | buildings, then shadows | trees | labels"""
import sys,json,math,zlib,os
import numpy as np, duckdb, shapely
from shapely import STRtree
from multiprocessing import Pool
RAW,ATLAS,OUT,STEP=sys.argv[1:5]
O=np.array([73.85,18.52]); K=np.array([105567.,110650.])     # local metres
m=lambda g:shapely.transform(g,lambda a:(a[:,:2]-O)*K)
ll=lambda g:shapely.transform(g,lambda a:a[:,:2]/K+O)
db=duckdb.connect()
def rows(t,cols,where='true'):
    r=db.execute(f"select {cols},g from '{RAW}/{t}.parquet' where {where}").fetchall()
    return [x[:-1] for x in r], m(shapely.force_2d(shapely.from_geojson([x[-1] for x in r])))
def dump(name,feats):
    """feats: (geometry in metres, props, minzoom)"""
    feats=[f for f in feats if f[0] is not None and not f[0].is_empty]
    js=shapely.to_geojson(shapely.set_precision(ll(np.array([f[0] for f in feats],dtype=object)),1e-6,mode='pointwise'))
    with open(f'{OUT}/{name}.ndjson','w') as fh:
        for j,(g,p,z) in zip(js,feats):
            fh.write(json.dumps({'type':'Feature','tippecanoe':{'minzoom':z},'properties':{k:v for k,v in p.items() if v not in (None,'',0,False)}},ensure_ascii=False)[:-1]+',"geometry":'+j+'}\n')
    print(name,len(feats),flush=True)
h01=lambda s:(zlib.crc32(str(s).encode())%10007)/10007
deva=lambda s:any('\u0900'<=c<='\u097f' for c in s or '')
lat=lambda s:''.join(c for c in s if ord(c)<512 or 7680<=ord(c)<8448).strip() if s else s      # glyph ranges shipped in fonts/
def names(nm,cm):
    cm=dict(cm or {}); mr=cm.get('mr') or (nm if deva(nm) else None) or cm.get('hi'); en=cm.get('en') or (None if deva(nm) else nm)
    return en or mr, mr
LAND=[('building','')]
LU={'park':'park','garden':'park','recreation_ground':'park','playground':'park','theme_park':'park','resort':'park','grass':'grass','meadow':'grass','golf_course':'golf','fairway':'fairway','green':'green','tee':'green','bunker':'sand','flowerbed':'park','plant_nursery':'park','orchard':'park','greenhouse_horticulture':'farm','farmland':'farm','farmyard':'farm','pitch':'pitch','track':'pitch','stadium':'pitch','cemetery':'cemetery','school':'edu','college':'edu','university':'edu','education':'edu','kindergarten':'edu','military_school':'edu','hospital':'med','clinic':'med','military':'mil','airfield':'mil','industrial':'ind','works':'ind','railway':'rail','commercial':'com','retail':'com','quarry':'sand','construction':'sand','greenfield':'sand','brownfield':'sand','residential':'res','pedestrian':'ped','religious':'ped'}
LN={'wood':'wood','forest':'wood','scrub':'scrub','heath':'scrub','shrub':'scrub','grassland':'grass','grass':'grass','wetland':'grass','bare_rock':'sand','scree':'sand'}
OLD=shapely.box(*((np.array([73.8455,18.4975])-O)*K),*((np.array([73.8735,18.5255])-O)*K))
NEW=[(73.945,18.552,2200),(73.738,18.592,3200),(73.765,18.6,2200),(73.782,18.562,2300),(73.77,18.578,1500),(73.745,18.63,2200),(73.93,18.515,1700),(73.915,18.46,1900),(73.895,18.455,1900),(73.77,18.515,1300),(73.98,18.58,2200),(73.912,18.566,1200),(73.805,18.60,1700),(73.80,18.455,1600),(73.955,18.47,2000),(73.84,18.655,1700)]

def ground():
    f=[];w=[]
    for (nm,cm,c),g in zip(*rows('land_use','nm,cm,class')):
        k=LU.get(c)
        if k and g.geom_type.endswith('Polygon'): f.append((g,{'k':k},10 if g.area>6e4 else 13))
    for (c,),g in zip(*rows('land','class')):
        k=LN.get(c)
        if k and g.geom_type.endswith('Polygon'): f.append((g,{'k':k},10 if g.area>6e4 else 13))
    f.sort(key=lambda x:-x[0].area)
    for (nm,cm,c),g in zip(*rows('water','nm,cm,class')):
        n,mr=names(nm,cm)
        if g.geom_type.endswith('Polygon'): w.append((g,{'k':'pool' if c=='swimming_pool' else 'water','n':n},10 if g.area>2e4 else 13))
        elif 'Line' in g.geom_type: w.append((g,{'k':c,'n':n},10 if c=='river' else 13))
    dump('land',f); dump('water',w)

def cut(line,vals):
    """[(value,between)] -> pieces of a line with their value"""
    L=line.length; b=sorted({0.,1.}|{x for v,r in vals for x in (r or [])})
    for a,z in zip(b,b[1:]):
        if (z-a)*L<.5: continue
        mid=(a+z)/2; yield shapely.ops.substring(line,a,z,normalized=True),{v for v,r in vals if not r or r[0]<=mid<=r[1]}
def chain(lines):
    g=shapely.line_merge(shapely.union_all(np.array(lines,dtype=object))) if lines else None
    return [] if g is None else list(shapely.get_parts(g))
def slab(line,a,b,w):
    return shapely.buffer(shapely.ops.substring(line,a,b),w/2,cap_style='flat',join_style='mitre')
W={'motorway':14,'trunk':12,'primary':10.5,'secondary':9,'tertiary':7.5,'unclassified':6,'residential':5.5,'living_street':4.5,'unknown':4,'service':3.6,'pedestrian':4,'footway':2,'path':1.6,'steps':2,'cycleway':2,'track':3}
def roads():
    import shapely.ops
    from collections import defaultdict
    out=[];br=defaultdict(list);tr=defaultdict(list);rl=[];mt=defaultdict(list);traf=defaultdict(list)
    Z={'motorway':10,'trunk':10,'primary':10,'secondary':11,'tertiary':12,'residential':13,'unclassified':13,'living_street':13}
    for (nm,cm,st,c,rf,rlf,lv,ar),g in zip(*rows('segment','nm,cm,subtype,class,road_flags,rail_flags,level_rules,ar')):
        n,mr=names(nm,cm); fl=(rf if st=='road' else rlf) or []
        if st=='road':
            ow=any(a.get('access_type')=='denied' and (a.get('when') or {}).get('heading')=='backward' for a in ar or [])
            v=[(x,f['between']) for f in fl for x in f['values'] if x in('is_bridge','is_tunnel','is_link','is_under_construction')]
            for p,s in cut(g,v):
                b='is_bridge' in s
                out.append((p,{'k':c,'n':n,'br':b,'tn':'is_tunnel' in s,'lk':'is_link' in s},Z.get(c,14)))
                if b and c in('motorway','trunk','primary','secondary','tertiary') : br[(c,ow)].append(p)
                if c in('motorway','trunk','primary','secondary','tertiary') and 'is_tunnel' not in s: traf[(c,ow)].append(p)
        elif st=='rail':
            v=[(x,f['between']) for f in fl for x in f['values']]
            line='purple' if 'Purple' in (nm or '') or 'Line 1' in (nm or '') else 'aqua' if 'Aqua' in (nm or '') or 'Line 2' in (nm or '') else 'pink' if 'Line 3' in (nm or '') or 'Pink' in (nm or '') else ''
            for p,s in cut(g,v):
                sub=c=='subway'; tn='is_tunnel' in s
                rl.append((p,{'k':'metro' if sub else 'rail','l':line,'n':n if sub else None,'tn':tn,'uc':'is_under_construction' in s},10))
                if sub and not tn and line: mt[line].append(p)
                if sub and line and not tn: tr[line].append(p)
    
    for x in out: x[1]['n']=None if deva(x[1]['n']) else lat(x[1]['n'])      # line labels use Latin glyphs only
    dump('road',out); dump('rail',rl)
    # flyovers and river bridges as raised decks with ramps and piers
    dk=[]
    for (c,ow),ls in br.items():
        w=W[c]*(1 if ow else 1.35)
        for l in chain(ls):
            L=l.length
            if L<22: continue
            top=min(6.5,L*.06); n=max(3,int(L/7)); 
            for i in range(n):
                a,b=L*i/n,L*(i+1)/n; s=(a+b)/2; h=min(top,.5+min(s,L-s)*.11)
                dk.append((slab(l,a,b+.2,w),{'h':round(h+.9,1),'b':round(max(0,h-.6),1) if h>2.2 else 0,'k':'deck'},14))
            if top>4:
                for s in np.arange(30,L-25,28.):
                    q=l.interpolate(s); h=min(top,.5+min(s,L-s)*.11)
                    if h>3: dk.append((q.buffer(1.1,quad_segs=2),{'h':round(h-.5,1),'k':'pier'},14))
    # metro viaduct: one deck per line pair of tracks
    for line,ls in mt.items():
        body=shapely.union_all(shapely.buffer(np.array(ls,dtype=object),4.2,cap_style='square'))
        for p in shapely.get_parts(body.buffer(1.5).buffer(-1.5)):
            if p.area<900: continue
            cell=[shapely.box(x,y,x+160,y+160) for x in np.arange(p.bounds[0],p.bounds[2],160) for y in np.arange(p.bounds[1],p.bounds[3],160)]
            for c in cell:
                q=p.intersection(c)
                for q in shapely.get_parts(q):
                    if q.geom_type!='Polygon' or q.area<4: continue
                    dk.append((q,{'h':12.2,'b':10.4,'k':'viaduct'},13)); 
                    e=q.difference(p.buffer(-.7))
                    dk.append((e,{'h':13.4,'b':12.2,'k':line},13))
        for l in chain(ls)[:]:
            for s in np.arange(14,l.length-5,28.): dk.append((l.interpolate(s).buffer(1.15,quad_segs=2),{'h':10.4,'k':'pier'},14))
    dump('deck',dk)
    pack=lambda l:np.round(np.asarray(ll(l.simplify(1.2)).coords)*1e5).astype(int)
    def enc(l): a=pack(l); return [int(a[0][0]),int(a[0][1])]+np.diff(a,axis=0).ravel().tolist()
    T=[[['motorway','trunk','primary','secondary','tertiary'].index(c),int(ow),*enc(l)] for (c,ow),ls in traf.items() for l in chain(ls) if l.length>70]
    json.dump(T,open(f'{OUT}/traffic.json','w'),separators=(',',':')); print('traffic',len(T))
    M=[]
    for line,ls in tr.items():
        tun=shapely.union_all(np.array([g for g,p,z in rl if p.get('tn') and p['l']==line] or [shapely.Point(1e7,1e7)],dtype=object)).buffer(3)
        for l in chain(ls):
            if l.length>1500: M.append([line,enc(l),[int(tun.contains(shapely.Point(l.coords[0])))] ])
    json.dump(M,open(f'{OUT}/trains.json','w'),separators=(',',':')); print('trains',[(x[0],len(x[1])//2) for x in M])

def _shadow(a):
    geo,hs,cell=a; hs=np.minimum(hs,45); d=np.c_[hs*.62,hs*-.42]
    c,ix=shapely.get_coordinates(geo,return_index=True); moved=shapely.set_coordinates(geo.copy(),c+d[ix])
    hull=shapely.convex_hull(shapely.union(geo,moved)); out=[hull]
    # broken outlines (towers, courtyards) get the exact sweep, the rest are near-convex
    odd=(shapely.area(geo)<.88*shapely.area(shapely.convex_hull(geo)))&(shapely.area(geo)>200)
    if odd.any():
        out=[hull[~odd]]
        for g,v in zip(geo[odd],d[odd]):
            for p in shapely.get_parts(g):
                e=np.asarray(p.exterior.coords)[:-1]; n=np.roll(e,-1,0); out.append(np.array([shapely.Polygon(e+v)]))
                q=np.stack([e,n,n+v,e+v,e],1); out.append(shapely.buffer(shapely.polygons(q),0))
    u=shapely.union_all(np.concatenate(out),grid_size=.25)
    return shapely.simplify(u.intersection(shapely.box(*cell)),.4)
def buildings():
    R,G=rows('building','id,nm,cm,class,subtype,height,num_floors')
    ok=shapely.get_type_id(G)==3; ok|=shapely.get_type_id(G)==6
    ex=json.load(open(f'{OUT}/landmark_exclude.json')); X=STRtree([m(shapely.Polygon(e)) for e in ex]); rp=shapely.point_on_surface(G)
    ok[X.query(rp,predicate='within')[0]]=False
    ix=np.nonzero(ok)[0]; G=shapely.simplify(G[ix],.25); R=[R[i] for i in ix]; rp=rp[ix]; A=shapely.area(G); xy=shapely.get_coordinates(rp)
    lu,LG=rows('land_use','class',"class in ('industrial','works','commercial')"); t=STRtree(LG); q=t.query(rp,predicate='within')
    ind=np.zeros(len(A),int); ind[q[0]]=[1 if lu[j][0]!='commercial' else 2 for j in q[1]]
    old=shapely.within(rp,OLD); new=np.zeros(len(A),bool)
    for x,y,r in NEW: new|=np.hypot(*(xy-(np.array([x,y])-O)*K).T)<r
    u=np.array([h01(r[0]) for r in R]); v=np.array([h01(r[0]+'c') for r in R])
    pp=4*math.pi*A/np.maximum(shapely.length(G),1)**2      # compactness: real towers have broken outlines
    fl=np.select([A<45,A<110,A<230,A<750,A<1800],[1,1+(u*1.8),2+u*2.2,4+u*3.5,4+u*5],3+u*3)
    fl=np.where(old,np.select([A<40,A<120,A<300],[1+u*1.6,2+u*2,3+u*2],4+u*1.6),fl)
    hi=new&(A>280)&(A<2200)&~old; fl=np.where(hi,8+u*u*17,fl)
    fl=np.where((ind==1)&~hi,1.6+u*1.2,fl); fl=np.where((ind==2)&(A>500),5+u*9,fl)
    H=np.round(np.floor(fl)*3.1+.6+u,1)
    for i,r in enumerate(R):
        if r[5] and r[5]<130 and not (r[6] and r[5]>5.5*r[6]): H[i]=r[5]      # 60 m with 4 floors was entered in feet: trust the floors
        elif r[6] and not (old[i] and r[6]>9): H[i]=r[6]*3.15+1
        elif r[3]=='train_station': H[i]=19 if A[i]>900 else 9
    for x,y,r,mn,h in [(73.9515,18.5515,330,2500,48),(73.9480,18.5521,190,500,64),(73.9271,18.5155,330,1200,46),(73.9471,18.5170,130,300,72)]:   # EON, World Trade Center, Cybercity, Amanora Future Towers
        k=(np.hypot(*(xy-(np.array([x,y])-O)*K).T)<r)&(A>mn); H[k]=np.round(h*(.82+.18*u[k]),1)
    col=(v*8).astype(int); col=np.where((ind==1)&(A>250),8+(v*3).astype(int),col); col=np.where((A<70)&(v>.45)&~old,10+(v*20).astype(int)%2,col); col=np.where(old&(v>.76)&(H<14),12+(v*50).astype(int)%2,col)
    F=[]
    for i,(g,r) in enumerate(zip(G,R)):
        n,mr=names(r[1],r[2]) if A[i]>250 else (None,None)
        F.append((g,{'h':float(H[i]),'c':int(col[i])},12 if A[i]>2500 else 13 if A[i]>330 or H[i]>22 else 14))
    dump('building',F)
    import pickle; pickle.dump((shapely.to_wkb(G),H),open(f'{OUT}/bld.pkl','wb'))
def shadows():
    import pickle; w,H=pickle.load(open(f'{OUT}/bld.pkl','rb')); G=shapely.from_wkb(w); S=250; cells={}
    B=shapely.bounds(G); d=np.minimum(H,45)
    X0=(B[:,0]//S).astype(int); X1=((B[:,2]+.62*d)//S).astype(int); Y0=((B[:,1]-.42*d)//S).astype(int); Y1=(B[:,3]//S).astype(int)
    for i,(a,b,c,e) in enumerate(zip(X0.tolist(),X1.tolist(),Y0.tolist(),Y1.tolist())):
        for x in range(a,b+1):
            for y in range(c,e+1): cells.setdefault((x,y),[]).append(i)
    jobs=[(G[v],H[v],(k[0]*S,k[1]*S,k[0]*S+S,k[1]*S+S)) for k,v in cells.items()]; jobs.sort(key=lambda j:-len(j[0]))
    with Pool(4) as p: s=p.map(_shadow,jobs,chunksize=16)
    dump('shadow',[(q,{},14) for g in s for q in shapely.get_parts(g) if q.geom_type=='Polygon' and q.area>1.5])

def ngon(x,y,r,a,n=6):
    t=a+np.arange(n)*2*math.pi/n; return shapely.Polygon(np.c_[x+r*np.cos(t),y+r*np.sin(t)])
def trees():
    rng=np.random.default_rng(7); P=[]
    _,T=rows('land','class',"class='tree'"); P.append(shapely.get_coordinates(T)); nreal=len(P[0])
    _,TR=rows('land','class',"class='tree_row'")
    for l in TR:
        if 'Line' not in l.geom_type: continue
        P.append(shapely.get_coordinates(shapely.line_interpolate_point(l,np.arange(0,l.length,8.))))
    # decorative planting where the ground is mapped as green or campus
    D={'park':1/260,'garden':1/200,'wood':1/700,'forest':1/700,'scrub':1/2200,'university':1/520,'college':1/600,'golf_course':1/900,'military':1/1500,'cemetery':1/350,'grass':1/500,'grassland':1/1200}
    a=rows('land_use','class'); b=rows('land','class'); B=[]
    for (c,),g in list(zip(*a))+list(zip(*b)):
        if c in D and g.geom_type.endswith('Polygon') and g.area>150:
            n=min(int(g.area*D[c]),6000); x0,y0,x1,y1=g.bounds; k=int(n*(x1-x0)*(y1-y0)/g.area)+1
            q=rng.uniform([x0,y0],[x1,y1],(min(k,60000),2)); shapely.prepare(g); B.append(q[shapely.contains_xy(g,q[:,0],q[:,1])])
    # street trees along main roads (both kerbs)
    for (c,),g in zip(*rows('segment','class',"subtype='road' and class in ('trunk','primary','secondary','tertiary','residential')")):
        st=26 if c!='residential' else 48; 
        for side in(-1,1):
            s=np.arange(rng.uniform(4,st),g.length-3,st)
            if not len(s): continue
            s=s[rng.random(len(s))<(.5 if c!='residential' else .13)]
            if not len(s): continue
            p=shapely.get_coordinates(shapely.line_interpolate_point(g,s)); q=shapely.get_coordinates(shapely.line_interpolate_point(g,s+1)); d=q-p; d/=np.maximum(np.hypot(*d.T),1e-6)[:,None]
            B.append(p+np.c_[-d[:,1],d[:,0]]*side*(W[c]/2+3.2+rng.random((len(s),1))*1.5))
    P.append(np.concatenate(B)); P=np.concatenate(P)
    _,G=rows('building','id'); tb=STRtree(G); pt=shapely.points(P); bad=np.zeros(len(P),bool); bad[tb.query(shapely.buffer(pt,1.6,quad_segs=1),predicate='intersects')[0]]=True
    _,WG=rows('water','class',"class<>'swimming_pool'"); WG=np.array([g for g in WG if g.geom_type.endswith('Polygon')],dtype=object); bad[STRtree(WG).query(pt,predicate='within')[0]]=True
    rd=rows('segment','class',"subtype='road'"); buf=shapely.buffer(rd[1],np.array([W.get(c[0],4)/2+.8 for c in rd[0]]),quad_segs=2); bad[nreal:][STRtree(buf).query(pt[nreal:],predicate='within')[0]]=True
    P=P[~bad]; u=rng.random((len(P),4)); F=[];S=[]
    for (x,y),(a,b,c,d) in zip(P,u):
        r=2.1+b*2.4; h=5.5+a*6; k=int(c*4)
        F.append((ngon(x,y,r,d*6),{'h':round(h*.78,1),'b':round(h*.28,1),'c':k},14)); F.append((ngon(x+.3,y+.2,r*.62,d*3,5),{'h':round(h,1),'b':round(h*.78,1),'c':k},14))
    dump('tree',F); print('trees',len(P),'mapped',nreal)

CAT={'hindu_place_of_worship':'temple','christian_place_of_worship':'church','muslim_place_of_worship':'mosque','place_of_worship':'temple','hospital':'hospital','college_university':'college','park':'park','shopping_mall':'mall','hotel':'hotel','gas_station':'fuel','restaurant':'food','casual_eatery':'food','fast_food_restaurant':'food','cafe':'cafe','coffee_shop':'cafe','bank_or_credit_union':'bank','museum':'museum','movie_theater':'cinema','cinema':'cinema','bakery':'food','government_office':'gov','police_station':'police','library':'college','performing_arts_venue':'museum','stadium_arena':'sport','pharmacy_and_drug_store':'pharmacy','food_and_beverage_store':'shop','bar':'food'}
# corrections to names in the source data, and well-known areas it lacks as points
MR={'Shukrawar Peth':'शुक्रवार पेठ','Guruwar Peth':'गुरुवार पेठ','Wakad Chowk':'वाकड चौक','Bavdhan':'बावधन','Pashan circle':'पाषाण सर्कल','Kalyani Nagar':'कल्याणी नगर','Mukund Nagar':'मुकुंद नगर','Anandnagar':'आनंदनगर','Talawade Gaon':'तळवडे','Fursungi':'फुरसुंगी','Pune Cantonment':'पुणे कॅन्टोन्मेंट','Maan MIDC Circle - Phase 2':'माण एमआयडीसी सर्कल - फेज २','Mahatma Phule Mandai':'महात्मा फुले मंडई','Civil Court':'सिव्हिल कोर्ट','Ghoradeshwar':'घोरवडेश्वर','Baner Gaon':'बाणेर गाव'}
KEY='Pimpri-Chinchwad,Shivajinagar,Kothrud,Hadapsar,Hinjawadi,Koregaon Park,Swargate,Camp,Kharadi,Baner,Wakad,Viman Nagar,Katraj,Pimpri,Chinchwad,Nigdi,Bhosari,Aundh,Warje,Kondhwa,Yerawada,Wagholi,Pashan,Khadki,Magarpatta,Sadashiv Peth,Kasba Peth,Undri,Bavdhan,Balewadi,Dhankawadi,Bibwewadi,Lohegaon,Deccan Gymkhana,Budhwar Peth,Shukrawar Peth,Narayan Peth,Shaniwar Peth,Akurdi,Moshi,Kalyani Nagar,NIBM,Khadakwasla,Alandi'.split(',')
AREAS=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'areas.json')))
OSM={'temple':('temple',2.2),'church':('church',2.4),'mosque':('mosque',2.4),'hospital':('hospital',2.5),'university':('college',2.1),'college':('college',2.6),'school':('college',4.2),'park':('park',2.7),'garden':('park',3.4),'hotel':('hotel',3.5),'library':('college',4),'stadium':('sport',1.6),'theme_park':('park',2.3)}
def labels():
    P=[];S=[]
    for (nm,cm,st,c),g in zip(*rows('division','nm,cm,subtype,class')):
        n,mr=names(nm,cm)
        if not n or st=='county' or 'Ward' in n: continue
        r=1 if c=='city' else 2 if c=='town' or st=='macrohood' else 3 if c=='village' else 4
        P.append((g,{'n':n,'mr':mr,'r':r},{1:10,2:11,3:12,4:13}[r])); S.append((n,mr,'Area',g,{1:12,2:14.2,3:14.4,4:15.4}[r]))
    for x in json.load(open(f'{ATLAS}/peths.geojson'))['features']:
        p=x['properties']; g=m(shapely.geometry.shape(x['geometry']))
        if p['label'] not in {q[1]['n'] for q in P} and p['label']!='Peth': P.append((g,{'n':p['label'],'mr':p.get('name:mr'),'r':2},12)); S.append((p['label'],p.get('name:mr'),'Peth',g,15.6))
    for n,mr,x,y in AREAS:
        g=shapely.Point(*((np.array([x,y])-O)*K)); P=[q for q in P if q[1]['n']!=n or q[0].distance(g)>1500]; P.append((g,{'n':n,'mr':mr,'r':2},11)); S.append((n,mr,'Area',g,14.6))
    for q in P: q[1]['mr']=MR.get(q[1]['n'],q[1].get('mr'))
    for q in P:
        n=q[1]['n']; q[1]['r']=1 if n=='Pune' else 2 if n in KEY else 2.5 if q[1]['r']<3 else q[1]['r']
    P.sort(key=lambda q:q[1]['r']); keep=[]                       # the same name twice within 5 km is one area
    for q in P:
        if not any(k[1]['n']==q[1]['n'] and k[0].distance(q[0])<5000 for k in keep): keep.append(q)
    P=keep
    json.dump([[q[1]['n'],q[1].get('mr') or '',*(np.array([q[0].x,q[0].y])/K+O).round(5).tolist(),q[1]['r']] for q in sorted(P,key=lambda q:(q[1]['r'],KEY.index(q[1]['n']) if q[1]['n'] in KEY else 99))],open(f'{OUT}/areas.json','w'),ensure_ascii=False,separators=(',',':')); print('areas',len(P))
    ex=shapely.union_all([m(shapely.Polygon(e)).buffer(4) for e in json.load(open(f'{OUT}/landmark_exclude.json'))]); shapely.prepare(ex)
    F=[];seen=[]
    rk={'temple':3.4,'hospital':4.2,'college':4.4,'mall':2.2,'hotel':4,'museum':2,'park':3,'cinema':3,'gov':4,'police':4,'sport':2}
    q=[(n,c,f,g) for (n,c,f),g in zip(*rows('place','nm,cat,confidence',"confidence>.72 and cat is not null and length(nm) between 3 and 34"))if c in CAT and not deva(n)]
    q.sort(key=lambda a:(rk.get(CAT[a[1]],5),-a[2]))
    near=set(); wd=set()
    for t in('building','land_use'):          # mapped in OpenStreetMap by hand: shown first
        for (nm,cm,c),g in zip(*rows(t,'nm,cm,class',"nm is not null and class in ('"+"','".join(OSM)+"')")):
            n,mr=names(nm,cm); pt=shapely.point_on_surface(g); a=g.area
            if deva(n) or len(n)<4 or len(n)>38 or n.lower() in('school','hospital','college','office','garden','park','temple') or ex.contains(pt) or (c in('park','garden') and a<1500): continue
            key=(n.lower()[:9],int(pt.x//400),int(pt.y//400))
            if key in wd: continue
            wd.add(key); k,r=OSM[c]; r-=min(.5,a/2e5); F.append((pt,{'n':n,'mr':mr,'k':k,'r':round(r,2)},13 if r<2.5 else 14)); S.append((n,mr,k.capitalize(),pt,16.6)); near.add((n.lower()[:10],int(pt.x//150),int(pt.y//150)))
    WORD={'hospital':('hospital','clinic','nursing','medical'),'college':('college','university','institute','vidyal','school','academy'),'temple':('mandir','temple','math','ganpati','devi','datta','maruti','vitthal'),'mall':('mall','market','plaza','centre','center'),'hotel':('hotel','inn','resort','residency','lodge','suites','marriott','hyatt','lemon','ginger','treebo')}
    for n,c,f,g in q:
        cell=(n.lower()[:10],int(g.x//150),int(g.y//150))
        if cell in near: continue
        k=CAT[c]; r=rk.get(k,5)
        if ex.contains(g) or (k in WORD and not any(w in n.lower() for w in WORD[k])) or f<(.88 if r>4 else .8): continue
        near.add(cell)
        if r==5 and f<.8: continue
        F.append((g,{'n':n,'k':k,'r':r+(1-f)},14 if r>2 else 13))
        if f>.85 or r<5: S.append((n,None,k.capitalize(),g,17))
    for (nm,cm,c),g in zip(*rows('infrastructure','nm,cm,class',"class in ('bus_stop','railway_station','bus_station') and nm is not null")):
        n,mr=names(nm,cm); 
        if deva(n): continue
        if g.geom_type=='Point' or c!='bus_stop': F.append((g.representative_point(),{'n':n,'mr':mr,'k':{'bus_stop':'bus','bus_station':'busstn','railway_station':'train'}[c],'r':{'bus_stop':6,'bus_station':3,'railway_station':1}[c]},{'bus_stop':14,'bus_station':14,'railway_station':12}[c]))
    st=set()
    for (nm,cm),g in zip(*rows('infrastructure','nm,cm',"class='subway_station' and nm is not null")):
        n,mr=names(nm,cm)
        if n in st: continue
        mr=MR.get(n,mr); st.add(n); c=g.representative_point(); F.append((c,{'n':n,'mr':mr,'k':'metro','r':1},12)); S.append((n+' Metro',mr,'Metro station',c,17))
    for x in F: x[1]['n']=lat(x[1]['n'])
    dump('poi',[x for x in F if len(x[1]['n'])>2])
    for f,cat,z in [('landmarks','Landmark',16.6),('monuments','Monument',17),('chowks','Chowk',17),('bridges','Bridge',16.8),('hills','Hill',14.6),('lakes','Lake',15),('it_parks','IT park',16.4),('railway','Railway',16.4),('education','College',16.4),('malls','Mall',16.8),('roads','Road',15.4)]:
        for x in json.load(open(f'{ATLAS}/{f}.geojson'))['features']:
            p=x['properties']
            if p.get('kind')=='areas': continue
            g=m(shapely.force_2d(shapely.geometry.shape(x['geometry']))); S.append((p['label'],p.get('name:mr'),cat,g.representative_point() if 'Line' not in g.geom_type else g.interpolate(.5,normalized=True) if g.geom_type=='LineString' else g.representative_point(),z))
    lon0,lat0,lon1,lat1=73.68,18.35,74.02,18.70; seen=set(); R=[]
    for n,mr,c,g,z in S:
        b=n.replace(' Metro',''); mr=MR.get(b,mr)
        x,y=(np.array([g.x,g.y])/K+O).round(5).tolist() if g.geom_type=='Point' else (np.array(g.centroid.coords[0])/K+O).round(5).tolist()
        key=(n.lower(),round(x*150),round(y*150))
        if key in seen or not(lon0<x<lon1 and lat0<y<lat1): continue
        seen.add(key); R.append([n,mr or '',c,x,y,z])
    open(f'{OUT}/places.json','w').write('[\n'+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in R)+'\n]'); print('search',len(R))
import shapely.geometry,shapely.ops
globals()[STEP]()
