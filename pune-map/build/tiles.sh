#!/usr/bin/env bash
# GeoJSON layers -> data/tiles/{z}/{x}/{y}.pbf (gzip).  usage: tiles.sh <out dir from city.py> <data dir>
set -e; HERE=$(cd "$(dirname "$0")"; pwd); IN=$1; OUT=$2; T=$IN/mb; mkdir -p $T; cd $IN
t(){ tippecanoe -q -f -P -o $T/$1.mbtiles -l $1 -z14 -Z$2 -d$3 -D12 -b 24 --no-feature-limit --no-tile-size-limit "${@:4}" $1.ndjson; }
t building 12 13 --no-tiny-polygon-reduction -S 4 --simplify-only-low-zooms --drop-densest-as-needed & 
t shadow 14 12 --no-tiny-polygon-reduction & 
t tree 14 13 --no-tiny-polygon-reduction & 
wait
t road 10 13 -S 3 & t land 10 13 --coalesce-smallest-as-needed & t water 10 13 & t deck 13 13 --no-tiny-polygon-reduction & wait
t rail 10 13 & t poi 12 12 -r1 & wait
python3 "$HERE/join.py" $T $OUT
