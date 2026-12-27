// Puts everything into one page: node build.mjs signature_web.wasm TEXTURE_FOLDER ../../docs      (npm install three esbuild)
// Copyright (c) 2026 haruka_apps. MIT License.
import { build } from 'esbuild'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), [wasm, tex, out] = process.argv.slice(2), files = { wasm, front: tex + '/f.webp', back: tex + '/b.webp' };
const bin = { name: 'bin', setup(b) { b.onResolve({ filter: /^bin:/ }, a => ({ path: a.path.slice(4), namespace: 'bin' })); b.onLoad({ filter: /.*/, namespace: 'bin' }, a => ({ contents: fs.readFileSync(files[a.path]).toString('base64'), loader: 'text' })); } };
const r = await build({ entryPoints: [here + '/app.js'], bundle: true, minify: true, write: false, format: 'esm', target: 'es2022', plugins: [bin], legalComments: 'none', charset: 'utf8', nodePaths: (process.env.NODE_PATH || '').split(':').filter(Boolean) });
let s = fs.readFileSync(here + '/page.src.html', 'utf8'); const js = r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
for (const [k, v] of [['@FONT@', fs.readFileSync(here + '/elite.woff2').toString('base64')], ['<script>@APP@', '<script type="module">' + js]]) { if (s.split(k).length !== 2) throw k; s = s.replace(k, () => v); }
fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(out + '/index.html', s); fs.writeFileSync(out + '/.nojekyll', ''); console.log('index.html', s.length >> 10, 'KB');
