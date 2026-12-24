"""hosted copy of the studio: tiles, elevation and glyphs packed into a few JSON files.  usage: pack.py <pune-map dir> <out dir>"""
import sys,os,glob,json,base64,collections,shutil
R,D=sys.argv[1:3]; P=collections.defaultdict(list); b=lambda f:base64.b64encode(open(f,'rb').read()).decode()
for f in sorted(glob.glob(f'{R}/data/tiles/*/*/*/*.pbf')+glob.glob(f'{R}/data/dem/*/*/*.png')):
    q=os.path.splitext(f)[0].split('/'); g,z,x,y=q[-4],*map(int,q[-3:]); P['low' if z<12 else f'{x>>(z-12)}-{y>>(z-12)}'].append([f'{g}/{z}/{x}/{y}',b(f)])
for f in glob.glob(f'{R}/fonts/*/*.pbf'): q=os.path.splitext(f)[0].split('/'); P['fonts'].append([f'fonts/{q[-2]}/{q[-1]}',b(f)])
os.makedirs(f'{D}/packs',exist_ok=True); os.makedirs(f'{D}/data',exist_ok=True)
for k,v in P.items(): open(f'{D}/packs/{k}.json','w').write('[\n'+',\n'.join(json.dumps(r) for r in v)+'\n]')
for f in ['style.js','map.js','lib/maplibre-gl.js','lib/maplibre-gl.css','lib/mp4-muxer.js','fonts/mukta_Medium.ttf','fonts/mukta_Bold.ttf']+['data/'+x for x in ('icons.json','places.json','areas.json','aliases.json','traffic.json','trains.json')]:
    os.makedirs(os.path.dirname(f'{D}/{f}') or D,exist_ok=True); shutil.copy(f'{R}/{f}',f'{D}/{f}')
shutil.copy(f'{R}/data/landmarks.geojson',f'{D}/data/landmarks.json')
s=open(f'{D}/map.js').read(); open(f'{D}/map.js','w').write(s.replace('landmarks.geojson','landmarks.json'))
s=open(f'{R}/index.html').read(); open(f'{D}/index.html','w').write(s.replace('<script src="lib/maplibre-gl.js">','<script>window.PUNE_PACKED = true</script>\n<script src="lib/maplibre-gl.js">'))
fs=[os.path.join(a,f) for a,_,c in os.walk(D) for f in c]; print(len(fs),'files',sum(map(os.path.getsize,fs))//2**20,'MB; largest',max((os.path.getsize(f)//2**10,f) for f in fs))
