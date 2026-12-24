#!/usr/bin/env node
// Lists places on the map.   node render/find.mjs "parvati"   |   --landmarks (the 3D ones)   |   --areas
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const D = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../data'), J = f => JSON.parse(fs.readFileSync(`${D}/${f}.json`)), q = process.argv.slice(2).join(' ').trim();
const show = (n, mr, cat, lat, lon, z, id) => console.log([n + (mr && mr !== n ? ` (${mr})` : ''), cat, id ? `--place ${id}` : `--place "${lat},${lon},${z}|${n}${mr && mr !== n ? '|' + mr : ''}"`].join('  |  '));
if (q === '--areas') for (const [n, mr, lon, lat, r] of J('areas')) r <= 2.5 && show(n, mr, 'Area', lat, lon, 14.6);
else if (q === '--landmarks') for (const i of J('icons')) show(i.n, i.mr, i.cat, i.lat, i.lon, i.z, i.id);
else if (!q) console.log('usage: find.mjs "name" | --landmarks | --areas');
else {
  const s = J('aliases').reduce((q, [a, b]) => q.includes(a) ? q.replace(a, b) : q, q.toLowerCase()), sc = n => { n = (n || '').toLowerCase(); return !n ? 9 : n === s ? 0 : n.startsWith(s) ? 1 : n.includes(' ' + s) ? 2 : n.includes(s) ? 3 : 9; };
  const R = [...J('icons').map(i => [Math.min(sc(i.n), sc(i.mr)) - .5, i.n, i.mr, i.cat, i.lat, i.lon, i.z, i.id]), ...J('places').map(([n, mr, c, lon, lat, z]) => [Math.min(sc(n), sc(mr)) + ({ Area: .1, Peth: .1, Monument: .2, Chowk: .2, Hill: .2 }[c] ?? .4), n, mr, c, lat, lon, z])].filter(r => r[0] < 8).sort((a, b) => a[0] - b[0] || a[1].length - b[1].length);
  if (!R.length) { console.log(`No place called "${q}". Try another spelling, --areas, or give "lat,lon,zoom|Label".`); process.exitCode = 1; }
  for (const r of R.slice(0, 12)) show(...r.slice(1));
}
