"""Film aus film_daten.py: blender -b -P film.py -- film_x.npz ziel_ordner '{"dir":[1,.8,.2],"dist":2.4,"lens":60,"res":[1920,1080],"dreh":360,"folgen":1,"nur":[0,40]}'
Bilder als JPG in ziel_ordner, danach ffmpeg."""
import bpy, sys, json, math, os, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
A = sys.argv[sys.argv.index('--')+1:]; D = np.load(A[0]); me_ = json.loads(str(D['meta'])); ZIEL = A[1]; C = dict(dir=[1, .8, .2], dist=2.4, lens=60, res=[1920, 1080], dreh=0, folgen=1, samples=16, licht=None); C.update(json.loads(A[2]) if len(A) > 2 else {}); os.makedirs(ZIEL, exist_ok=True)
quelle = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render.py'), encoding='utf8').read(); i, j = quelle.index('lin = lambda'), quelle.index('alt = None'); job = {}; exec(quelle[i:j])      # Materialien und Helfer aus render.py
bpy.ops.wm.read_factory_settings(use_empty=True); MA = mats(); MA['hell'] = mat('he', (120, 128, 138), .6); Z = np.load(me_['npz']); M = D['M'].astype(float); M[:, :, :3, 3] /= 1000; H = me_['hoehe']; obj = []; netz = {}
for k, t in enumerate(me_['teile']):
    v, f = Z[f"v{t['i']}"].astype(float)/1000, Z[f"f{t['i']}"]
    if t['s'] < 0: v = v*[1, -1, 1]; f = f[:, ::-1]
    obj.append(mesh(f'T{k}', v, f, MA[t['mat']]))
kur = []
for k, s in enumerate(me_['seile']):
    if f'L{k}' not in D: continue
    P = D[f'L{k}'].astype(float)/1000; cu = bpy.data.curves.new(f'S{k}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = s['r']/1000; cu.bevel_resolution = 2; g = s['glatt']; pts = np.array(glatt(P[0])) if g else P[0]
    sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1); o = bpy.data.objects.new(f'S{k}', cu); bpy.context.collection.objects.link(o); cu.materials.append(MA[s['mat']]); kur.append((sp, P, g, cu))
def quader(x0, x1, y0, y1, z0, z1, m, r=.004): bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = bpy.context.object; o.scale = (x1-x0, y1-y0, z1-z0); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); b = o.modifiers.new('b', 'BEVEL'); b.width = r; b.segments = 2; o.data.materials.append(MA[m]); return o
for r in me_['req']: quader(*r)
ding = me_['ding']; do = None
if ding and ding['art'] == 'kiste': a, b, c = (x*me_['lam'] for x in ding['gr']); do = quader(-a/2, a/2, -b/2, b/2, -c/2, c/2, 'blau', .006)
if ding and ding['art'] == 'ball': bpy.ops.mesh.primitive_uv_sphere_add(radius=ding['r'], segments=48, ring_count=24); do = bpy.context.object; bpy.ops.object.shade_smooth(); do.data.materials.append(MA['blau'])
bo = bpy.data.meshes.new('boden'); bo.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('boden', bo); bpy.context.collection.objects.link(o); mb = mat('bo2', (38, 43, 50), .75); bo.materials.append(mb)
nt = mb.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0; br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = .004; br.inputs['Brick Width'].default_value = .5; br.inputs['Row Height'].default_value = .5; c1 = (*map(lin, (40, 46, 54)), 1); br.inputs['Color1'].default_value = c1; br.inputs['Color2'].default_value = c1; br.inputs['Mortar'].default_value = (*map(lin, (78, 90, 102)), 1); nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(br.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
cd = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = H*C['dist']*1.05; mr.inputs['From Max'].default_value = H*C['dist']*2.6; em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (.045, .052, .062, 1); mx = nt.nodes.new('ShaderNodeMixShader'); aus = nt.nodes['Material Output']
nt.links.new(cd.outputs['View Distance'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], mx.inputs['Fac']); nt.links.new(nt.nodes['Principled BSDF'].outputs['BSDF'], mx.inputs[1]); nt.links.new(em.outputs['Emission'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], aus.inputs['Surface'])      # Boden verlaeuft in den Hintergrund, kein harter Horizont      # Raster, damit man das Vorankommen sieht
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices(); [setattr(d, 'use', d.type != 'CPU') for d in pr.devices]; sc.cycles.device = 'GPU'; sc.cycles.samples = C['samples']; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPTIX'; sc.render.use_persistent_data = True; sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = C['res']; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.045, .052, .062, 1)
bk = next(k for k, t in enumerate(me_['teile'])); wurz = M[:, bk, :3, 3]; ziel0 = np.array([wurz[0, 0], 0, H*C.get('blickhoehe', .52)]); k = (C['licht'] or 1.25)*H; piv = bpy.data.objects.new('piv', None); bpy.context.collection.objects.link(piv); piv.location = ziel0
d = Vector(C['dir']).normalized(); si = Vector((-d.y, d.x, 0)).normalized(); t = Vector((0, 0, 0)); vor = set(bpy.data.objects)
area(t+k*(d*1.1+si*.9+Vector((0, 0, 1))), t, 34*k*k, .8*k, (1, .97, .93)); area(t+k*(d*1.2-si*1.1+Vector((0, 0, .1))), t, 9*k*k, 1.4*k, (.8, .9, 1)); area(t+k*(-d*1+si*.9+Vector((0, 0, .7))), t, 22*k*k, .5*k, (.72, .86, 1)); area(t+k*(-d*1-si*.9+Vector((0, 0, .5))), t, 16*k*k, .5*k, (.8, .9, 1)); area(t+Vector((0, 0, 1.6*k)), t, 9*k*k, 1*k)
ca = bpy.data.cameras.new('c'); ca.lens = C['lens']; ca.clip_start = .01; co = bpy.data.objects.new('c', ca); bpy.context.collection.objects.link(co); co.location = d*C['dist']*H; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
for o in set(bpy.data.objects)-vor: o.parent = piv
N = me_['bilder']; a, b = C.get('nur', [0, N]); b = min(b, N); t0 = time.time(); schritt = C.get('schritt', 1)
gl = lambda x: np.convolve(np.pad(x, 15, mode='edge'), np.ones(31)/31, 'valid') if len(x) > 1 else x
fx, fy, fz = gl(wurz[:, 0]), gl(wurz[:, 1]), gl(wurz[:, 2]-wurz[0, 2])
for q in range(a, b, schritt):
    z = min(q, me_['n']-1)
    if q == a or me_['n'] > 1:
        for o, m in zip(obj, M[z]): o.matrix_world = Matrix(m.tolist())
        for sp, P, g, cu in kur: pts = np.array(glatt(P[z])) if g else P[z]; sp.points.foreach_set('co', np.c_[pts, np.ones(len(pts))].astype(np.float32).ravel()); cu.update_tag()
        if do: do.location = ding['P'][z]
    piv.location = (ziel0[0]+(fx[z]-wurz[0, 0])*C['folgen'], fy[z]*C['folgen'], ziel0[2]+fz[z]*C['folgen']); piv.rotation_euler = (0, 0, math.radians(C['dreh']*q/N))
    sc.render.filepath = os.path.join(ZIEL, f'{q:05d}.jpg'); bpy.ops.render.render(write_still=True)
print('FILM', os.path.basename(ZIEL), b-a, 'Bilder', round((time.time()-t0)/max(1, (b-a)//schritt), 2), 's je Bild', flush=True)
