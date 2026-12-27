#!/usr/bin/env python3
"""Uses the finished page like a person: python3 test_page.py ../../docs/index.html [folder for pictures]     (needs playwright and Chrome)
Copyright (c) 2026 haruka_apps. MIT License."""
import asyncio, os, struct, sys
from playwright.async_api import async_playwright
PAGE = 'file://' + os.path.abspath(sys.argv[1]); PIC = sys.argv[2] if len(sys.argv) > 2 else None
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        bad = []
        def ok(what, c): print('OK ' if c else 'NG ', what); (None if c else bad.append(what))
        for size, phone in (((1100, 900), False), ((390, 844), True)):
            c = await b.new_context(viewport=dict(width=size[0], height=size[1]), is_mobile=phone, has_touch=phone, device_scale_factor=2 if phone else 1, accept_downloads=True); g = await c.new_page(); err = []; ask = []
            g.on('pageerror', lambda e: err.append(str(e))); g.on('request', lambda r: ask.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
            st = lambda: g.evaluate('signature.state()'); pic = lambda n: g.screenshot(path=f"{PIC}/{'phone' if phone else 'desk'}_{n}.png") if PIC else asyncio.sleep(0)
            async def until(js, s=12):
                try: await g.wait_for_function(js, timeout=s * 1000); return True
                except Exception: return False
            await g.goto(PAGE); await g.wait_for_function('window.signature'); await g.wait_for_timeout(700); print('----', size); await pic('first')
            ok('begins in English', await g.evaluate('document.documentElement.lang') == 'en' and 'Push the lever' in await g.inner_text('#go')); ok('nothing is wider than the page', await g.evaluate('document.documentElement.scrollWidth') <= size[0])
            ok('the lever does nothing without a name', await g.is_disabled('#go'))
            await g.click('#name'); await g.keyboard.type('haruka_app', delay=30); ok('typed in the field: ' + (await st())['name'], (await st())['name'] == 'HARUKA_APP'); await g.keyboard.press('Backspace'); ok('back takes one letter', (await st())['name'] == 'HARUKA_AP')
            await g.keyboard.press('Enter'); ok('Enter plays', (await st())['state'] == 1); ok('notes are printed one after another', await until('signature.state().note >= 3')); await pic('plays'); ok('the letter that sounds is marked', await g.evaluate("document.querySelectorAll('#letters .on').length") == 1)
            await g.click('#go'); await g.wait_for_timeout(200); ok('the button stops it', (await st())['state'] == 2)
            await g.evaluate("signature.press('B')"); ok('the next letter starts a new sheet', (await st())['name'] == 'B' and await g.input_value('#name') == 'B')
            await g.evaluate("signature.set('')"); await g.evaluate("signature.look('all')"); await g.wait_for_timeout(2600)
            # the keys of the machine itself
            at = lambda n: g.evaluate("""n => { const s = signature, o = s.O[n].g; s.cam.updateMatrixWorld(); const v = o.children[0].geometry.boundingSphere || (o.children[0].geometry.computeBoundingSphere(), o.children[0].geometry.boundingSphere); const p = v.center.clone().applyMatrix4(o.matrixWorld).project(s.cam), r = document.querySelector('#gl').getBoundingClientRect(); return [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height]; }""", n)
            for k in ('keyB', 'keyA', 'keyC', 'keyH'): x, y = await at(k); await (g.touchscreen.tap(x, y) if phone else g.mouse.click(x, y)); await g.wait_for_timeout(120)
            ok('the keys on the picture type: ' + (await st())['name'], (await st())['name'] == 'BACH'); x, y = await at('paddle'); await (g.touchscreen.tap(x, y) if phone else g.mouse.click(x, y)); await g.wait_for_timeout(300); ok('the lever on the picture plays', (await st())['state'] == 1); await g.evaluate("signature.press('!')")
            if not phone:
                await g.evaluate("document.activeElement.blur(); signature.set('')"); await g.keyboard.type('bo', delay=30); ok('the keyboard types without the field', (await st())['name'] == 'BO'); await g.evaluate("document.querySelector('#speed').value = 1; document.querySelector('#speed').dispatchEvent(new Event('input'))"); ok('speed 1.60', await g.inner_text('#speedv') == '1.60')
                await g.keyboard.press('Enter'); ok('a whole tune ends by itself', await until('signature.state().state === 2', 40)); await g.evaluate("document.querySelector('#speed').value = .5; document.querySelector('#speed').dispatchEvent(new Event('input'))")
                async with g.expect_download() as d: await g.click('#save')
                f = await (await d.value).path(); w = open(f, 'rb').read(); n = struct.unpack('<I', w[40:44])[0]; pk = max(abs(v) for v in struct.unpack(f'<{n // 2}h', w[44:44 + n])) / 32767; ok(f'WAV: {n / 64000:.1f} s, peak {pk:.2f}', 20 < n / 64000 < 40 and .4 < pk < .9)
            for v in ('paper', 'wires', 'back', 'apart', 'board'): await g.click(f'[data-v={v}]'); await g.wait_for_timeout(3200); await pic(v)
            ok('57 pieces lie in one board', await g.evaluate("signature.state().stage") == 2); await g.click('[data-v=all]'); ok('and are a machine again', await until('signature.state().stage === 0'))
            await g.click('#lang'); ok('Japanese', 'レバー' in await g.inner_text('#go')); await pic('ja'); ok('nothing is wider than the page in Japanese', await g.evaluate('document.documentElement.scrollWidth') <= size[0]); await g.click('#lang')
            await g.goto(PAGE + '#n=ADA%20LOVELACE'); await g.reload(); await g.wait_for_function('window.signature'); ok('a link with a name', (await st())['name'] == 'ADA LOVELACE' and await g.input_value('#name') == 'ADA LOVELACE')
            ok('no errors ' + ' '.join(err), not err); ok('asks no server', not ask); await c.close()
        await b.close(); print('NG', len(bad)); sys.exit(bool(bad))
asyncio.run(main())
