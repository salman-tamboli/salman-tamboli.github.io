// PuneMap: the map engine. Everything on screen is a function of (shot, time), so any frame can be rendered exactly.
class PuneMap {
  static async create(el, o = {}) { const p = new PuneMap(); await p.init(el, o); return p; }
  async init(el, o) {
    this.el = el; this.root = o.root || ''; this.theme = o.theme || 'map'; this.lang = o.lang || 'both'; this.hidden = new Set(o.hidden || []); this.focusOn = o.focus !== false; this.t = 0; this.live = o.live !== false; this.ready = Promise.resolve(); this.credit = true; this.creditPos = o.creditPos; this.safe = o.safe || {};          // safe: { top, bottom } share of the frame kept free of names
    const R = this.root, get = (f, n) => fetch(R + 'data/' + f).then(r => { if (!r.ok) throw Error(f + ' ' + r.status); return r.json(); });
    const note = o.progress || (() => {});
    note('Loading landmarks');
    [this.icons, this.places, this.landmarks, this.tr, this.trains, this.areas, this.alias] = await Promise.all([get('icons.json'), get('places.json'), get('landmarks.geojson'), get('traffic.json'), get('trains.json'), get('areas.json'), get('aliases.json')]);
    await Promise.all(['600 16px Mukta', '700 16px Mukta'].map(f => document.fonts.load(f, 'Pune पुणे')));
    this.prepTraffic(); if (o.packed) this.packs = new Map();
    if (!PuneMap.proto) { PuneMap.proto = true;
      maplibregl.addProtocol('pune', async ({ url }, ab) => {
        const key = url.slice(7); let b;
        if (this.packs) { b = await this.unpack(key); if (!b) { if (key.startsWith('dem')) throw Error('no elevation here'); return { data: new ArrayBuffer(0) }; } }
        else { const r = await fetch(R + 'data/tiles/' + key + '.pbf', { signal: ab.signal }); if (!r.ok) return { data: new ArrayBuffer(0) }; b = await r.arrayBuffer(); } const u = new Uint8Array(b);
        if (u[0] === 31 && u[1] === 139) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
        return { data: b };
      }); }
    note('Drawing the city');
    const v = o.view || { center: [73.8605509, 18.5077936], zoom: 15.75, pitch: 50, bearing: -18 };
    this.map = new maplibregl.Map({ container: el, style: this.style(), ...v, maxPitch: 78, minZoom: 9.6, maxZoom: 20, maxBounds: [[73.5, 18.2], [74.2, 18.85]], attributionControl: false, fadeDuration: o.render ? 0 : 200, pixelRatio: o.pixelRatio || Math.min(devicePixelRatio, 2), canvasContextAttributes: { preserveDrawingBuffer: true, antialias: true }, maxTileCacheSize: 200 });
    this.ov = document.createElement('canvas'); this.ov.className = 'pm-overlay'; this.ov.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:2'; el.appendChild(this.ov);
    this.map.on('styleimagemissing', e => this.makeImage(e.id));
    this.map.on('style.load', () => this.onStyle());
    this.map.on('render', () => this.drawOverlay());
    this.map.on('error', e => { (this.errors ||= []).push(String(e.error?.message || e.error)); });
    this.map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'bottom-right');
    await new Promise(r => this.map.once('load', r));
    if (this.live) this.loop();
  }
  // hosted copy: tiles, elevation and fonts sit in a few JSON packs, one per ~10 km square (see build/pack.py)
  async unpack(key) {
    const [g, z, x, y] = key.split('/'), n = g === 'fonts' ? 'fonts' : +z < 12 ? 'low' : `${x >> (z - 12)}-${y >> (z - 12)}`;
    if (!this.packs.has(n)) this.packs.set(n, fetch(`${this.root}packs/${n}.json`).then(r => r.ok ? r.json() : []).then(a => new Map(a)));
    const s = (await this.packs.get(n)).get(key); return s && Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer;
  }
  style() { return buildStyle(this.theme, { root: new URL(this.root || './', location.href).href, landmarks: this.landmarks, packed: !!this.packs }); }
  onStyle() {
    this.map.setTerrain(this.hidden.has('terrain') ? null : { source: 'dem', exaggeration: 1.15 });
    for (const g of Object.keys(LAYER_GROUPS)) this.apply(g);
    this.drawFocus(); this.vehicles(this.t, true);
  }
  // one style swap at a time; nothing may draw or resize while the new style is still loading
  setTheme(t) { return this.ready = this.ready.then(async () => { this.theme = t; this.swapping = true; const p = new Promise(r => this.map.once('style.load', r)); this.map.setTerrain(null); this.map.stop(); this.map.setStyle(this.style(), { diff: false }); await p; this.swapping = false; }); }
  setLang(l) { this.lang = l; return this.setTheme(this.theme); }
  apply(g) { for (const id of LAYER_GROUPS[g] || []) if (this.map.getLayer(id)) this.map.setLayoutProperty(id, 'visibility', this.hidden.has(g) ? 'none' : 'visible'); }
  toggle(g, on) { on ? this.hidden.delete(g) : this.hidden.add(g); if (g === 'terrain') this.map.setTerrain(on ? { source: 'dem', exaggeration: 1.15 } : null); else this.apply(g); this.map.triggerRepaint(); }

  // ---------- places
  find(q) {
    const s = q.trim().toLowerCase(); if (!s) return [];
    const alt = this.alias.reduce((q, [a, b]) => q.includes(a) ? q.replace(a, b) : q, s); if (alt !== s) { const A = this.find(alt), seen = new Set(A.map(x => x.n + x.lat)); return A.concat(this.search(s).filter(x => !seen.has(x.n + x.lat))).slice(0, 30); }
    return this.search(s);
  }
  search(s) {
    const score = n => { n = n.toLowerCase(); return n === s ? 0 : n.startsWith(s) ? 1 : n.includes(' ' + s) ? 2 : n.includes(s) ? 3 : 9; };
    const A = this.icons.map(i => ({ ...i, sc: Math.min(score(i.n), score(i.mr)) - .5 })), order = { Landmark: 0, Area: 1, Peth: 1, Monument: 2, Chowk: 2, Hill: 2 };
    const B = this.places.map(([n, mr, cat, lon, lat, z]) => ({ n, mr, cat, lon, lat, z, h: 12, sc: Math.min(score(n), mr ? score(mr) : 9) + (order[cat] ?? 4) * .1 }));
    return A.concat(B).filter(x => x.sc < 8).sort((a, b) => a.sc - b.sc || a.n.length - b.n.length).slice(0, 30);
  }
  place(q) { if (typeof q !== 'string') return q; const m = q.match(/^\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)(?:\s*,\s*([\d.]+))?\s*(?:\|([^|]*)(?:\|(.*))?)?$/); if (m) return { n: m[4] || '', mr: m[5] || this.marathi(m[4], +m[2], +m[1]), lat: +m[1], lon: +m[2], z: +(m[3] || 16.6), h: 12, cat: 'Point' }; return this.icons.find(i => i.id === q) || this.find(q)[0]; }
  marathi(n, lon, lat) { const k = (n || '').toLowerCase(), hit = [...this.icons.map(i => [i.n, i.mr, i.lon, i.lat]), ...this.areas, ...this.places.map(p => [p[0], p[1], p[3], p[4]])].find(a => a[1] && a[0].toLowerCase() === k && Math.hypot((a[2] - lon) * 105567, (a[3] - lat) * 110650) < 1500); return hit ? hit[1] : ''; }
  setPlace(p) { this.cur = p; this.drawFocus(); }
  drawFocus() {
    const s = this.map.getSource('focus'), p = this.cur; if (!s) return;
    const on = p && this.focusOn, r = p ? p.r || 58 * 2 ** (16.8 - Math.min(p.z, 17.6)) : 0, C = [];
    if (on) for (let i = 0; i <= 48; i++) { const a = i / 48 * 2 * Math.PI; C.push([p.lon + r * Math.cos(a) / 105567, p.lat + r * Math.sin(a) / 110650]); }
    s.setData({ type: 'FeatureCollection', features: on ? [{ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [C] } }] : [] });
  }

  // ---------- camera shots: t in 0..1
  fit() { return Math.log2(Math.min(this.el.clientWidth, this.el.clientHeight) / 540); }
  cam(kind, p, t, o = {}) {
    const e = t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2, soft = t + .12 * Math.sin(2 * Math.PI * t) / -(2 * Math.PI), z = p.z, c = [p.lon, p.lat], b = o.bearing ?? 24, mix = (a, d, k = e) => a + (d - a) * k;
    const between = (A, za, B, zb, k) => { const zz = mix(za, zb, k), q = Math.abs(zb - za) < .01 ? k : (2 ** -zz - 2 ** -za) / (2 ** -zb - 2 ** -za); return { center: [mix(A[0], B[0], q), mix(A[1], B[1], q)], zoom: zz }; };
    let r;
    if (kind === 'flyin') r = { ...between([73.856, 18.525], 11.3, c, z, e), pitch: mix(0, 60, e * e), bearing: mix(-30, b) };
    else if (kind === 'pullout') r = { ...between(c, z, [73.856, 18.525], 11.4, e), pitch: mix(62, 8), bearing: mix(b, -14) };
    else if (kind === 'push') r = { center: c, zoom: mix(z - 1.9, z + .25, soft), pitch: mix(46, 64, soft), bearing: b + 16 * soft };
    else if (kind === 'tilt') r = { center: c, zoom: mix(z - .2, z + .1), pitch: mix(0, 64), bearing: mix(0, b) };
    else if (kind === 'glide') { const a = (b + 90) * Math.PI / 180, d = (soft - .5) * 900 * 2 ** (16.5 - z); r = { center: [c[0] + d * Math.sin(a) / 105567, c[1] + d * Math.cos(a) / 110650], zoom: z - .35, pitch: 62, bearing: b }; }
    else if (kind === 'travel' && o.to) { const q = o.to, D = Math.hypot((q.lon - p.lon) * 105567, (q.lat - p.lat) * 110650), top = Math.min(z, q.z, 16.9 - Math.log2(Math.max(D, 300) / 420)), h = Math.sin(Math.PI * e), zz = mix(z, q.z) * (1 - h) + top * h; r = { center: [mix(p.lon, q.lon), mix(p.lat, q.lat)], zoom: zz, pitch: 62 - 22 * h, bearing: b + 30 * e }; }
    else if (kind === 'top') r = { center: c, zoom: z - .4 + .3 * soft, pitch: 0, bearing: 0 };
    else if (kind === 'still') r = { center: c, zoom: z, pitch: o.pitch ?? 60, bearing: b };
    else r = { center: c, zoom: z + .15 * Math.sin(Math.PI * t), pitch: 61, bearing: b + (o.sweep ?? 80) * soft };   // orbit
    if (o.pitch != null && kind !== 'still') r.pitch = Math.min(r.pitch, o.pitch);
    r.zoom += this.fit() + (o.zoom || 0); return r;
  }
  shot(kind, place, o = {}) { this.sh = { kind, p: this.place(place), dur: o.dur || 6, o: { ...o, to: o.to && this.place(o.to) } }; if (!this.sh.p) throw Error('Place not found: ' + place); if (o.to && !this.sh.o.to) throw Error('Place not found: ' + o.to); this.setPlace(this.sh.p); return this.sh; }
  seek(sec) { const s = this.sh, t = Math.min(1, sec / s.dur), to = s.o.to && t > .5 ? s.o.to : s.p; if (this.cur !== to) this.setPlace(to); this.map.jumpTo(this.cam(s.kind, s.p, t, s.o)); this.t = sec; this.vehicles(sec, true); }
  async frame(sec) { this.live = false; this.seek(sec); await this.settle(); }
  settle(ms = 30000) { return new Promise(r => { const k = setTimeout(r, ms); this.map.once('idle', () => { clearTimeout(k); r(); }); this.map.triggerRepaint(); }); }
  play() { this.live = true; const t0 = performance.now(); this.playing = true; return new Promise(r => { const f = () => { if (!this.playing) return r(); const s = (performance.now() - t0) / 1000; this.seek(Math.min(s, this.sh.dur)); if (s < this.sh.dur) requestAnimationFrame(f); else { this.playing = false; r(); } }; f(); }); }
  loop() { let last = 0; const f = n => { if (this.live && !this.playing && !this.swapping && n - last > 50 && !document.hidden && this.map.getZoom() > 15.4 && !this.hidden.has('traffic')) { this.t += Math.min(.1, (n - last) / 1000); last = n; this.vehicles(this.t); } requestAnimationFrame(f); }; requestAnimationFrame(f); }

  // ---------- traffic: rickshaws, two-wheelers, cars, PMPML buses, metro trains. Position depends only on time.
  prepTraffic() {
    const dec = a => { let x = a[0], y = a[1]; const P = [[(x / 1e5 - 73.85) * 105567, (y / 1e5 - 18.52) * 110650]]; for (let i = 2; i < a.length; i += 2) { x += a[i]; y += a[i + 1]; P.push([(x / 1e5 - 73.85) * 105567, (y / 1e5 - 18.52) * 110650]); } const S = [0]; for (let i = 1; i < P.length; i++) S.push(S[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const xs = P.map(p => p[0]), ys = P.map(p => p[1]); return { P, S, L: S.at(-1), b: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] }; };
    this.roads = this.tr.map((a, i) => ({ ...dec(a.slice(2)), c: a[0], ow: a[1], i })); this.tracks = this.trains.map(([l, a]) => ({ ...dec(a), l })); this.tr = this.trains = null;
  }
  vehicles(t, force) {
    const src = this.map.getSource('vehicles'); if (!src) return; const z = this.map.getZoom();
    if (z < 15.3 || this.hidden.has('traffic')) { if (!this.vEmpty) { src.setData({ type: 'FeatureCollection', features: [] }); this.vEmpty = true; } return; }
    this.vEmpty = false; const c = this.map.getCenter(), cx = (c.lng - 73.85) * 105567, cy = (c.lat - 18.52) * 110650, R = Math.min(1100, 620 * 2 ** (17 - z)), F = [], H = n => { n = Math.sin(n * 127.1 + 311.7) * 43758.5453; return n - Math.floor(n); };
    const at = (o, s) => { let a = 0, b = o.S.length - 1; while (b - a > 1) { const m = (a + b) >> 1; o.S[m] <= s ? a = m : b = m; } const l = o.S[b] - o.S[a] || 1, k = (s - o.S[a]) / l, p = o.P[a], q = o.P[b]; return [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k, (q[0] - p[0]) / l, (q[1] - p[1]) / l]; };
    const box = (x, y, dx, dy, f0, f1, w, b, h, col, cn) => { const P = [[f0, -w], [f1, -w], [f1, w], [f0, w], [f0, -w]].map(([f, s]) => [73.85 + (x + dx * f - dy * s) / 105567, 18.52 + (y + dy * f + dx * s) / 110650]); F.push({ type: 'Feature', properties: { b, h, c: col, cn: cn || col }, geometry: { type: 'Polygon', coordinates: [P] } }); };
    const cars = ['#f4f4f2', '#d9dcdf', '#8d9298', '#b43a34', '#2e4a78', '#33363a', '#ece7da'];
    let n = 0;
    for (const o of this.roads) {
      if (o.b[0] > cx + R || o.b[2] < cx - R || o.b[1] > cy + R || o.b[3] < cy - R || n > 520) continue;
      const gap = [17, 17, 19, 24, 34][o.c], N = Math.max(1, Math.floor(o.L / gap)), wd = [14, 12, 10.5, 9, 7.5][o.c];
      for (let i = 0; i < N; i++) {
        const u = H(o.i * 31 + i * 7), w = H(o.i * 17 + i * 3 + .5), typ = u < .46 ? 0 : u < .68 ? 1 : u < .95 ? 2 : 3; if (typ === 3 && o.c > 3) continue;
        const v = [8.5, 6.2, 7.2, 5.6][typ] * (.8 + .4 * w), rev = !o.ow && i % 2; let s = ((i + w * .7) * gap + v * t) % o.L; if (rev) s = o.L - s;
        let [x, y, dx, dy] = at(o, s); if ((x - cx) ** 2 + (y - cy) ** 2 > R * R) continue; if (rev) { dx = -dx; dy = -dy; }
        const lane = o.ow ? (w - .5) * wd * .66 : wd * (.14 + .26 * (typ === 3 ? .5 : w));                      // India keeps left
        x += -dy * lane; y += dx * lane; n++;
        if (typ === 0) { box(x, y, dx, dy, -.95, .95, .3, 0, .8, cars[(w * 97 | 0) % 7], '#5a617a'); box(x, y, dx, dy, -.45, .2, .28, .8, 1.65, ['#2f5d8c', '#a8433a', '#3b3f45', '#d9b45a'][(w * 53 | 0) % 4], '#4a5170'); box(x, y, dx, dy, .9, 1.05, .2, .5, .8, '#fff3c4', '#fff0b0'); }
        else if (typ === 1) { box(x, y, dx, dy, -1.35, 1.35, .68, .2, 1.0, '#1f1f1f', '#22242c'); box(x, y, dx, dy, -1.3, .75, .66, 1.0, 1.55, '#24241f', '#2a2c33'); box(x, y, dx, dy, -1.32, .9, .7, 1.55, 1.85, '#f5c211', '#d99b1c'); box(x, y, dx, dy, 1.3, 1.42, .3, .5, .8, '#fff3c4', '#fff0b0'); }
        else if (typ === 2) { const k = cars[(w * 71 | 0) % 7]; box(x, y, dx, dy, -2, 2, .86, .25, .95, k, '#4a526e'); box(x, y, dx, dy, -1.4, .9, .76, .95, 1.5, '#2b3138', '#1c2233'); box(x, y, dx, dy, -1.2, .7, .74, 1.5, 1.6, k, '#4a526e'); box(x, y, dx, dy, 1.95, 2.1, .7, .5, .8, '#fff8dc', '#fff3c0'); box(x, y, dx, dy, -2.1, -1.95, .7, .5, .8, '#c22d2d', '#ff3b30'); }
        else { const e = w > .55, k = e ? '#2f7fc1' : '#c8322b'; box(x, y, dx, dy, -5.6, 5.6, 1.25, .4, 1.4, k, e ? '#2a5f92' : '#93302c'); box(x, y, dx, dy, -5.55, 5.55, 1.22, 1.4, 2.4, '#2a3138', '#ffdf9a'); box(x, y, dx, dy, -5.6, 5.6, 1.25, 2.4, 3.1, e ? '#e9eef2' : '#f0e6d2', '#7e8290'); }
      }
    }
    for (const [j, o] of this.tracks.entries()) for (let i = 0; i < Math.max(1, o.L / 1500 | 0); i++) {
      let s = (i * 1500 + j * 420 + 13 * t) % (2 * o.L), rev = s > o.L; if (rev) s = 2 * o.L - s;
      for (const k of [-21.5, 0, 21.5]) { const q = s + k; if (q < 1 || q > o.L - 1) continue; const [x, y, dx, dy] = at(o, q); if ((x - cx) ** 2 + (y - cy) ** 2 > R * R * 1.6) continue; box(x, y, dx, dy, -10.4, 10.4, 1.4, 12.5, 13.6, '#e9ecee', '#8b93ad'); box(x, y, dx, dy, -10.3, 10.3, 1.38, 13.6, 14.9, '#23282e', '#ffe3a3'); box(x, y, dx, dy, -10.4, 10.4, 1.4, 14.9, 15.4, METRO[o.l], METRO[o.l]); box(x, y, dx, dy, -10.2, 10.2, 1.2, 15.4, 16, '#d5d9dc', '#6e7694'); }
    }
    src.setData({ type: 'FeatureCollection', features: F });
  }

  // ---------- drawn images: POI dots
  makeImage(id) {
    if (this.map.hasImage(id)) return; const T = THEMES[this.theme], S = 3, c = document.createElement('canvas'), x = c.getContext('2d');
    if (id.startsWith('dot|')) {
      const k = id.slice(4), G = { temple: ['#d9622b', 'M-1 5V1h2v4M-5 5V1L0-6 5 1v4z'], church: ['#7a5bb0', 'M-1-6h2v3h3v2H1v7h-2v-7h-3v-2h3z'], mosque: ['#2f8f63', 'M-5 5V0C-5-3-1-4 0-6 1-4 5-3 5 0v5z'], hospital: ['#d63c4a', 'M-1.6-5h3.2v3.4H5v3.2H1.6V5h-3.2V1.6H-5v-3.2h3.4z'], college: ['#5b6fb8', 'M0-4l7 3-7 3-7-3zM-4 1v3c2 2 6 2 8 0V1L0 3z'], park: ['#3c9a4b', 'M0-6l4 6H2l3 4H1v2h-2V4h-4l3-4h-2z'], mall: ['#c24a94', 'M-4-2h8l1 7H-5zM-2-2c0-4 4-4 4 0h-1c0-2-2-2-2 0z'], hotel: ['#b8508f', 'M-6-4h1.6v4H6v4H4.4V2h-8.8v2H-6zM-3-3h8v2.4h-8z'], food: ['#e07a1f', 'M-4-5h1v4h1v-4h1v5l-1 1v4h-1.4V0L-4-1zM2-5c2 0 2 5 1 6v4H1.6v-10z'], cafe: ['#a8672c', 'M-5-3h7v1h2v4H2c0 2-1 3-2 3h-3c-1 0-2-1-2-3z'], bank: ['#4f6d9c', 'M0-6l6 3v1H-6v-1zM-5-1h2v4h-2zM-1-1h2v4h-2zM3-1h2v4H3zM-6 4H6v1.4H-6z'], metro: ['#1b56a8', 'M-5 5V-5h2.4L0 0l2.6-5H5V5H3V-1L0 4-3-1v6z'], train: ['#444b57', 'M-4-5h8v8l2 2H-6l2-2zM-3-4v3h6v-3z'], bus: ['#2c7fb8', 'M-5-5H5v8H4v2H2V3h-4v2h-2V3h-1zM-4-3v3h8v-3z'], fuel: ['#5c7a94', 'M-4-5h6v10h-6zM3-2l2 1v4H3z'], museum: ['#8a5fae', 'M0-6l6 3v1H-6v-1zM-5-1h2v5h-2zM-1-1h2v5h-2zM3-1h2v5H3z'], cinema: ['#c0463c', 'M-5-4H5v8H-5zM-1.5-2v4l4-2z'] };
      const [col, p] = G[k] || G[{ busstn: 'bus' }[k]] || ['#66707c', 'M-2-2h4v4h-4z'], big = ['metro', 'train', 'busstn'].includes(k), r = k === 'bus' ? 6.5 : big ? 10.5 : 9;
      c.width = c.height = 26 * S; x.scale(S, S); x.translate(13, 13); x.shadowColor = 'rgba(0,0,0,.35)'; x.shadowBlur = 3; x.fillStyle = '#fff'; x.beginPath(); big ? x.roundRect(-r - 1.3, -r - 1.3, 2 * r + 2.6, 2 * r + 2.6, 5) : x.arc(0, 0, r + 1.3, 0, 7); x.fill(); x.shadowBlur = 0; x.fillStyle = col; x.beginPath(); big ? x.roundRect(-r, -r, 2 * r, 2 * r, 4) : x.arc(0, 0, r, 0, 7); x.fill(); x.fillStyle = '#fff'; x.scale(r / 10.5, r / 10.5); x.fill(new Path2D(p), 'evenodd');
    } else { c.width = c.height = 1; }
    this.map.addImage(id, x.getImageData(0, 0, c.width, c.height), { pixelRatio: S });
  }

  // ---------- landmark labels on stems, drawn over the 3D scene so they land in every export
  drawOverlay() {
    if (this.swapping) return;
    const g = this.map.getCanvas(), c = this.ov; if (c.width !== g.width || c.height !== g.height) { c.width = g.width; c.height = g.height; }
    const x = c.getContext('2d'), W = this.el.clientWidth, H = this.el.clientHeight, S = g.width / W; x.setTransform(S, 0, 0, S, 0, 0); x.clearRect(0, 0, W, H);
    const u = Math.max(.85, Math.min(1.25, Math.min(W, H) / 540)), dark = this.theme === 'night', z = this.map.getZoom(), pitch = this.map.getPitch() * Math.PI / 180, b = this.map.getBearing() * Math.PI / 180, B = this.map.getCenter();
    const used = [], cs = this.credit ? '© OpenStreetMap contributors · Overture Maps' + (this.theme === 'satellite' ? ' · Esri, Maxar' : '') : '', cp = (this.safe.bottom && (this.creditPos || 'bl')[0] === 'b' ? 't' : this.safe.top && this.creditPos?.[0] === 't' ? 'b' : (this.creditPos || 'bl')[0]) + (this.creditPos || 'bl')[1];
    x.font = `500 ${9.5 * u}px Mukta, sans-serif`; if (cs) { const w = x.measureText(cs).width + 9, y = cp[0] === 't' ? 0 : H - 14 * u - 6; used.push([cp[1] === 'r' ? W - w : 0, y, cp[1] === 'r' ? W : w, y + 14 * u + 6]); }
    if (this.safe.bottom) used.push([0, H * (1 - this.safe.bottom), W, H]); if (this.safe.top) used.push([0, 0, W, H * this.safe.top]);
    const T = THEMES[this.theme], ahead = (lon, lat, far) => { const ex = (lon - B.lng) * 105567, ny = (lat - B.lat) * 110650, fwd = ex * Math.sin(b) + ny * Math.cos(b), mpp = .0708 * 2 ** (20 - z); return fwd > -H * mpp * 1.2 && fwd < H * mpp * far; };
    if (!this.hidden.has('icons')) {
      const L = []; const cur = this.cur, all = cur && cur.n && !this.icons.includes(cur) && !this.icons.some(i => i.n === cur.n) ? [...this.icons, cur] : this.icons;
      for (const i of all) {
        const me = cur && i.n === cur.n; if (!me && (z < i.z - 4.6 || z < 11.5)) continue;
        const ex = (i.lon - B.lng) * 105567, ny = (i.lat - B.lat) * 110650, fwd = ex * Math.sin(b) + ny * Math.cos(b), mpp = .0708 * 2 ** (20 - z); if (fwd < -H * mpp * 1.2 || fwd > H * mpp * (pitch > .9 ? 3.2 : 2) || Math.hypot(ex, ny) > 60000) continue;
        const p = this.map.project([i.lon, i.lat]), q = this.map.project([i.lon + 10 * Math.cos(b) / 105567, i.lat - 10 * Math.sin(b) / 110650]), k = Math.hypot(q.x - p.x, q.y - p.y) / 10, up = Math.min(i.h * k * Math.sin(pitch), H * .5) + (me ? 34 : 16) * u;
        if (p.x < -40 || p.x > W + 40 || p.y < 0 || p.y - up > H) continue; L.push({ i, me, x: p.x, y: p.y, top: p.y - up, d: me ? -1 : Math.hypot(p.x - W / 2, (p.y - H / 2) * .8) + (17 - i.z) * -14 });
      }
      L.sort((a, b) => a.d - b.d);
      for (const l of L.slice(0, 40)) {
        const n = this.lang === 'mr' ? l.i.mr || l.i.n : l.i.n, m = this.lang === 'both' && l.i.mr && l.i.mr !== l.i.n ? l.i.mr : '', f = (l.me ? 19 : 14.5) * u; x.font = `700 ${f}px Mukta, sans-serif`; const w1 = x.measureText(n).width; x.font = `600 ${f * .84}px Mukta, sans-serif`; const w = Math.max(w1, m ? x.measureText(m).width : 0) + 20 * u, h = f * (m ? 2.28 : 1.42) + 5 * u;
        let X = Math.max(6, Math.min(W - w - 6, l.x - w / 2)), Y = l.top - h; if (l.me) Y = Math.max(H * .06, Y); if (Y < 2) continue;
        if (l.me && this.safe.bottom) Y = Math.min(Y, H * (1 - this.safe.bottom) - h - 6); if (l.me && this.safe.top) Y = Math.max(Y, H * this.safe.top + 6);
        if (!l.me && used.some(r => X < r[2] + 6 && X + w > r[0] - 6 && Y < r[3] + 5 && Y + h > r[1] - 5)) continue; used.push([X, Y, X + w, Y + h]);
        const ink = l.me ? '#ffffff' : dark ? '#f3f5fb' : '#20262d', bg = l.me ? '#16348c' : dark ? 'rgba(20,29,51,.94)' : 'rgba(255,255,255,.96)';
        x.strokeStyle = l.me ? '#16348c' : dark ? '#c5cfe8' : '#39424c'; x.lineWidth = l.me ? 2.6 : 1.6; if (l.x > X + 4 && l.x < X + w - 4) { x.beginPath(); x.moveTo(l.x, Y + h - 1); x.lineTo(l.x, l.top + 14 * u); x.stroke(); x.fillStyle = l.me ? '#e8641b' : x.strokeStyle; x.beginPath(); x.arc(l.x, l.top + 15 * u, l.me ? 4.4 : 2.8, 0, 7); x.fill(); }
        x.save(); x.shadowColor = 'rgba(0,0,0,.3)'; x.shadowBlur = 8 * S; x.shadowOffsetY = 2 * S; x.fillStyle = bg; x.beginPath(); x.roundRect(X, Y, w, h, 7 * u); x.fill(); x.restore();
        x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = ink; x.font = `700 ${f}px Mukta, sans-serif`; x.fillText(n, X + w / 2, Y + f * .78 + 2.5 * u); if (m) { x.globalAlpha = .82; x.font = `600 ${f * .84}px Mukta, sans-serif`; x.fillText(m, X + w / 2, Y + f * 1.76 + 2.5 * u); x.globalAlpha = 1; }
      }
    }
    if (!this.hidden.has('areas') && z < 17) {                                   // area names, drawn here so Devanagari is shaped correctly
      x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round'; const max = z < 10.7 ? 1 : z < 12.1 ? 2 : z < 13.2 ? 2.5 : z < 14.4 ? 3 : 4; let n = 0;
      for (const [en, mr, lon, lat, r] of this.areas) {
        if (r > max || (r === 1 && z > 12.6) || n > 26 || !ahead(lon, lat, pitch > .9 ? 3 : 2)) continue; if (this.cur?.n === en) continue;
        const p = this.map.project([lon, lat]); if (p.x < -20 || p.x > W + 20 || p.y < 14 || p.y > H - 14) continue;
        const A = this.lang === 'mr' ? [mr || en] : this.lang === 'en' || !mr || mr === en ? [en] : [en, mr], f = ({ 1: 31, 2: 18, 2.5: 15.5, 3: 14, 4: 12.5 })[r] * u * (z > 15 ? 1.12 : 1), w = Math.max(...A.map((a, i) => (x.font = `${i ? 600 : 700} ${i ? f * .86 : f}px Mukta, sans-serif`, x.measureText(a).width))), h = f * 1.18 * A.length, X = p.x - w / 2, Y = p.y - h / 2;
        if (X < 4 || X + w > W - 4 || used.some(q => X < q[2] + 8 && X + w > q[0] - 8 && Y < q[3] + 6 && Y + h > q[1] - 6)) continue; used.push([X, Y, X + w, Y + h]); n++;
        A.forEach((a, i) => { x.font = `${i ? 600 : 700} ${i ? f * .86 : f}px Mukta, sans-serif`; const y = Y + f * 1.18 * (i + .5); x.strokeStyle = T.halo; x.lineWidth = 4.2 * u; x.strokeText(a, p.x, y); x.fillStyle = r < 3 ? T.place : T.place2; x.fillText(a, p.x, y); });
      }
    }
    if (cs) { x.font = `500 ${9.5 * u}px Mukta, sans-serif`; const X = cp[1] === 'r' ? W - 9 : 9, Y = cp[0] === 't' ? 9 + 9.5 * u : H - 8; x.textAlign = cp[1] === 'r' ? 'right' : 'left'; x.textBaseline = 'alphabetic'; x.lineWidth = 2.6; x.strokeStyle = dark ? 'rgba(8,13,27,.8)' : 'rgba(255,255,255,.8)'; x.fillStyle = dark ? '#c5cfe8' : '#3a4148'; x.strokeText(cs, X, Y); x.fillText(cs, X, Y); }
  }
  compose(w, h) { const c = this.cc ||= document.createElement('canvas'); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } const x = c.getContext('2d'); x.drawImage(this.map.getCanvas(), 0, 0, w, h); x.drawImage(this.ov, 0, 0, w, h); return c; }

  // ---------- exports
  async withSize(w, h, fn) { const pr = this.map.getPixelRatio(), lv = this.live; this.live = false; this.map.setPixelRatio(w / this.el.clientWidth); try { await this.settle(); return await fn(); } finally { this.map.setPixelRatio(pr); this.live = lv; } }
  png(w, h) { return this.withSize(w, h, () => new Promise(r => this.compose(w, h).toBlob(r, 'image/png'))); }
  mp4(w, h, fps, onProgress, stop = () => false) {
    return this.withSize(w, h, async () => {
      if (!window.VideoEncoder) throw Error('This browser cannot encode video. Use Chrome or Edge, or the render command.');
      let codec, mux; for (const [c, m] of [['avc1.640033', 'avc'], ['avc1.4d0033', 'avc'], ['vp09.00.41.08', 'vp9']]) { const s = await VideoEncoder.isConfigSupported({ codec: c, width: w, height: h, bitrate: 16e6, framerate: fps }).catch(() => 0); if (s?.supported) { codec = c; mux = m; break; } } if (!codec) throw Error('No MP4 encoder in this browser. Use the render command.');
      const M = new Mp4Muxer.Muxer({ target: new Mp4Muxer.ArrayBufferTarget(), video: { codec: mux, width: w, height: h, frameRate: fps }, fastStart: 'in-memory' }); let err; const E = new VideoEncoder({ output: (c, m) => M.addVideoChunk(c, m), error: e => err = e }); E.configure({ codec, width: w, height: h, bitrate: 16e6, framerate: fps });
      const N = Math.round(this.sh.dur * fps); for (let i = 0; i < N && !stop(); i++) { this.seek(i / fps); await this.settle(); const f = new VideoFrame(this.compose(w, h), { timestamp: i * 1e6 / fps, duration: 1e6 / fps }); E.encode(f, { keyFrame: i % (fps * 2) === 0 }); f.close(); while (E.encodeQueueSize > 4) await new Promise(r => setTimeout(r, 4)); if (err) throw err; onProgress?.((i + 1) / N); }
      if (stop()) { E.close(); return null; } await E.flush(); M.finalize(); return new Blob([M.target.buffer], { type: 'video/mp4' });
    });
  }
}
