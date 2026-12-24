# Pune 3D Map

A detailed 3D map of Pune, drawn in code, for use in videos. Any place, any angle, any format.

## Use it

Studio (search, pick a look and a camera move, save a still or MP4):

```bash
node render/server.mjs 8080
```

Then open http://localhost:8080/ in Chrome or Edge.

Run the commands from this folder. Command line (needs Node with Playwright's Chromium, and ffmpeg):

```bash
node render/render.mjs --place "Shaniwar Wada" --shot orbit --look real --size 1080x1920 --dur 6 --out shaniwar.mp4
```

```bash
node render/render.mjs --place parvati --shot travel --to "Hinjawadi IT Park" --look night --size 1920x1080 --dur 8 --out travel.mp4
```

```bash
node render/render.mjs --place "18.5078,73.8606,16|Bhavani Peth" --shot still --out frame.png
```

Find the exact place first, then build a video from several shots:

```bash
node render/find.mjs "kothrud"
```

```bash
node render/shots.mjs shots.json
```

| Option | Values |
|---|---|
| `--place`, `--to` | a name in English or Marathi, a landmark id from `data/icons.json`, or `"lat,lon,zoom\|Label"` |
| `--shot` | `flyin` `orbit` `push` `tilt` `glide` `travel` `pullout` `top` `still` |
| `--look` | `map` `real` `night` `satellite` |
| `--hide` | `icons,areas,streets,shops,buildings,trees,traffic,metro,terrain,focus` |
| `--lang` | `both` `en` `mr` |
| others | `--size` `--dur` `--fps` `--zoom` (+ closer, - wider) `--bearing` `--pitch` `--at` (one frame's second) `--credit` (corner: `bl` `br` `tl` `tr`) `--safe-bottom 25` `--safe-top 15` (percent kept free for captions) `--jobs` |

From other code: `PuneMap.create(element, options)`, then `map.shot('orbit', 'shaniwar', { dur: 6 })` and `await map.frame(seconds)`. A frame depends only on the shot and the time, so frames can be rendered in any order.

## What is real and what is estimated

- **Real:** building outlines, roads and names, rivers, lakes, metro and rail lines, parks, hills, area names, place positions.
- **Estimated:** most building heights. Only about 4,400 of 747,000 buildings have a mapped height or floor count; the rest are guessed from size, neighbourhood and land use. Building and roof colours are invented.
- **Decorative:** about 13,000 trees are mapped; the rest are scattered in parks, woods and along roads. Traffic is simulated.
- **Simplified:** the landmark models follow the real footprint, position and character, not survey drawings.

## Credit to keep in every video

`© OpenStreetMap contributors · Overture Maps` is drawn at the bottom left of each export (the licence asks for it). If captions would cover it, move it to another corner or show it in the end credits. The satellite look also needs `Esri, Maxar`; check Esri's terms before using it in paid work. Nothing here comes from Google Maps.

The data in `data/` is an ODbL database: anyone who shares a changed copy of it must keep the same licence and credit. Videos and images made from it only need the credit.

Sources: Overture Maps 2026-12-16 (OpenStreetMap, Google Open Buildings and Microsoft footprints; ODbL), AWS Terrain Tiles (elevation), Noto Sans and Mukta (OFL), MapLibre GL JS (BSD), mp4-muxer (MIT).

## Rebuild the data

```bash
pip install duckdb shapely numpy tippecanoe mapbox-vector-tile
```

`build/fetch.sh` downloads the raw data, `build/landmarks.py` makes the 3D landmarks (run first), `build/city.py` makes the layers (`ground`, `roads`, `trees` and `labels` can run together; `buildings` then `shadows`), and `build/tiles.sh` cuts the tiles. Landmarks, name corrections and key areas are plain lists at the top of those files. The atlas argument is the `assets/pune` folder of the pune-map-reel skill (landmarks, monuments, peths, chowks and bridges as GeoJSON).
