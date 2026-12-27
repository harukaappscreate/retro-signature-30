// RETRO SIGNATURE 30 in a browser. The typewriter itself is the program in WASM (../web); this file shows it.
// Copyright (c) 2026 haruka_apps. MIT License.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import J from './model.json';
import WASM from 'bin:wasm';
import FRONT from 'bin:front';
import BACKS from 'bin:back';

const $ = q => document.querySelector(q), all = q => [...document.querySelectorAll(q)], bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const X = (await WebAssembly.instantiate(bytes(WASM), {})).instance.exports, RATE = X.rate(), PIECE = X.piece();
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, small = Math.min(screen.width, innerWidth) < 700;

// ---------------------------------------------------------------- words
const JA = { head: '名前を打つと、その名前のテーマ曲が鳴る。', push: 'レバーを押す', stop: '止める', volume: '音量', speed: '速さ', v1: '機械', v2: '紙', v3: '金の線', v4: '裏', v5: 'ばらす', v6: '1枚の板', save: '曲を保存（WAV）', link: 'この名前のリンクをコピー', yours: 'ローマ字で名前', copied: 'コピーしました', full: '16文字まで入ります', only: '打てるのは A〜Z と . - _ と空白です',
  h2a: '文字が、そのまま音になる', p1: '最初の2小節は、名前を1文字ずつ音にした物です。アルファベットを7つずつ折り返して、7つの音に当てはめます。昔から作曲家が、名前を曲に隠すのに使ってきた方法です。', p2: '調、速さ、長調か短調、低音、太鼓は、名前全体から決まります。くじ引きはしません。同じ名前なら、ここでも基板でも、同じ曲になります。',
  h2b: '金の扇は、本物の配線', p3: 'キー30個、金の線30本。昔のタイプライターの活字の棒のように、まん中へ集まります。飾りではありません。1本が1つのキーを、扇の奥のチップまでつないでいます。全部が板の表だけで、穴は1つもありません。キーを押すと、その線が明るくなります。',
  h2c: '1枚の基板が、57枚に分かれる', p4: '本体、側板、紙、筒、レバー、キーの頭まで、全部が250 × 421.5mmの1枚の基板から折り取った板です。差し込んで、はんだで留めます。この機械に貼ってある絵は、工場に送るファイルそのものです。', p5: '基板は、まだ作っていません。このページの曲と音と紙は、基板と同じプログラムが作っています。キーとレバーは、見やすいように本物より大きく動きます。名前はこのページの中だけで使い、どこにも送りません。', files: 'ファイルとくわしい説明（GitHub、英語）', machine: '基板で組んだタイプライター。キーとレバーが動きます', name: '名前（16文字まで）', look: '見る所' };
const EN = { stop: 'Stop', copied: 'Copied', full: 'There is room for 16 letters', only: 'The keys are A to Z, . - _ and space' };
all('[data-t]').forEach(e => EN[e.dataset.t] = e.textContent); all('[data-a]').forEach(e => EN[e.dataset.a] = e.getAttribute('aria-label')); EN.yours = $('#name').placeholder;
let ja = false; const T = k => (ja ? JA : EN)[k];
function words() { document.documentElement.lang = ja ? 'ja' : 'en'; all('[data-t]').forEach(e => e.textContent = T(e.dataset.t)); all('[data-a]').forEach(e => e.setAttribute('aria-label', T(e.dataset.a))); $('#name').placeholder = T('yours'); $('#lang').textContent = ja ? 'English' : '日本語'; $('#lang').lang = ja ? 'en' : 'ja'; label(); }
const keep = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } };

// ---------------------------------------------------------------- the picture of the board
async function picture(b64, scale) {   // red: open gold, green: white print, blue: copper under the solder mask
  const im = await createImageBitmap(new Blob([bytes(b64)], { type: 'image/webp' })), w = Math.round(im.width * scale), h = Math.round(im.height * scale), mk = (a, b) => { const c = document.createElement('canvas'); c.width = a; c.height = b; return c; };
  const c = mk(w, h), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, w, h); const d = g.getImageData(0, 0, w, h), p = d.data, m = mk(w >> 1, h >> 1), mg = m.getContext('2d'), md = mg.createImageData(w >> 1, h >> 1), q = md.data;
  for (let y = 0; y < h >> 1; y++) for (let x = 0; x < w >> 1; x++) { const i = (y * 2 * w + x * 2) * 4, o = (y * (w >> 1) + x) * 4, a = p[i] / 255, s = p[i + 1] / 255; q[o] = 255; q[o + 1] = 255 * (.52 - .24 * a + .22 * s); q[o + 2] = 255 * a; q[o + 3] = 255; }
  for (let i = 0; i < p.length; i += 4) { const a = p[i] / 255, s = p[i + 1] / 255, u = p[i + 2] / 255; for (let k = 0; k < 3; k++) { let v = [19, 20, 23][k] + u * [9, 10, 11][k]; v += ([228, 172, 82][k] - v) * a; v += ([236, 230, 214][k] - v) * s; p[i + k] = v; } p[i + 3] = 255; }
  g.putImageData(d, 0, 0); mg.putImageData(md, 0, 0); const t = (e, srgb) => { const t = new THREE.CanvasTexture(e); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  const r = t(m); return new THREE.MeshStandardMaterial({ map: t(c, true), roughnessMap: r, metalnessMap: r, metalness: 1, roughness: 1 });
}
const canvas = $('#gl'), R = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'low-power' }); R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = .96;
const S = new THREE.Scene(); S.background = new THREE.Color('#d8cfbf'); { const p = new THREE.PMREMGenerator(R); S.environment = p.fromScene(new RoomEnvironment(), .04).texture; S.environmentIntensity = .66; }
const cam = new THREE.PerspectiveCamera(30, 1, .1, 60), orbit = new OrbitControls(cam, canvas); Object.assign(orbit, { enableDamping: true, enablePan: false, enableZoom: false, minDistance: .8, maxDistance: 14, maxPolarAngle: 1.52 });
const sun = new THREE.DirectionalLight('#fff0d8', 1.9); sun.position.set(-3, 5.4, 3.2); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -3.2, right: 3.2, top: 3.4, bottom: -3.4, near: 1, far: 13 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .008; S.add(sun);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ opacity: .24, color: '#4a3a24' })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; S.add(floor);
const M = new THREE.Group(); M.rotation.x = -Math.PI / 2; M.scale.setScalar(.01); M.position.z = .68; S.add(M);     // 1 = 100 mm; inside M: x right, y back, z up, in mm
const [front, back] = await Promise.all([picture(FRONT, small ? .6 : 1), picture(BACKS, small ? .7 : 1)]);
const plain = (c, r, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m }), fr4 = plain('#8d7c4c', .75), gold = plain('#e0b064', .3, 1), steel = plain('#bdbdb8', .32, 1), plastic = plain('#17171a', .45), solder = plain('#c9c9c4', .32, 1), amber = plain('#6f4a1c', .45), chip = plain('#1b1c1f', .6), res = plain('#26272b', .5), tan = plain('#9a7b50', .6);
const v3 = (x, y, z) => new THREE.Vector3(x, y, z), basis = (o, a, b) => { const A = v3(...a), B = v3(...b); return new THREE.Matrix4().makeBasis(A, B, A.clone().cross(B)).setPosition(...o); }, move = (x, y, z) => new THREE.Matrix4().makeTranslation(x, y, z);
const v2 = f => { const r = []; for (let i = 0; i < f.length; i += 2) r.push(new THREE.Vector2(f[i], f[i + 1])); return r; };
function slab(p, z, uv) {   // two faces and the edge of a flat piece
  const e = v2(p.e), h = p.h.map(v2); if (THREE.ShapeUtils.isClockWise(e)) e.reverse(); h.forEach(x => { if (!THREE.ShapeUtils.isClockWise(x)) x.reverse(); }); const pts = e.concat(...h), f = THREE.ShapeUtils.triangulateShape(e, h);
  const mk = (pos, uvs) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2)); g.computeVertexNormals(); return g; };
  const face = (zz, rev) => { const a = [], u = []; for (const t of f) for (const i of rev ? [t[0], t[2], t[1]] : t) { const q = pts[i]; a.push(q.x, q.y, zz); u.push(...uv(q.x, q.y)); } return mk(a, u); }, a = [], u = [];
  for (const c of [e, ...h]) c.forEach((q, i) => { const r = c[(i + 1) % c.length]; a.push(q.x, q.y, z, r.x, r.y, z, r.x, r.y, z + J.T, q.x, q.y, z, r.x, r.y, z + J.T, q.x, q.y, z + J.T); for (let k = 0; k < 12; k++) u.push(0); });
  return [face(z + J.T), face(z, true), mk(a, u)];
}
const mesh = (g, m, to) => { const x = new THREE.Mesh(g, m); x.castShadow = x.receiveShadow = true; to.add(x); return x; }, pick = [], O = {};
const [PW, PH] = J.panel, FLAT = [-PW / 2, -PH / 2 + 34];
// how far each piece goes when the machine is taken apart (mm; x right, y back, z up)
const AWAY = n => n === 'sideL' ? [-62, 0, 0] : n === 'sideR' ? [62, 0, 0] : n === 'lever' ? [-112, 0, 6] : n === 'paddle' ? [-124, -8, 26] : /^knobL/.test(n) ? [-150 - 13 * n[5], 0, 0] : /^knobR/.test(n) ? [92 + 13 * n[5], 0, 0] : n === 'apron' ? [0, -58, 0] : n === 'back' ? [0, 58, 6] : n === 'ruler' ? [0, -4, 40] : n === 'paper' ? [0, 26, 96] : /^slat/.test(n) ? [0, 10 + 2 * n[4], 58 + 4 * (3 - Math.abs(3 - n[4]))] : /^key/.test(n) ? [0, -9, 30] : n === 'space' ? [0, -14, 30] : /^spool/.test(n) ? [0, -3, 20 + 11 * n[6]] : [0, 0, 0];
for (const [n, p] of Object.entries(J.pieces)) {
  const [a, b, c, d] = p.m, uv = (x, y) => [(a * x + b * y + p.t[0]) / PW, (c * x + d * y + p.t[1]) / PH], g = new THREE.Group(), [up, down, edge] = slab(p, p.z, uv);
  [[up, p.mir ? back : front], [down, p.mir ? front : back], [edge, fr4]].forEach(([q, m]) => mesh(q, m, g).userData.n = n); M.add(g); g.matrixAutoUpdate = false;
  const home = basis(p.o, p.a, p.b), flat = new THREE.Matrix4().set(a, b, 0, p.t[0] + FLAT[0], c, d, 0, p.t[1] + FLAT[1], 0, 0, p.mir ? -1 : 1, p.mir ? p.z + J.T : -p.z, 0, 0, 0, 1), split = m => { const o = { p: v3(), q: new THREE.Quaternion(), s: v3() }; m.decompose(o.p, o.q, o.s); return o; };
  O[n] = { g, home, H: split(home), F: split(flat), away: v3(...AWAY(n)), wait: Math.random() }; if (/^key|^space|^lever|^paddle|^spool/.test(n)) pick.push(...g.children);
}
// the frame that is left over
const scrap = new THREE.Group(); { const uv = (x, y) => [x / PW, y / PH]; for (const p of J.scrap) { const [a, b, c] = slab(p, 0, uv); mesh(a, front, scrap); mesh(b, back, scrap); mesh(c, fr4, scrap); } scrap.position.set(...FLAT, 0); M.add(scrap); }
// ---------------------------------------------------------------- the parts
const box = new THREE.BoxGeometry(1, 1, 1), rod = new THREE.CylinderGeometry(1, 1, 1, 28).rotateX(Math.PI / 2), hexa = new THREE.CylinderGeometry(1, 1, 1, 6).rotateX(Math.PI / 2), deck = O.deck.g, late = [], loose = [];
const put = (geo, m, to, x, y, z, a, b, c, turn = 0) => { const o = mesh(geo, m, to); o.position.set(x, y, z + c / 2); o.scale.set(a, b, c); o.rotation.z = turn; return o; };
const many = (geo, m, to, list) => { const I = new THREE.InstancedMesh(geo, m, list.length); list.forEach(([x, y, z, a, b, c, t = 0], i) => I.setMatrixAt(i, move(x, y, z + c / 2).multiply(new THREE.Matrix4().makeRotationZ(t)).scale(v3(a, b, c)))); I.castShadow = I.receiveShadow = true; I.computeBoundingSphere(); to.add(I); return I; };
const sw = [...J.keys.map(k => [k.u, k.v]), ...J.space]; many(box, plastic, deck, sw.map(([u, v]) => [u, v, 0, 6.2, 6.2, 3.3])); many(box, steel, deck, sw.map(([u, v]) => [u, v, 3.3, 5.6, 5.6, .2])); many(rod, plastic, deck, sw.map(([u, v]) => [u, v, 3.5, 1.6, 1.6, 6]));
many(box, solder, deck, J.pads.map(([x, y, w, h, a]) => [x, y, 0, w * .94, h * .94, .09, a * Math.PI / 180]));
const COL = { R: res, RN: res, C: tan, U: chip, Q: chip, D: chip, DP: chip, F: plain('#2f4a3a', .55), IC: chip, TACT: steel }; for (const k in COL) { const l = J.parts.filter(p => p[0] === k); if (l.length) many(box, COL[k], deck, l.map(([, u, v, w, h, t, a]) => [u, v, .1, w, h, t - .1, a * Math.PI / 180])); }
put(box, plain('#22242a', .6), deck, ...J.s3, 0, 25.5, 18, .8); put(box, steel, deck, J.s3[0] - 3.1, J.s3[1], .8, 17.6, 15.8, 2.4); put(box, steel, deck, J.usb[0], J.usb[1], .05, 8.94, 7.3, 3.2); put(box, plastic, deck, J.fpc[0], J.fpc[1], .1, 27, 4.6, 1.9);
for (const [u, v] of J.pots) { put(box, chip, deck, u, v, 0, 9.7, 12, 6.8); put(rod, steel, deck, u, v, 6.8, 3.4, 3.4, 1.2); put(rod, steel, deck, u, v, 8, 2.98, 2.98, 7); }
loose.push(put(rod, plastic, deck, ...J.speaker, -J.T - 5.4, 14, 14, 5.2));
{ const s = O.sideL.g, [y, z] = J.lever; put(box, plastic, s, y, z, -J.T - 3.3, 6.2, 6.2, 3.3); put(rod, plastic, s, y, z, -J.T - 9.5, 1.6, 1.6, 6.2); }
const paper = O.paper.g, dim = new THREE.Color(), lcd = new THREE.DataTexture(new Uint8Array(240 * 320 * 4), 240, 320); Object.assign(lcd, { colorSpace: THREE.SRGBColorSpace, flipY: true, magFilter: THREE.LinearFilter, minFilter: THREE.LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 8 });
loose.push(put(box, plastic, paper, 0, 58.05, -J.T - 2.6, 50, 69.2, 2.4)); const glass = new THREE.Mesh(new THREE.PlaneGeometry(43.2, 57.6), new THREE.MeshBasicMaterial({ map: lcd, toneMapped: false })); glass.position.set(0, 60.8, -1.3); paper.add(glass); loose.push(glass);
{ // the film of the display: down behind the paper, a bend, and into its connector
  const P = O.paper.home, D = O.deck.home, q = (m, y, z) => { const v = v3(0, y, z).applyMatrix4(m); return new THREE.Vector2(v.y, v.z); }, c = new THREE.CubicBezierCurve(q(P, 23.5, -3.1), q(P, 4, -3.1), q(D, 131, 1.3), q(D, 120.4, 1.2)).getPoints(24), pos = [], idx = []; c.forEach((p, i) => { pos.push(-10.25, p.x, p.y, 10.25, p.x, p.y); if (i) { const k = i * 2; idx.push(k - 2, k - 1, k, k, k - 1, k + 1); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); const m = amber.clone(); m.side = THREE.DoubleSide; late.push(mesh(g, m, M)); }
// solder, bolts: only on the finished machine
for (const [y, z, an, w, n] of J.slots) for (const s of [1, -1]) { const a = an * Math.PI / 180, g = new THREE.Group(); g.applyMatrix4(basis([s * 74.8, y, z], [0, Math.cos(a), Math.sin(a)], [0, -Math.sin(a), Math.cos(a)])); M.add(g); late.push(g); for (const d of [-1.25, 1.25]) { const two = n === 'deck' && w === 12 && s < 0; for (const e of two ? [-1, 1] : [0]) put(box, solder, g, e * 3.4, d, s > 0 ? 0 : -.6, two ? 4.4 : w - .6, 1.1, .6); } }
{ const X_ = (x0, x1, r, y, z, m = gold, geo = rod) => { const g = new THREE.Group(); g.applyMatrix4(basis([(x0 + x1) / 2, y, z], [0, 1, 0], [0, 0, 1])); M.add(g); late.push(g); put(geo, m, g, 0, 0, -Math.abs(x1 - x0) / 2, r, r, Math.abs(x1 - x0)); }, [[a, b], [c, d]] = J.bolts;
  X_(-74.9, -84.7, 2.75, a, b); X_(-74.9, -84.7, 2.75, c, d); X_(-73, -98.2, 1.45, a, b, steel); X_(-73, -87.4, 1.45, c, d, steel); X_(-93.9, -97.6, 3.2, a, b, steel, hexa); X_(73, 87, 1.45, a, b, steel); X_(81.7, 85.4, 3.2, a, b, steel, hexa); X_(-86.5, -88, 2.85, c, d, steel); }
// a second skin on each gold line, seen only while its key is down
const glow = {}; for (const l of J.lines) { const g = new THREE.ShapeGeometry(Object.assign(new THREE.Shape(v2(l.e)), { holes: l.h.map(h => new THREE.Path(v2(h))) })), m = new THREE.MeshBasicMaterial({ color: '#fff6da', transparent: true, opacity: 0, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }), x = new THREE.Mesh(g, m); x.position.z = .06; x.visible = false; deck.add(x); glow[l.k] = { x, m, v: 0, on: 0 }; }

// ---------------------------------------------------------------- sound
let ac = null, out = null, quiet = null, vol = .7, turn = .5, marks = [], q = 0, over = true; const SPEED = v => v < .5 ? .6 + .8 * v : 1 + 1.2 * (v - .5), lead = () => document.hidden ? 2.5 : .3;
function audio() { if (!ac) { ac = new (window.AudioContext || window.webkitAudioContext)(); out = ac.createGain(); out.gain.value = vol * vol * 1.4; out.connect(ac.destination); } if (ac.state !== 'running') ac.resume(); return ac; }
const samples = p => new Float32Array(X.memory.buffer, p, PIECE).slice();
function play() { hush(); audio(); quiet = ac.createGain(); quiet.connect(out); q = ac.currentTime + .08; over = false; marks = []; fill(); }
function fill() { if (over || !quiet) return; while (q < ac.currentTime + lead()) { const a = X.at(); if (a < 0) { over = true; break; } const f = samples(X.sound(SPEED(turn))), b = ac.createBuffer(1, PIECE, RATE), s = ac.createBufferSource(); b.copyToChannel(f, 0); s.buffer = b; s.connect(quiet); if (q < ac.currentTime) q = ac.currentTime + .02; s.start(q); marks.push([q, a, X.at() < 0 ? a : X.at()]); q += PIECE / RATE; } }
function hush() { if (quiet) { const g = quiet, t = ac.currentTime; g.gain.setValueAtTime(1, t); g.gain.linearRampToValueAtTime(0, t + .03); setTimeout(() => g.disconnect(), 80); } quiet = null; over = true; marks = []; }
function where() { const t = ac.currentTime - (ac.outputLatency || 0); while (marks.length > 1 && marks[1][0] <= t) marks.shift(); if (!marks.length || over && t > q) return -1; const [a, b, c] = marks[0]; return b + (c - b) * Math.max(0, Math.min(1, (t - a) * RATE / PIECE)); }
const clicks = {}; function click(m) { audio(); if (!clicks[m]) { X.click(m); const b = ac.createBuffer(1, PIECE * 5, RATE); for (let i = 0; i < 5; i++) b.copyToChannel(samples(X.sound2(1)), 0, i * PIECE); clicks[m] = b; } const s = ac.createBufferSource(), g = ac.createGain(); g.gain.value = .6; s.buffer = clicks[m]; s.connect(g).connect(out); s.start(); }
setInterval(fill, 60); document.addEventListener('visibilitychange', () => { if (quiet) fill(); });

// ---------------------------------------------------------------- typing
const dec = new TextDecoder(), name = () => dec.decode(new Uint8Array(X.memory.buffer, X.text(), X.name())), hand = s => { const b = new TextEncoder().encode(s.slice(0, 40)); new Uint8Array(X.memory.buffer, X.text(), b.length).set(b); return b.length; }, tidy = s => s.toUpperCase().replace(/[^A-Z ._-]/g, '').replace(/ +/g, ' ').slice(0, 16);
const down = {}; let awake = true; const wake = () => { awake = true; };
function press(k) {   // 'A'..'Z', '.', '-', '_', ' ', '<' back, '!' lever
  audio(); const r = X.press(k === '<' ? 8 : k === '!' ? 1 : k.charCodeAt(0)); down[k === '!' ? 'lever' : k === ' ' ? 'space' : 'key' + k] = 1; if (glow[k]) glow[k].on = 1;
  if (r === 1) play(); else if (X.state() !== 1) hush(); if (r >= 64) click(r - 64); if (r === 1 && small && view === 'all') look('paper'); shown(); return r;
}
function shown() { const n = name(); if (tidy($('#name').value) !== n || $('#name').value.length > 16) $('#name').value = n; if (document.activeElement !== $('#name')) $('#name').value = n; const h = n.trim() ? '#n=' + encodeURIComponent(n) : ''; if (location.hash !== h) try { history.replaceState(null, '', h || location.pathname + location.search); } catch (e) { } label(); wake(); }
let strip = '', said = 0; const say = k => { $('#say').textContent = k ? T(k) : ''; clearTimeout(said); if (k) said = setTimeout(() => say(''), 3500); };
const SOL = ['do', 're', 'mi', 'fa', 'sol', 'la', 'si'], first = n => (n.split(/[ ._-]+/).find(w => w) || '').slice(0, 8);
function label() { const n = name(), on = !!n.trim(), playing = X.state() === 1; $('#go').textContent = T(playing ? 'stop' : 'push'); $('#go').disabled = $('#save').disabled = $('#link').disabled = !on; const w = first(n); if (w !== strip) { strip = w; $('#letters').replaceChildren(...[...w].map(c => { const s = document.createElement('span'), t = document.createElement('small'); s.textContent = c; t.textContent = SOL[(c.charCodeAt(0) - 60) % 7]; s.append(t); return s; })); } }
function light() { const k = X.state() === 1 ? X.note() : -1, l = strip.length, n = l <= 3 ? 2 * l : l; [...$('#letters').children].forEach((e, i) => e.classList.toggle('on', k >= 0 && k < n && k % l === i)); }
const set = n => { hush(); X.set_name(hand(tidy(n))); shown(); };
$('#name').addEventListener('input', e => { if (e.isComposing) return; const v = e.target.value, t = tidy(v), old = name(); if (/[^A-Za-z ._-]/.test(v)) say('only'); if (t.length === old.length + 1 && t.startsWith(old)) press(t.at(-1)); else if (t === old.slice(0, -1)) press('<'); else if (t !== old) set(t); else { if (v.length > 16) say('full'); e.target.value = old; } if (X.state() === 0) e.target.value = name(); });
$('#name').addEventListener('compositionend', e => { const t = tidy(e.target.value.normalize('NFKC')); if (t !== name()) set(t); e.target.value = name(); say('only'); });
$('#name').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); e.target.blur(); press('!'); } });
addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey || e.altKey || e.isComposing || /INPUT/.test(e.target.tagName)) return; const btn = e.target.tagName === 'BUTTON' || e.target.tagName === 'A'; if (e.key === 'Enter') { if (btn) return; e.preventDefault(); if (!e.repeat) press('!'); } else if (e.key === 'Backspace') { e.preventDefault(); press('<'); } else if (e.key.length === 1 && !(btn && e.key === ' ')) { const c = e.key.toUpperCase(); if (/[A-Z ._-]/.test(c)) { e.preventDefault(); if (!e.repeat) { if (name().length === 16 && X.state() === 0) say('full'); press(c); } } } });
$('#go').onclick = () => press('!'); all('#try button').forEach(b => b.onclick = () => { set(b.textContent); press('!'); });
$('#vol').oninput = e => volume(+e.target.value); $('#speed').oninput = e => speed(+e.target.value);
function volume(v) { vol = Math.max(0, Math.min(1, v)); $('#vol').value = vol; if (out) out.gain.setTargetAtTime(vol * vol * 1.4, ac.currentTime, .02); wake(); }
function speed(v) { turn = Math.max(0, Math.min(1, v)); if (Math.abs(turn - .5) < .02) turn = .5; $('#speed').value = turn; $('#speedv').textContent = SPEED(turn).toFixed(2); wake(); }
function wav() { X.tape(hand(name())); const p = []; while (!X.done2()) p.push(samples(X.sound2(SPEED(turn)))); for (let i = 0; i < 8; i++) p.push(samples(X.sound2(1))); const n = p.length * PIECE, b = new DataView(new ArrayBuffer(44 + n * 2)), s = (o, t) => [...t].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0))); s(0, 'RIFF'); b.setUint32(4, 36 + n * 2, true); s(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true); b.setUint32(24, RATE, true); b.setUint32(28, RATE * 2, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); s(36, 'data'); b.setUint32(40, n * 2, true); let o = 44; for (const f of p) for (const v of f) { b.setInt16(o, Math.max(-1, Math.min(1, v)) * 32767, true); o += 2; } return b.buffer; }
$('#save').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([wav()], { type: 'audio/wav' })); a.download = name().trim().replace(/[ .]/g, '_') + '.wav'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000); };
$('#link').onclick = async () => { const u = location.href; try { await navigator.clipboard.writeText(u); say('copied'); } catch (e) { $('#say').textContent = u; } };
$('#lang').onclick = () => { ja = !ja; keep('signature.lang', ja ? 'ja' : 'en'); words(); };

// ---------------------------------------------------------------- looking
let view = 'all', want = 0, stage = 0, fly = null; const wide = () => Math.max(1, .92 / Math.max(.42, cam.aspect));
const VIEW = { all: [[-1.75, 2.35, 3.55], [0, .56, .02], 0], paper: [[-.05, 1.42, .72], [0, 1.03, -.62], 0], wires: [[0, 3.35, 1.05], [0, .3, .02], 0], back: [[2.1, 1.9, -3.7], [0, .55, 0], 0], apart: [[-3.0, 3.0, 5.7], [-.28, .74, 0], 1], board: [[0, 8.5, 2.9], [0, 0, .32], 2] };
function look(n) { view = n; const v = VIEW[n], w = n === 'paper' ? Math.max(1, .74 / cam.aspect) : n === 'board' ? Math.max(1, 1.02 / Math.max(.42, cam.aspect)) * .92 : n === 'apart' ? Math.max(1, 1.5 / Math.max(.42, cam.aspect)) : wide(), t = v3(...v[1]); want = v[2]; fly = { p: v3(...v[0]).sub(t).multiplyScalar(w).add(t), t, a: cam.position.clone(), b: orbit.target.clone(), k: calm ? 1 : 0, d: Math.abs(want - stage) > .5 ? 1.9 : 1.0 }; all('[data-v]').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === n)); $('h1').classList.toggle('off', n !== 'all'); wake(); }
all('[data-v]').forEach(b => b.onclick = () => look(b.dataset.v));
const ray = new THREE.Raycaster(), at = new THREE.Vector2(), hit = e => { if (stage > .02) return; const r = canvas.getBoundingClientRect(); at.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(at, cam); return ray.intersectObjects(pick, false)[0]?.object.userData.n; };
let knob = null; canvas.addEventListener('pointerdown', e => { fly = null; const n = hit(e); if (!n) return; if (n.startsWith('spool')) { knob = { r: n[5] === 'R', x: e.clientX, y: e.clientY, v: n[5] === 'R' ? turn : vol }; orbit.enabled = false; canvas.setPointerCapture(e.pointerId); return; } orbit.enabled = false; setTimeout(() => orbit.enabled = true, 60); press(/lever|paddle/.test(n) ? '!' : n === 'space' ? ' ' : n.slice(3)); }, true);
canvas.addEventListener('pointermove', e => { if (knob) { const d = (e.clientX - knob.x - (e.clientY - knob.y)) / 180; (knob.r ? speed : volume)(knob.v + d); } else if (e.pointerType === 'mouse' && !e.buttons) canvas.style.cursor = hit(e) ? 'pointer' : 'grab'; }); for (const t of ['pointerup', 'pointercancel']) addEventListener(t, () => { if (knob) { knob = null; orbit.enabled = true; } }); orbit.addEventListener('change', wake);

// ---------------------------------------------------------------- every moment
function size() { const w = canvas.clientWidth, h = canvas.clientHeight; R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); wake(); }
const ease = t => t < .5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2, one = (a, b) => Math.max(0, Math.min(1, (a - b))), P0 = v3(), Q0 = new THREE.Quaternion(), S1 = v3(1, 1, 1), tilt = new THREE.Matrix4(), LV = v3(-86.4, ...J.bolts[0]), LA = v3(0, .64, .77).normalize();
function pose() {   // stage 0: the machine, 1: apart, 2: flat, one board
  const a = ease(one(stage, 0)); for (const n in O) { const o = O[n], f = ease(one((stage - 1) * 1.5, o.wait * .5)); P0.copy(o.H.p).addScaledVector(o.away, a); if (f > 0) { const z = Math.sin(f * Math.PI) * 26; P0.lerp(o.F.p, f); P0.z += z; Q0.slerpQuaternions(o.H.q, o.F.q, f); } else Q0.copy(o.H.q); o.g.matrix.compose(P0, Q0, S1);
    const d = down[n === 'paddle' ? 'lever' : n]; if (d && stage < .02) { const s = Math.sin(Math.min(1, d) * Math.PI / 2); if (n === 'lever' || n === 'paddle') o.g.matrix.premultiply(tilt.makeTranslation(LV.x, LV.y, LV.z).multiply(new THREE.Matrix4().makeRotationAxis(LA, .05 * s)).multiply(move(-LV.x, -LV.y, -LV.z))); else o.g.matrix.multiply(move(0, 0, -1.3 * s)); }
    if (/^spool/.test(n)) o.g.matrix.multiply(tilt.makeRotationZ(-(n[5] === 'R' ? (turn - .5) * 4.7 : (vol - .5) * 4.7) * (1 - f))); if (/^knob/.test(n)) o.g.matrix.multiply(tilt.makeRotationZ((n[4] === 'R' ? 1 : -1) * spin * (1 - f))); o.g.matrixWorldNeedsUpdate = true; }
  late.forEach(g => g.visible = stage < .02); loose.forEach(g => g.visible = stage < 1.02); scrap.visible = stage > 1.55; scrap.position.z = -26 * (1 - ease(one((stage - 1.55) / .45, 0)));
}
let last = performance.now(), spin = 0, heard = 0; function step(t) {
  const ms = Math.min(100, Math.max(1, Math.round(t - last))), dt = ms / 1000; last = t;
  if (X.state() === 1 && ac) { const h = quiet ? where() : -1; X.heard(h); if (h >= 0) awake = true; }
  const was = X.state(); X.tick(ms); if (X.printed()) { lcd.image.data.set(new Uint8Array(X.memory.buffer, X.paper(), 240 * 320 * 4)); lcd.needsUpdate = true; awake = true; heard++; } if (was !== X.state()) { label(); if (was === 1) hush(); } light();
  for (const n in down) { down[n] -= dt * 5; awake = true; if (down[n] <= 0) delete down[n]; }
  for (const k in glow) { const g = glow[k]; if (!g.on && !g.v) continue; awake = true; if (g.on) { g.v = Math.min(1, g.v + dt / .3); if (g.v === 1) g.on = 0; } else g.v = Math.max(0, g.v - dt / .9); g.m.opacity = .95 * ease(g.v); g.x.visible = g.v > 0; }
  if (stage !== want) { stage = calm ? want : stage < want ? Math.min(want, stage + dt / 1.35) : Math.max(want, stage - dt / 1.2); awake = true; }
  if (fly) { fly.k = Math.min(1, fly.k + dt / fly.d); const e = ease(fly.k); cam.position.lerpVectors(fly.a, fly.p, e); orbit.target.lerpVectors(fly.b, fly.t, e); awake = true; if (fly.k === 1) fly = null; }
  orbit.update(); if (awake) { awake = false; pose(); R.render(S, cam); } requestAnimationFrame(step);
}
addEventListener('resize', size); X.begin(); size(); { const w = wide(), t = v3(...VIEW.all[1]); cam.position.set(...VIEW.all[0]).sub(t).multiplyScalar(w).add(t); orbit.target.copy(t); }
const from = () => { const m = /[#&]n=([^&]*)/.exec(location.hash); if (m) try { set(decodeURIComponent(m[1])); } catch (e) { } }; addEventListener('hashchange', from); from(); ja = keep('signature.lang') === 'ja'; words(); shown(); requestAnimationFrame(step);
window.signature = { X, press, look, set, name, state: () => ({ name: name(), state: X.state(), note: X.note(), stage, want, view, audio: ac && ac.state, prints: heard }), at: s => { stage = want = s; wake(); }, wav, draw: () => { pose(); R.render(S, cam); }, O, cam, orbit };
