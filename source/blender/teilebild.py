"""Alle Druckteile flach ausgelegt.  blender -b -P teilebild.py -- job.json
job: {"stl":[[datei, farbe], ...], "ziel":png, "res":[b,h], "breite":mm, "luecke":mm, "blick":[x,y,z], "lens":60}"""
import bpy, sys, json, math, os, struct
import numpy as np
from mathutils import Vector
J = json.load(open(sys.argv[sys.argv.index('--')+1], encoding='utf8')); q = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render.py'), encoding='utf8').read(); job = {}; exec(q[q.index('lin = lambda'):q.index('alt = None')])
def stl(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[80:84])[0]; a = np.frombuffer(b, np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), n, 84)['v'].reshape(-1, 3); v, i = np.unique(a, axis=0, return_inverse=True); return v.astype(float), i.reshape(-1, 3)
bpy.ops.wm.read_factory_settings(use_empty=True); MA = mats(); MA['rottpu'] = mat('rt2', (176, 16, 22), .28, coat=.5); FA = dict(weiss='knochen', blau='blau', schwarz='schwarz', TPU='gummisohle', rot='rottpu')
T = []
for p, f in J['stl']:
    v, i = stl(p); v[:, :2] -= (v[:, :2].min(0)+v[:, :2].max(0))/2; e = np.ptp(v, axis=0)
    if e[1] > e[0]: v = v[:, [1, 0, 2]]*[1, -1, 1]; e = e[[1, 0, 2]]
    T.append((e, v, i, f))
T.sort(key=lambda t: (J.get('ordnung', ['weiss', 'rot', 'blau', 'schwarz', 'TPU']).index(t[3]), -t[0][1])); g = J.get('luecke', 8); W = J['breite']; x = y = 0; zh = 0; lag = []; zeilen = [[]]
for k, (e, v, i, f) in enumerate(T):
    if x+e[0] > W: y += zh+g; x = zh = 0; zeilen.append([])
    lag.append([x+e[0]/2, y+e[1]/2]); zeilen[-1].append((k, e[0])); x += e[0]+g; zh = max(zh, e[1])
H = y+zh
for z in zeilen:                                                                 # Zeilen auf volle Breite ziehen
    fr = W-sum(e for _, e in z); n = len(z); lu = min(fr/max(1, n-1), 40) if n > 1 else 0; x = (W-sum(e for _, e in z)-lu*(n-1))/2
    for k, e in z: lag[k][0] = x+e/2; x += e+lu
for k, ((e, v, i, f), (a, b)) in enumerate(zip(T, lag)): mesh(f't{k}', (v+[a-W/2, -(b-H/2), 0])/1000, i, MA[FA[f]])
bo = bpy.data.meshes.new('b'); bo.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('b', bo); bpy.context.collection.objects.link(o); bo.materials.append(mat('bo2', tuple(J.get('boden', (44, 50, 58))), .7))
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices(); [setattr(d, 'use', d.type != 'CPU') for d in pr.devices]; sc.cycles.device = 'GPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = J['res']; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = J.get('exposure', 0)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.045, .052, .062, 1); d = Vector(J.get('blick', (0, -.55, 1))).normalized(); k = max(W, H)/1000*.75
area(Vector((-.9, .6, 1.3))*k, (0, 0, 0), 60*k*k, .7*k, (1, .97, .93)); area(Vector((1.1, -.3, 1.0))*k, (0, 0, 0), 22*k*k, 1.2*k, (.8, .9, 1)); area(Vector((0, 1.3, .6))*k, (0, 0, 0), 24*k*k, .8*k, (.72, .86, 1))
ca = bpy.data.cameras.new('c'); ca.lens = J.get('lens', 70); ca.clip_start = .01; co = bpy.data.objects.new('c', ca); bpy.context.collection.objects.link(co); sc.camera = co; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); r = J['res'][0]/J['res'][1]; fb = 36/ca.lens; fh = fb/r; di = max(W/1000/fb, H/1000*abs(d.z)/fh)*J.get('rand', 1.12)+H/2000*abs(d.y); co.location = d*di
sc.render.filepath = J['ziel']; bpy.ops.render.render(write_still=True); print('RENDER', J['ziel'], 'Feld', round(W), 'x', round(H))
