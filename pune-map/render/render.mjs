#!/usr/bin/env node
// Renders a map shot to MP4 or PNG.   node render/render.mjs --place "Shaniwar Wada" --shot orbit --out clip.mp4
// needs: npm i -g playwright (with chromium) and ffmpeg
import { createRequire } from 'node:module'; import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import { serve } from './server.mjs';
const A = { place: 'shaniwar', shot: 'orbit', look: 'real', size: '1080x1920', fps: 30, dur: 6, lang: 'both', out: 'pune.mp4', hide: '', jobs: Math.max(1, Math.min(4, os.cpus().length)) };
for (let i = 2; i < process.argv.length; i += 2) { const k = process.argv[i].replace(/^--/, ''); if (k === 'help') { console.log('--place name|id|"lat,lon,zoom|Label"  --shot flyin|orbit|push|tilt|glide|travel|pullout|top|still  --to place (travel)\n--look map|real|night|satellite  --size 1080x1920  --dur 6  --fps 30  --zoom 0 (closer +, wider -)  --bearing 24  --pitch 60\n--lang both|en|mr  --hide icons,areas,streets,shops,buildings,trees,traffic,metro,terrain,focus  --at 2.5 (one frame)  --credit bl|br|tl|tr\n--safe-bottom 25 / --safe-top 15 (percent of the frame kept free for captions; also hides shop and road names)  --out file.mp4|png|jpg'); process.exit(); } A[k] = process.argv[i + 1]; }
if (A['safe-bottom'] || A['safe-top']) A.hide += ',shops,streets';
const [w, h] = A.size.split('x').map(Number), pr = Math.min(w, h) / 540, hide = A.hide.split(',').filter(Boolean), still = /\.(png|jpe?g)$/i.test(A.out);
const { chromium } = createRequire(import.meta.url)('playwright');
const s = await serve(), gpu = process.platform === 'linux' ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] : ['--ignore-gpu-blocklist'];
const bs = [], o = { dur: +A.dur }; for (const k of ['zoom', 'bearing', 'pitch', 'sweep']) if (A[k] != null) o[k] = +A[k]; if (A.to) o.to = A.to;
// one browser per worker: pages of one browser share a single GPU process and would queue
const open = async () => { const b = await chromium.launch({ args: gpu }); bs.push(b); const p = await b.newPage({ viewport: { width: Math.round(w / pr), height: Math.round(h / pr) } }); p.on('pageerror', e => console.error(e.message)); await p.goto(`http://127.0.0.1:${s.port}/frame.html`);
  await p.evaluate(async ([A, hide, pr, o]) => { window.P = await PuneMap.create(document.getElementById('m'), { theme: A.look, lang: A.lang, render: true, live: false, pixelRatio: pr, hidden: hide, focus: !hide.includes('focus'), creditPos: A.credit, safe: { bottom: (A['safe-bottom'] || 0) / 100, top: (A['safe-top'] || 0) / 100 } }); P.shot(A.shot, A.place, o); }, [A, hide, pr, o]); return p; };
const grab = (p, t, type) => p.evaluate(async ([t, w, h, type]) => { await P.frame(t); return P.compose(w, h).toDataURL(type, .95).split(',')[1]; }, [t, w, h, type]).then(d => Buffer.from(d, 'base64'));
try {
  if (still) { const p = await open(); fs.writeFileSync(A.out, await grab(p, +(A.at ?? (['flyin', 'push', 'tilt'].includes(A.shot) ? A.dur : 0)), /png$/i.test(A.out) ? 'image/png' : 'image/jpeg')); console.log('saved', A.out); }
  else {
    const N = Math.round(A.dur * A.fps), J = Math.min(+A.jobs, N), buf = new Map(); let next = 0, wrote = 0, t0;
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', A.fps, '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-r', A.fps, A.out], { stdio: ['pipe', 'inherit', 'inherit'] }), done = new Promise((r, x) => ff.on('close', c => c ? x(Error('ffmpeg ' + c)) : r()));
    // each page renders one run of neighbouring frames, so tiles stay loaded; frames are written in order from disk
    const dir = fs.mkdtempSync(os.tmpdir() + '/pune-'), pages = await Promise.all(Array.from({ length: J }, open)); t0 = Date.now();
    await Promise.all(pages.map(async (p, j) => { for (let i = Math.floor(N * j / J); i < Math.floor(N * (j + 1) / J); i++) { fs.writeFileSync(`${dir}/${i}.jpg`, await grab(p, i / A.fps, 'image/jpeg')); wrote++; if (wrote % 15 === 0 || wrote === N) console.log(`${wrote}/${N} frames, ${((Date.now() - t0) / 1000).toFixed(0)} s`); } }));
    for (let i = 0; i < N; i++) if (!ff.stdin.write(fs.readFileSync(`${dir}/${i}.jpg`))) await new Promise(r => ff.stdin.once('drain', r));
    ff.stdin.end(); await done; fs.rmSync(dir, { recursive: true }); console.log('saved', A.out);
  }
} finally { await Promise.all(bs.map(b => b.close())); s.close(); }
