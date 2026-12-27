#!/usr/bin/env python3
"""The moving pictures of the README, filmed from the finished page with a clock that goes step by step: python3 gifs.py ../../../docs/index.html OUT_FOLDER [playing board]
Needs playwright, Chrome and ffmpeg. Copyright (c) 2026 haruka_apps. MIT License."""
import asyncio, os, subprocess, sys
from playwright.async_api import async_playwright
PAGE, OUT = 'file://' + os.path.abspath(sys.argv[1]), sys.argv[2]; WHICH = sys.argv[3:] or ['playing', 'board']; W, H, MS = 720, 540, 80; TMP = os.environ.get('TMPDIR', '/tmp') + '/film'
CLOCK = """(() => { let now = 1000, q = []; const N = () => new Proxy(function () {}, { get: (t, k) => k === 'gain' ? { value: 1, setValueAtTime() {}, linearRampToValueAtTime() {}, setTargetAtTime() {} } : k === 'connect' ? x => x : () => {}, set: () => true });
 performance.now = () => now; window.requestAnimationFrame = f => (q.push(f), q.length); window.film = ms => { now += ms; const r = q; q = []; r.forEach(f => f(now)); };
 window.AudioContext = class { get currentTime() { return now / 1000; } get state() { return 'running'; } get outputLatency() { return 0; } get destination() { return {}; } createGain() { return N(); } createBufferSource() { return N(); } createBuffer() { return { copyToChannel() {} }; } resume() {} };
 const I = window.setInterval; window.setInterval = (f, t) => t === 60 ? (window.beats = window.beats || []).push(f) : I(f, t); window.beat = () => (window.beats || []).forEach(f => f()); })();"""
async def film(g, name, steps):
    d = f'{TMP}/{name}'; subprocess.run(['rm', '-rf', d]); os.makedirs(d); n = 0
    for js, ms in steps:
        if js: await g.evaluate(js)
        for _ in range(round(ms / MS)):
            await g.evaluate(f'beat(); film({MS / 2}); film({MS / 2})'); u = await g.evaluate("(signature.draw(), document.querySelector('#gl').toDataURL('image/jpeg', .95))"); open(f'{d}/{n:04d}.jpg', 'wb').write(__import__('base64').b64decode(u.split(',')[1])); n += 1
    f = f'fps={1000 / MS}'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(1000 / MS), '-i', f'{d}/%04d.jpg', '-filter_complex', f'split[a][b];[a]palettegen=max_colors=112:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle', f'{OUT}/{name}.gif'], check=True); print(name, n, 'pictures', os.path.getsize(f'{OUT}/{name}.gif') // 1024, 'KB')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); g = await b.new_page(viewport=dict(width=W, height=900)); await g.add_init_script(CLOCK)
        await g.goto(PAGE); await g.add_style_tag(content=f'#stage{{height:{H}px!important}}h1,#lang{{display:none!important}}'); 
        while not await g.evaluate('!!window.signature'): await asyncio.sleep(.2)
        await g.evaluate("window.dispatchEvent(new Event('resize')); film(40); film(40)")
        key = lambda c, ms=400: (f"signature.press('{c}')", ms); cam = lambda p, t: f"signature.cam.position.set({p}); signature.orbit.target.set({t})"
        if 'playing' in WHICH: await film(g, 'playing', [(cam('-1.45,2.35,3.05', '0,.6,.02'), 640), *[key(c) for c in 'HARUK'], key('A', 720), ("signature.press('!')", 640), ("signature.look('paper')", 7600), ("signature.press('!'); signature.look('all')", 800)])
        if 'board' in WHICH: await film(g, 'board', [("signature.press('B') || 1; signature.set('HARUKA'); signature.look('board'); signature.at(2); for (let i = 0; i < 60; i++) film(50)", 900), ("signature.look('apart')", 2300), ("signature.look('all')", 2100), (None, 1300)])
        await b.close()
asyncio.run(main())
