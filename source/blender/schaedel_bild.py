"""Bilder vom Schaedel-Standmodell.  blender -b -P schaedel_bild.py -- <mini/schaedel> <name> [name ...]   (vorn, seite, hinten, zerlegt)"""
import bpy, sys, glob, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; D = a[0]
lin = lambda c: (c/255)/12.92 if c/255 <= .04045 else ((c/255+.055)/1.055)**2.4
FARBE = dict(w=((226, 226, 222), .45, .10), b=((104, 129, 151), .42, .1), k=((26, 27, 30), .48, .08))
AUS = dict(w_schaedel=(0, 0, 100), k_gaumen=(16, 0, 68), w_kiefer=(26, 0, 30), b_stift_L=(26, 62, 34), b_stift_R=(26, -62, 34), k_auge_L=(48, 4, 100), k_auge_R=(48, -4, 100), b_ring_L=(66, 5, 100), b_ring_R=(66, -5, 100), k_basis=(0, 0, 52), k_fuss=(0, 0, -34), b_schild=(20, 0, -24),
           b_scheibe_1=(0, 0, -20), w_wirbel_1=(0, 0, -12), b_scheibe_2=(0, 0, -3), w_wirbel_2=(0, 0, 5), b_scheibe_3=(0, 0, 14), w_wirbel_3=(0, 0, 22), b_scheibe_4=(0, 0, 32))
B = dict(vorn=dict(d=(1, .62, .16), res=(2000, 1500), dist=560, ziel=(6, -4, 6)), seite=dict(d=(.08, 1, .06), res=(1500, 2000), dist=610, ziel=(5, 0, 6)), hinten=dict(d=(-1, .7, .22), res=(1500, 2000), dist=610, ziel=(3, 0, 6)), zerlegt=dict(d=(1, .8, .16), res=(1500, 2000), dist=900, ziel=(14, 0, 30), aus=1))
for n in a[1:]:
    c = B[n]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; M = {}
    for k, (rgb, ro, co) in FARBE.items():
        m = bpy.data.materials.new(k); m.use_nodes = True; I = m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*map(lin, rgb), 1); I['Roughness'].default_value = ro; I['Coat Weight'].default_value = co; M[k] = m
    zu = 1e9
    for p in glob.glob(D+'/teile/*.stl'):
        t = os.path.basename(p)[:-4]; bpy.ops.wm.stl_import(filepath=p); o = bpy.context.object; o.data.materials.append(M[t[0]]); bpy.ops.object.shade_auto_smooth(angle=math.radians(35)); o.location = AUS[t] if c.get('aus') else (0, 0, 0); zu = min(zu, min(v.co.z for v in o.data.vertices)+o.location.z)
    d = Vector(c['d']); d.z = 0; d.normalize(); q = Vector((-d.y, d.x, 0)); prof = [(2500, 0), (-500, 0)]+[(-500-900*math.sin(w), 900-900*math.cos(w)) for w in [k*math.pi/48 for k in range(1, 25)]]+[(-1400, 3000)]      # Hohlkehle statt Horizont
    V = [tuple(d*u+q*y+Vector((0, 0, zu+h))) for u, h in prof for y in (-4000, 4000)]; me = bpy.data.meshes.new('b'); me.from_pydata(V, [], [(2*k, 2*k+1, 2*k+3, 2*k+2) for k in range(len(prof)-1)]); [setattr(f, 'use_smooth', True) for f in me.polygons]; o = bpy.data.objects.new('b', me); sc.collection.objects.link(o); m = bpy.data.materials.new('bo'); m.use_nodes = True; I = m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*map(lin, (70, 78, 90)), 1); I['Roughness'].default_value = .6; me.materials.append(m)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*map(lin, (62, 70, 82)), 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    d = Vector(c['d']).normalized(); z = Vector(c['ziel']); q = d.cross(Vector((0, 0, 1))).normalized()
    for ort, W, gr, col in ((z+d*330-q*420+Vector((0, 0, 420)), 3.4e7, 260, (1, .97, .93)), (z+d*300+q*480+Vector((0, 0, 90)), 9e6, 320, (.8, .9, 1)), (z-d*420+q*160+Vector((0, 0, 430)), 3.2e7, 160, (.8, .9, 1))):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = W*.26; l.size = gr; l.color = col; o = bpy.data.objects.new('l', l); o.location = ort; o.rotation_euler = (z-ort).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    cam = bpy.data.cameras.new('c'); cam.lens = 85; cam.clip_end = 20000; o = bpy.data.objects.new('c', cam); o.location = z+d*c['dist']; o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices(); [setattr(g, 'use', True) for g in pr.devices]; sc.cycles.device = 'GPU'
    sc.render.resolution_x, sc.render.resolution_y = c['res']; sc.view_settings.view_transform = 'AgX'; os.makedirs(D+'/bilder', exist_ok=True); sc.render.filepath = f'{D}/bilder/{n}.png'; bpy.ops.render.render(write_still=True); print('BILD', n)
