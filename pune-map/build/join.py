"""merge per-layer .mbtiles into data/tiles/{base,detail}/{z}/{x}/{y}.pbf (gzip). Vector tiles merge by concatenation.
usage: join.py <mbtiles dir> <data dir>"""
import sys,sqlite3,gzip,os,collections
src,out=sys.argv[1:3]; tot=0;mx=0;n=0
for grp,layers in {'base':'land water road rail deck building poi'.split(),'detail':['shadow','tree']}.items():
    T=collections.defaultdict(bytes)
    for l in layers:
        for z,x,y,d in sqlite3.connect(f'{src}/{l}.mbtiles').execute('select zoom_level,tile_column,tile_row,tile_data from tiles order by 1,2,3'):
            T[z,x,2**z-1-y]+=gzip.decompress(d) if d[:2]==b'\x1f\x8b' else d
    for (z,x,y),d in T.items():
        p=f'{out}/tiles/{grp}/{z}/{x}'; os.makedirs(p,exist_ok=True); g=gzip.compress(d,9,mtime=0); open(f'{p}/{y}.pbf','wb').write(g); tot+=len(g);n+=1
        if len(g)>mx: mx=len(g);w=(grp,z,x,y)
print(n,'tiles',tot//1024//1024,'MB, largest',mx//1024,'KB',w)
