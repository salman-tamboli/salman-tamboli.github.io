#!/usr/bin/env bash
# Downloads the raw open data for Pune into ./raw (about 100 MB, under a minute) and elevation into ./dem
# needs: pip install duckdb shapely numpy tippecanoe
set -e; cd "$(dirname "$0")"; mkdir -p raw dem
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN   # the Overture bucket is public
REL=${REL:-2026-12-16.0}
cat > /tmp/pull_$$.py <<'P'
import duckdb,sys
rel,theme,typ,cols=sys.argv[1:5]; W,S,E,N=73.68,18.35,74.02,18.70
c=duckdb.connect(); c.execute("install httpfs;load httpfs;install spatial;load spatial;set s3_region='us-west-2';set memory_limit='3GB'")
c.execute(f"""copy (select id,{cols},st_asgeojson(geometry) g from read_parquet('s3://overturemaps-us-west-2/release/{rel}/theme={theme}/type={typ}/*')
 where bbox.xmin<{E} and bbox.xmax>{W} and bbox.ymin<{N} and bbox.ymax>{S}) to 'raw/{typ}.parquet' (format parquet)""")
print(typ,'ok')
P
N='names."primary" as nm, names.common as cm'
r(){ python3 /tmp/pull_$$.py $REL "$@"; }
r buildings building "$N,subtype,class,height,num_floors,bbox" &
r transportation segment "$N,subtype,class,road_flags,rail_flags,level_rules,access_restrictions ar" &
r base water "$N,subtype,class" & r base land_use "$N,subtype,class" & r base land "$N,subtype,class" &
r base infrastructure "$N,subtype,class,height" & r places place "$N,basic_category cat,confidence" &
r divisions division "$N,subtype,class" &
wait; rm /tmp/pull_$$.py
python3 - <<'P'
import math,urllib.request,concurrent.futures as f
x=lambda l,z:int((l+180)/360*2**z)
y=lambda a,z:int((1-math.asinh(math.tan(math.radians(a)))/math.pi)/2*2**z)
J=[(z,i,j) for z in range(9,14) for i in range(x(73.62,z),x(74.08,z)+1) for j in range(y(18.75,z),y(18.30,z)+1)]
def g(t): open('dem/%d_%d_%d.png'%t,'wb').write(urllib.request.urlopen('https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png'%t).read())
with f.ThreadPoolExecutor(12) as e: list(e.map(g,J))
P
