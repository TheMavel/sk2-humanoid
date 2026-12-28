"""Druckdatei fuer den Schaedel: Teile drehen, auf drei Platten (weiss, blau, schwarz) legen, mit der Bambu-CLI slicen (Pruefung) und als ein Projekt ausgeben.
python -X utf8 schaedel_druck.py -> mini/schaedel/druck/{stl/<farbe>/*.stl, SK2-Mini_Skull.3mf}, mini/schaedel/platten.json"""
import os, sys, json, shutil, subprocess, numpy as np, trimesh
from schaedel import TEILE, NEIG, MINI, KW
import platten as pl; BP = pl.BP; D = MINI.replace('\\', '/')+'/schaedel'
R = lambda M, *w: [M := M.rotate(list(map(float, q))) for q in w][-1]
LAGE = dict(w_schaedel=[(0, -5.71, 0), (0, 0, -90)], w_kiefer=[(0, KW, 0), (0, 0, -90)], k_gaumen=[(0, 0, -90)], k_basis=[(0, 0, -90)], k_fuss=[(0, 0, -90)], b_schild=[(0, -NEIG, 0), (0, 0, -90)], b_stift_L=[(-90, 0, 0)], b_stift_R=[(90, 0, 0)],
            k_auge_L=[(0, -90, 0)], k_auge_R=[(0, -90, 0)], b_ring_L=[(0, -90, 0)], b_ring_R=[(0, -90, 0)])
EN = dict(w_schaedel='skull', w_kiefer='jaw', k_gaumen='teeth', k_basis='skull_base', k_fuss='stand', b_schild='name_plate', b_stift_L='jaw_pin_L', b_stift_R='jaw_pin_R', k_auge_L='eye_L', k_auge_R='eye_R', b_ring_L='eye_ring_1', b_ring_R='eye_ring_2')
FARBE = dict(w=('white', 2, 12.), b=('blue', 3, 6.), k=('black', 1, 8.)); shutil.rmtree(D+'/druck/stl', ignore_errors=True); W = D+'/slice'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True); T = {k: [] for k in FARBE}; print('Kiefer gedreht um', KW)
def sauber(t, e):
    """Plattgedrueckte Dreiecke entfernen, bis die STL auch nach dem Runden auf float32 dicht ist (sonst meldet der Slicer offene Kanten)."""
    import io, manifold3d as m3; G = m3.Manifold(m3.Mesh(np.float32(t.vertices), np.uint32(t.faces)))
    for tol in (0, .002, .004, .008, .015):
        if tol: q = G.simplify(tol).to_mesh(); t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)
        p = trimesh.load(io.BytesIO(t.export(file_type='stl')), file_type='stl'); p.merge_vertices()
        if p.is_watertight and p.body_count == 1: return t
    raise SystemExit(f'nicht dicht: {e}')
for n, M in TEILE.items():
    M = R(M, *LAGE.get(n, [(0, 0, -90)])); b = M.bounding_box(); M = M.translate([-(b[0]+b[3])/2, -(b[1]+b[4])/2, -b[2]]); q = M.to_mesh(); t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)
    e = EN.get(n, n.replace('w_wirbel', 'vertebra').replace('b_scheibe', 'disc')); o = f'{D}/druck/stl/{FARBE[n[0]][0]}'; os.makedirs(o, exist_ok=True); t = sauber(t, e); t.export(f'{o}/{e}.stl'); shutil.copy(f'{o}/{e}.stl', W); T[n[0]].append((e+'.stl', [float(x) for x in t.extents]))
    auf = t.area_faces[(t.face_normals[:, 2] < -.999) & (t.triangles_center[:, 2] < .05)].sum(); steil = t.area_faces[(t.face_normals[:, 2] < -.75) & (t.triangles_center[:, 2] > .3)].sum(); print(f'{e:12s} {t.extents.round(1)}  Auflage {auf:7.0f} mm2  flache Ueberhaenge {steil:6.0f} mm2')
pr = json.load(open(os.path.join(BP.PROF, 'process020_baum.json'), encoding='utf8')); pr.update(wall_loops='3', sparse_infill_density='12%', sparse_infill_pattern='gyroid', support_threshold_angle='30', brim_type='auto_brim', seam_position='back'); json.dump(pr, open(W+'/proc.json', 'w')); PL = []
for k, (fn, fi, G) in FARBE.items():
    for q in pl.packen(T[k], G): PL.append(dict(plate_name=fn, need_arrange=False, objects=[dict(path=n, count=1, subtype='normal_part', filaments=[fi], assemble_index=[0], pos_x=[round(x+8, 2)], pos_y=[round(y+8, 2)], pos_z=[0]) for n, x, y in q['t']]))
json.dump(dict(plates=PL), open(W+'/liste.json', 'w'), indent=1)
cmd = [BP.BAMBU, '--load-assemble-list', 'liste.json', '--load-settings', os.path.join(BP.PROF, 'machine.json')+';proc.json', '--load-filaments', ';'.join(os.path.join(BP.PROF, x) for x in ('f_black.json', 'f_white.json', 'f_blue.json')), '--curr-bed-type', 'Textured PEI Plate', '--slice', '0', '--outputdir', W, '--export-3mf', 'gesliced.3mf']
rc = subprocess.call(cmd, cwd=W, stdout=open(W+'/log.txt', 'w'), stderr=subprocess.STDOUT); r = json.load(open(W+'/result.json')); print('Slicer', rc, r.get('error_string')); aus = []
for q, s in zip(PL, r.get('sliced_plates', [])): aus.append(dict(farbe=q['plate_name'], teile=[o['path'][:-4] for o in q['objects']], h=round(s['total_predication']/3600, 2), g=round(sum(f['total_used_g'] for f in s.get('filaments', []))), warn=(s.get('warning_message') or '').strip())); print(' ', aus[-1])
json.dump(aus, open(D+'/platten.json', 'w', encoding='utf8'), indent=1); print('zusammen', round(sum(a['h'] for a in aus), 1), 'h', sum(a['g'] for a in aus), 'g')
subprocess.call([c for i, c in enumerate(cmd) if c != '--slice' and cmd[i-1] != '--slice'][:-1]+['projekt.3mf'], cwd=W, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT); shutil.copy(W+'/projekt.3mf', D+'/druck/SK2-Mini_Skull.3mf'); print('Projekt', round(os.path.getsize(D+'/druck/SK2-Mini_Skull.3mf')/1e6, 1), 'MB')
