#!/usr/bin/env node
// Renders a list of map shots and joins them into one video.   node render/shots.mjs shots.json [--draft] [--only 2]
// shots.json: { "out":"reel.mp4", "size":"1080x1920", "fps":30, "look":"real", "lang":"both", "hide":"shops", "credit":"bl",
//   "fade":0.4, "audio":"voice.mp3", "shots":[ { "place":"shaniwar", "shot":"flyin", "dur":5 }, { "place":"parvati", "shot":"travel", "to":"saras", "dur":6, "look":"night" } ] }
import { spawnSync } from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto'; import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), f = process.argv[2]; if (!f || !fs.existsSync(f)) { console.error('usage: shots.mjs shots.json [--draft] [--only N]'); process.exit(1); }
const S = JSON.parse(fs.readFileSync(f)), base = path.dirname(path.resolve(f)), draft = process.argv.includes('--draft'), only = process.argv.includes('--only') ? +process.argv[process.argv.indexOf('--only') + 1] : 0;
let [w, h] = (S.size || '1080x1920').split('x').map(Number), fps = S.fps || 30; if (draft) { const k = 540 / Math.min(w, h); w = Math.round(w * k / 2) * 2; h = Math.round(h * k / 2) * 2; fps = 10; }
const run = (c, a) => { const r = spawnSync(c, a, { stdio: 'inherit' }); if (r.status) { console.error(`${c} failed`); process.exit(1); } };
const K = ['place', 'to', 'shot', 'look', 'lang', 'hide', 'zoom', 'bearing', 'pitch', 'sweep', 'credit', 'safe-bottom', 'safe-top'], dir = path.join(base, 'clips'); fs.mkdirSync(dir, { recursive: true });
const clips = S.shots.map((s, i) => {
  const o = { look: S.look, lang: S.lang, hide: S.hide, credit: S.credit, 'safe-bottom': S['safe-bottom'], 'safe-top': S['safe-top'], ...s, dur: s.dur || 5 }, a = K.filter(k => o[k] != null && o[k] !== '').flatMap(k => ['--' + k, String(o[k])]).concat('--size', `${w}x${h}`, '--fps', String(fps), '--dur', String(o.dur));
  const out = path.join(dir, `${String(i + 1).padStart(2, '0')}-${crypto.createHash('sha1').update(a.join('\0')).digest('hex').slice(0, 8)}.mp4`);   // an unchanged shot is not rendered again
  if (!only || only === i + 1) { if (fs.existsSync(out)) console.log(`shot ${i + 1}: unchanged`); else { console.log(`shot ${i + 1}: ${o.place} ${o.shot || 'orbit'} ${o.dur} s`); const tmp = out.replace('.mp4', '.part.mp4'); run('node', [path.join(HERE, 'render.mjs'), ...a, '--out', tmp]); fs.renameSync(tmp, out); } }
  const pv = S.shots[i - 1], same = pv && (pv.to || pv.place) === s.place && (pv.look || S.look) === (s.look || S.look);
  return { out, dur: o.dur, fade: Math.min(s.fade ?? (same ? 0 : S.fade ?? .4), o.dur / 3) || 1 / fps };   // same place carries on: cut, a fade would double its labels
});
if (only) process.exit(0);
const args = ['-y', '-v', 'error', ...clips.flatMap(c => ['-i', c.out])], out = path.resolve(base, draft ? 'draft.mp4' : S.out || 'reel.mp4'); let g = '', last = '0:v', t = clips[0].dur;
for (let i = 1; i < clips.length; i++) { const fd = clips[i].fade; g += `${g ? ';' : ''}[${last}][${i}:v]xfade=transition=fade:duration=${fd.toFixed(4)}:offset=${(t - fd).toFixed(4)}[v${i}]`; last = `v${i}`; t += clips[i].dur - fd; }
if (S.audio) args.push('-i', path.resolve(base, S.audio)); if (g) args.push('-filter_complex', g, '-map', `[${last}]`); else args.push('-map', '0:v');
if (S.audio) args.push('-map', `${clips.length}:a`, '-c:a', 'aac', '-b:a', '192k', '-af', 'apad', '-t', t.toFixed(3));
run('ffmpeg', [...args, '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', String(fps), '-movflags', '+faststart', out]);
const sat = [S.look, ...S.shots.map(s => s.look)].includes('satellite'); fs.writeFileSync(path.join(base, 'credits.txt'), `Map: © OpenStreetMap contributors · Overture Maps${sat ? '\nSatellite photos: Esri, Maxar, Earthstar Geographics' : ''}\n`);
console.log(`saved ${out} (${t.toFixed(1)} s) and credits.txt`);
