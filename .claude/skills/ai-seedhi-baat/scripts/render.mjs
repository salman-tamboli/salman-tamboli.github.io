#!/usr/bin/env node
// usage: node render.mjs <script.json> <outdir> [--preview]
// needs <outdir>/timing.json and <outdir>/voice.mp3 from voice.py
// --preview : one still per scene (mid-point) + contact sheet, no video
import { createRequire } from 'node:module';
import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright'); // works with a global install too
const HERE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const [scriptPath, outDir] = process.argv.slice(2).filter(a => !a.startsWith('--'));
const preview = process.argv.includes('--preview');
const read = p => JSON.parse(fs.readFileSync(p, 'utf8'));
const script = read(scriptPath), timing = read(path.join(outDir, 'timing.json'));
const brand = read(path.join(HERE, 'brand', 'brand.json'));
const { width: W, height: H, fps } = brand.format;
// real screen recordings: tut scenes with "clip" (path relative to script.json) become frame folders
for (const [i, sc] of script.scenes.entries()) {
  if (sc.type !== 'tut' || !sc.clip) continue;
  const src = path.resolve(path.dirname(scriptPath), sc.clip), dir = path.join(path.resolve(outDir), 'clips', `s${i + 1}`);
  fs.mkdirSync(dir, { recursive: true });
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-i', src, '-vf', `fps=${fps},scale=620:-2`, '-q:v', '3', path.join(dir, '%05d.jpg')]);
  sc.clip_dir = pathToFileURL(dir).href; sc.clip_fps = fps; sc.clip_frames = fs.readdirSync(dir).length;
}

const browser = await chromium.launch({ args: ['--font-render-hinting=none'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(path.join(HERE, 'templates', 'reel.html')).href);
await page.evaluate(([s, t, b]) => window.load(s, t, b), [script, timing, brand]);

if (preview) {
  const dir = path.join(outDir, 'preview'); fs.mkdirSync(dir, { recursive: true });
  const files = [];
  for (const [i, s] of timing.scenes.entries()) {
    const t = s.start + Math.min(s.end - s.start, 8) * 0.85;
    await page.evaluate(t => window.seek(t), t);
    const f = path.join(dir, `scene${String(i + 1).padStart(2, '0')}.jpg`);
    await page.screenshot({ path: f, type: 'jpeg', quality: 85 }); files.push(f);
  }
  const cols = Math.min(files.length, 4), rows = Math.ceil(files.length / cols);
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-pattern_type', 'glob', '-i', path.join(dir, 'scene*.jpg'),
    '-vf', `scale=360:-1,tile=${cols}x${rows}:padding=8:color=black`, '-frames:v', '1', path.join(outDir, 'contact.jpg')]);
  console.log(`preview: ${files.length} stills, sheet at ${path.join(outDir, 'contact.jpg')}`);
  await browser.close(); process.exit(0);
}

const out = path.join(outDir, 'reel.mp4');
const total = Math.ceil(timing.duration * fps);
const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
  '-i', path.join(outDir, 'voice.mp3'), '-map', '0:v', '-map', '1:a',
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', String(fps),
  '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
const done = new Promise((res, rej) => ff.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg ' + c))));
const t0 = Date.now();
for (let f = 0; f < total; f++) {
  await page.evaluate(t => window.seek(t), f / fps);
  const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
  if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
  if (f % (fps * 10) === 0) console.log(`frame ${f}/${total} (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
}
ff.stdin.end(); await done; await browser.close();
console.log(`done: ${out}`);
