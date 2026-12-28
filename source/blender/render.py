"""Cycles-Render SK-1. blender -b -P blender/render.py -- build/job_fertig.json"""
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector, Matrix
job = json.load(open(sys.argv[sys.argv.index('--')+1:][0], encoding='utf-8')); Zz = np.load(job['npz'])
lin = lambda c: (c/255)/12.92 if c/255 <= .04045 else ((c/255+.055)/1.055)**2.4
def mat(n, rgb, rough, metal=0, coat=0, emit=0, sss=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; I = b.inputs
    I['Base Color'].default_value = (*map(lin, rgb), 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Coat Weight'].default_value = coat
    if sss: I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.002, .002, .002)
    if emit: I['Emission Color'].default_value = (*map(lin, rgb), 1); I['Emission Strength'].default_value = emit
    return m
def glas(n, rgb):
    """Durchsichtiges PTFE-Roehrchen: halb durchlaessig statt echter Brechung, damit das Seil darin sichtbar bleibt."""
    m = mat(n, rgb, .12, coat=.6); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .30; return m
def mats():
    return dict(knochen=mat('w', (226, 226, 222), .42, coat=.12, sss=.12), schwarz=mat('s', (26, 27, 30), .45, coat=.1), blau=mat('b', (104, 129, 151), .4, coat=.15),
        servo=mat('sv', (17, 18, 20), .55), servo2=mat('sv2', (30, 32, 36), .5), stahl=mat('st', (200, 203, 208), .22, metal=1),
        spule=mat('sp', (104, 129, 151), .38, coat=.15), seil=mat('se', (196, 200, 206), .3, metal=.9), gummi=mat('gu', (84, 110, 134), .5, sss=.1),
        gummisohle=mat('so', (20, 20, 22), .8), augeweiss=mat('aw', (232, 233, 232), .15, coat=1), augering=mat('ar', (120, 190, 235), .3, emit=2.2), linse=mat('li', (6, 8, 12), .05, coat=1),
        rohr=glas('ro', (214, 232, 246)), rot=mat('rt', (196, 44, 30), .4, coat=.2), stecker=mat('sk', (214, 178, 62), .45), strom=mat('kp', (222, 104, 24), .42), daten=mat('kd', (62, 150, 208), .42), boden=mat('bo', job.get('boden', (30, 33, 38)), .45))
def area(loc, tgt, W, size, col=(1, 1, 1)):
    d = bpy.data.lights.new('a', 'AREA'); d.energy = W; d.size = size; d.color = col; o = bpy.data.objects.new('a', d)
    bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
def mesh(name, v, f, m, M=None, smooth=35):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32)*3); me.update(); me.validate()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    if M is not None: o.matrix_world = M
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.shade_smooth() if smooth is None else bpy.ops.object.shade_auto_smooth(angle=math.radians(smooth))
    o.select_set(False); return o
def glatt(P, n=10):
    P = np.array(P, float); Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); o = []
    for i in range(1, len(Q)-2):
        a, b, c, d = Q[i-1:i+3]
        for t in np.arange(n)/n: o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[P[-1]]
alt = None
for sh in job['shots']:
    if sh['pose'] != alt:
        alt = sh['pose']; bpy.ops.wm.read_factory_settings(use_empty=True); MA = mats(); P = job['posen'][alt]
        for t in P['teile']:
            v, f = Zz[f"v{t['i']}"], Zz[f"f{t['i']}"]; M = np.array(t['M']); v = (v@M[:3, :3].T+M[:3, 3])/1000
            if t['s'] < 0: f = f[:, ::-1]
            mesh(f"{t['frame']}_{t['i']}", v, f, MA[t['mat']])
        nach = {}
        for c in P['seile']: nach.setdefault((c['mat'], c['r'], c.get('glatt', 0)), []).append(c['P'])
        for (mt, r, gl), L in nach.items():
            cu = bpy.data.curves.new('seil', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r/1000; cu.bevel_resolution = 3
            for pts in L:
                if gl: pts = glatt(pts)
                sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
                for q, p in zip(sp.points, pts): q.co = (p[0]/1000, p[1]/1000, p[2]/1000, 1)
            o = bpy.data.objects.new('seil', cu); bpy.context.collection.objects.link(o); cu.materials.append(MA[mt])
        me = bpy.data.meshes.new('boden'); me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('boden', me)
        bpy.context.collection.objects.link(o); me.materials.append(MA['boden']); o.is_shadow_catcher = True
    for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]: bpy.data.objects.remove(o)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception as e: print(e)
    sc.cycles.samples = sh.get('samples', job.get('samples', 48)); sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = sh['res']
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = sh.get('exposure', job.get('exposure', 0))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*job.get('welt', (.045, .052, .062)), 1)
    t = Vector([c/1000 for c in sh['target']]); d = Vector(sh['dir']).normalized(); si = Vector((-d.y, d.x, 0)).normalized(); k = sh.get('light', 1)
    area(t+k*(d*1.1+si*.9+Vector((0, 0, 1))), t, 30*k*k, .8*k, (1, .97, .93)); area(t+k*(d*1.2-si*1.1+Vector((0, 0, .1))), t, 6*k*k, 1.4*k, (.8, .9, 1))
    area(t+k*(-d*1+si*.9+Vector((0, 0, .7))), t, 20*k*k, .5*k, (.72, .86, 1)); area(t+k*(-d*1-si*.9+Vector((0, 0, .5))), t, 14*k*k, .5*k, (.8, .9, 1)); area(t+Vector((0, 0, 1.6*k)), t, 8*k*k, 1*k)
    ca = bpy.data.cameras.new('c'); ca.lens = sh.get('lens', 70); ca.clip_start = .01
    if sh.get('dof'): ca.dof.use_dof = True; ca.dof.focus_distance = sh['dist']; ca.dof.aperture_fstop = sh['dof']
    co = bpy.data.objects.new('c', ca); bpy.context.collection.objects.link(co); co.location = t+d*sh['dist']; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
    sc.render.filepath = os.path.join(job['root'], job['out'], sh['name']+'.png'); bpy.ops.render.render(write_still=True); print('RENDER', sh['name'], flush=True)
