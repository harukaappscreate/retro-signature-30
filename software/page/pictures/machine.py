#!/usr/bin/env python3
"""The machine as a picture, with Blender (pip install bpy): python3 machine.py VIEW OUT.png WIDTH HEIGHT SAMPLES PAPER.ppm
What you see on the boards are the Gerber files (textures from ../make_textures.py, in the folder TEX), the shapes are ../model.json.
Copyright (c) 2026 haruka_apps. MIT License."""
import bpy, json, math, os, sys, cv2, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(HERE + '/../model.json')); TEX = os.environ['TEX']; U = .1; T = J['T']; PW, PH = J['panel']
view, out, w, h, spp, paper = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]; TMP = os.environ.get('TMPDIR', '/tmp')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; mats = {}
def picture(n):     # red: open gold, green: white print, blue: copper under the mask
    i = cv2.imread(f'{TEX}/{n}.webp').astype(np.float32)[:, :, ::-1] / 255; a, s, u = (i[:, :, k:k + 1] for k in range(3)); c = np.array([17, 18, 20], np.float32) + u * np.array([7, 8, 9], np.float32); c += (np.array([232, 186, 104], np.float32) - c) * a; c += (np.array([236, 232, 220], np.float32) - c) * s
    m = np.concatenate([a, .52 - .25 * a + .2 * s, np.clip(u * .6 + a * .6 + s * .35, 0, 1)], 2); cv2.imwrite(f'{TMP}/{n}_c.png', c[:, :, ::-1].astype(np.uint8)); cv2.imwrite(f'{TMP}/{n}_m.png', (m[:, :, ::-1] * 255).astype(np.uint8))
def board(n):
    if n in mats: return mats[n]
    picture(n); m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; im = lambda f, cs: (lambda q: (setattr(q.colorspace_settings, 'name', cs), q)[1])(bpy.data.images.load(f'{TMP}/{f}.png'))
    c = t.nodes.new('ShaderNodeTexImage'); c.image = im(n + '_c', 'sRGB'); r = t.nodes.new('ShaderNodeTexImage'); r.image = im(n + '_m', 'Non-Color'); s = t.nodes.new('ShaderNodeSeparateColor'); L = t.links.new
    L(c.outputs[0], b.inputs['Base Color']); L(r.outputs[0], s.inputs[0]); L(s.outputs[0], b.inputs['Metallic']); L(s.outputs[1], b.inputs['Roughness']); p = t.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value = .25; p.inputs['Distance'].default_value = .004; L(s.outputs[2], p.inputs['Height']); L(p.outputs[0], b.inputs['Normal']); mats[n] = m; return m
def flat(n, col, met=0, rough=.5):
    if n not in mats: m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[(x / 255) ** 2.2 for x in col], 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = rough; mats[n] = m
    return mats[n]
EDGE, BLK, STEEL, SOLD, BRASS, CHIP, TAN = flat('fr4', (112, 98, 62), 0, .7), flat('plastic', (20, 20, 22), 0, .45), flat('steel', (190, 190, 188), 1, .3), flat('solder', (205, 205, 200), 1, .3), flat('brass', (196, 150, 74), 1, .35), flat('chip', (26, 27, 30), 0, .5), flat('tan', (140, 108, 66), 0, .6)
frame = lambda o, a, b: (lambda A, B: (lambda N: Matrix(((A.x, B.x, N.x, o[0] * U), (A.y, B.y, N.y, o[1] * U), (A.z, B.z, N.z, o[2] * U), (0, 0, 0, 1))))(A.cross(B)))(Vector(a), Vector(b))
root = bpy.data.objects.new('root', None); sc.collection.objects.link(root); move = lambda x, y, z: Matrix.Translation((x * U, y * U, z * U))
def plate(rings, M, front, back, edge, z0, t, uv=None):
    cu = bpy.data.curves.new('p', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = t / 2 * U
    for r in rings: s = cu.splines.new('POLY'); s.points.add(len(r) // 2 - 1); s.use_cyclic_u = True; [setattr(s.points[i], 'co', (r[2 * i] * U, r[2 * i + 1] * U, 0, 1)) for i in range(len(r) // 2)]
    ob = bpy.data.objects.new('p', cu); sc.collection.objects.link(ob); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); ob = bpy.data.objects.new('p', me); sc.collection.objects.link(ob); me.materials.clear(); [me.materials.append(m) for m in (front, back, edge)]
    for v in me.vertices: v.co.z += (z0 + t / 2) * U
    l = (me.uv_layers.active or me.uv_layers.new()).data
    for f in me.polygons:
        f.use_smooth = False; f.material_index = 0 if f.normal.z > .5 else 1 if f.normal.z < -.5 else 2
        if uv:
            for i in f.loop_indices: c = me.vertices[me.loops[i].vertex_index].co; l[i].uv = uv(c.x / U, c.y / U)
    ob.matrix_world = M; ob.parent = root; return ob
box = lambda dx, dy, dz, M, m: plate([[-dx / 2, -dy / 2, dx / 2, -dy / 2, dx / 2, dy / 2, -dx / 2, dy / 2]], M, m, m, m, 0, dz)
rod = lambda r, dz, M, m, n=48: plate([[v for k in range(n) for v in (r * math.cos(k * 2 * math.pi / n), r * math.sin(k * 2 * math.pi / n))]], M, m, m, m, 0, dz)
AWAY = lambda n: (-62, 0, 0) if n == 'sideL' else (62, 0, 0) if n == 'sideR' else (-104, 0, 4) if n in ('lever', 'paddle') else (-128 - 11 * int(n[5]), 0, 0) if n.startswith('knobL') else (90 + 11 * int(n[5]), 0, 0) if n.startswith('knobR') else (0, -52, 0) if n == 'apron' else (0, 60, 4) if n == 'back' else (0, -5, 44) if n == 'ruler' else (0, 34, 74) if n == 'paper' else (0, 6, 66) if n.startswith('slat') else (0, -9, 30) if n.startswith('key') else (0, -12, 30) if n == 'space' else (0, -6, 22 + 9 * int(n[6])) if n.startswith('spool') else (0, 0, 0)
apart = view == 'apart'; lift = (lambda n: move(*AWAY(n))) if apart else (lambda n: Matrix()); BASE = {n: lift(n) @ frame(p['o'], p['a'], p['b']) for n, p in J['pieces'].items()}
for n, p in J['pieces'].items():
    a, b, c, d = p['m']; tx, ty = p['t']; f, g = board('f'), board('b'); uv = lambda x, y: ((a * x + b * y + tx) / PW, (c * x + d * y + ty) / PH)
    plate([p['e'], *p['h']], BASE[n], g if p['mir'] else f, f if p['mir'] else g, EDGE, p['z'], T, uv)
D = BASE['deck']; on = lambda u, v, z=0, turn=0: D @ move(u, v, z) @ Matrix.Rotation(turn, 4, 'Z')
for u, v in [(k['u'], k['v']) for k in J['keys']] + J['space']: box(6.2, 6.2, 3.3, on(u, v), BLK); box(5.6, 5.6, .2, on(u, v, 3.3), STEEL); rod(1.6, 6, on(u, v, 3.5), BLK)
for x, y, dx, dy, t in J['pads']: box(dx * .95, dy * .95, .1, on(x, y, 0, math.radians(t)), SOLD)
for k, u, v, dx, dy, z, t in J['parts']: box(dx, dy, z - .1, on(u, v, .1, math.radians(t)), STEEL if k == 'TACT' else TAN if k == 'C' else CHIP)
s = J['s3']; box(25.5, 18, .8, on(*s), CHIP); box(17.6, 15.8, 2.4, on(s[0] - 3.1, s[1], .8), STEEL); box(8.94, 7.3, 3.2, on(*J['usb']), STEEL); box(27, 4.6, 1.9, on(*J['fpc'], .1), BLK)
for u, v in J['pots']: box(9.7, 12, 6.8, on(u, v), CHIP); rod(3.4, 1.2, on(u, v, 6.8), STEEL); rod(2.98, 7, on(u, v, 8), STEEL)
P = BASE['paper']; box(50, 69.2, 2.4, P @ move(0, 58.05, -T - 2.6), BLK); im = cv2.imread(paper); cv2.imwrite(f'{TMP}/screen.png', cv2.resize(im, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC))
m = bpy.data.materials.new('screen'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; c = t.nodes.new('ShaderNodeTexImage'); c.image = bpy.data.images.load(f'{TMP}/screen.png'); t.links.new(c.outputs[0], b.inputs['Base Color']); t.links.new(c.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .28; b.inputs['Roughness'].default_value = .35
plate([[-21.9, -29.1, 21.9, -29.1, 21.9, 29.1, -21.9, 29.1]], P @ move(0, 60.8, -T + .02), m, BLK, BLK, 0, .1, lambda x, y: ((x + 21.6) / 43.2, (y + 28.8) / 57.6))
y, z = J['lever']; SL = BASE['sideL']; box(6.2, 6.2, 3.3, SL @ move(y, z, -T - 3.3), BLK); rod(1.6, 6.2, SL @ move(y, z, -T - 9.5), BLK)
if not apart:
    for y, z, an, tw, n in J['slots']:
        for x, sg in ((74.8, 1), (-74.8, -1)):
            a = math.radians(an); M = frame((x, y, z), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))); two = n == 'deck' and tw == 12 and sg < 0
            for d in (-1.25, 1.25): [box(4.4 if two else tw - .6, 1.1, .6, M @ move(e, d, 0 if sg > 0 else -.6), SOLD) for e in ((-3.4, 3.4) if two else (0,))]
    (a, b), (c, d) = J['bolts']; X = lambda x, y, z: frame((x, y, z), (0, 1, 0), (0, 0, 1)); rod(2.75, 9.8, X(-84.7, a, b), BRASS); rod(2.75, 9.8, X(-84.7, c, d), BRASS); rod(3.2, 3.7, X(-97.6, a, b), STEEL, 6); rod(1.45, 25, X(-98.2, a, b), STEEL); rod(3.2, 3.7, X(81.7, a, b), STEEL, 6); rod(1.45, 14, X(73, a, b), STEEL)
rod(14, 5.2, on(*J['speaker'], -T - 5.4), BLK)
# the room
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; g = wd.node_tree.nodes['Background']; g.inputs[0].default_value = (.95, .90, .82, 1); g.inputs[1].default_value = .8; me = bpy.data.meshes.new('floor'); me.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('floor', me); sc.collection.objects.link(o); me.materials.append(flat('table', (238, 226, 204), 0, .65))
for loc, to, size, power, col in (((-26, -14, 36), (0, 6, 4), 16, 5200, (1, .95, .88)), ((30, -20, 22), (0, 6, 5), 12, 1500, (.92, .96, 1)), ((4, 34, 30), (0, 8, 6), 14, 2600, (1, .97, .92)), ((0, -40, 10), (0, 0, 5), 14, 500, (1, 1, 1))): l = bpy.data.lights.new('a', 'AREA'); l.size, l.energy, l.color = size, power, col; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
loc, to, lens = dict(main=((-215, -318, 232), (-1, 60, 62), 57), apart=((-350, -500, 392), (-22, 58, 74), 47), fan=((-10, -92, 212), (0, 71, 32), 58), back=((210, 400, 200), (0, 70, 55), 56))[view]; root.matrix_world = Matrix.Translation((0, 0, 2.4 if apart else 0)); c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); o.location = [v * U for v in loc]; o.rotation_euler = (Vector([v * U for v in to]) - o.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o
r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 6; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .3; r.image_settings.file_format = 'PNG'; r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
