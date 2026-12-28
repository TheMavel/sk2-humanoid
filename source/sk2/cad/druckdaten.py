"""Druckteile aus dem Modell ziehen.  [KOERPER=<ordner>] python -X utf8 druckdaten.py [schreiben]
Je Bauteil und Glied: alle gedruckten Netze vereinigt (Kabelhalter kommen an den Knochen, den sie beruehren), in Einzelstuecke zerlegt, geprueft (dicht, Groesse, passt auf 256er-Bett), flach gelegt.
Ausgabe: build/druckliste.json, mit 'schreiben' auch druck/stl/*.stl"""
import os, sys, json, re, numpy as np, manifold3d as m3
HIER = os.path.dirname(os.path.abspath(__file__)); SK2 = os.environ.get('KOERPER') or os.path.dirname(HIER); MINI = bool(os.environ.get('KOERPER')); BETT = 254.
MOD = json.load(open(SK2+'/build/modell.json', encoding='utf8')); TE = json.load(open(SK2+'/build/teile.json', encoding='utf8'))['teile']; Z = np.load(SK2+'/build/modell.npz')
DRUCKMAT = {'knochen': 'weiss', 'blau': 'blau', 'schwarz': 'schwarz', 'gummisohle': 'TPU'}
def mani(i):
    M = m3.Manifold(m3.Mesh(np.asarray(Z[f'v{i}'], np.float32), np.asarray(Z[f'f{i}'], np.uint32)))
    if M.status() != m3.Error.NoError or M.is_empty():
        me = m3.Mesh(np.asarray(Z[f'v{i}'], np.float32), np.asarray(Z[f'f{i}'], np.uint32)); me.merge(); M = m3.Manifold(me)
    return M
def ascii_(s):
    for a, b in {'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss', 'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue'}.items(): s = s.replace(a, b)
    return re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
EN = {'Becken': 'pelvis', 'Taillengelenk': 'waist_joint', 'Seilscheibe Rumpf beugen': 'pulley_trunk_bend', 'Brustkorb': 'ribcage', 'Wirbel 1': 'vertebra_1', 'Wirbel 2': 'vertebra_2', 'Wirbel 3': 'vertebra_3', 'Wirbel 4': 'vertebra_4', 'Rückgrat': 'spine_cover', 'Rippen und Brustbein': 'ribs_sternum',
      'Schulterkopf': 'shoulder_head', 'Schulterkappe': 'shoulder_cap', 'Schultergabel': 'shoulder_fork', 'Achsen und Kappen Schulter': 'shoulder_axle_caps', 'Seilscheibe Schulter vor': 'pulley_shoulder_front', 'Schultergürtel': 'shoulder_girdle', 'Schneckenscheibe Armfeder': 'arm_spring_cam', 'Seilscheibe Schulter seitlich': 'pulley_shoulder_side', 'Schulterjoch': 'shoulder_yoke', 'Schulterkugel': 'shoulder_ball', 'Deltakäfig': 'deltoid_cage',
      'Oberarm': 'upper_arm', 'Seilscheibe Ellbogen': 'pulley_elbow', 'Ellbogenteil': 'elbow_part', 'Unterarm': 'forearm', 'Servoträger': 'servo_carrier', 'Seilscheibe Greifen': 'pulley_grip', 'Hand': 'hand', 'Kraftwippe': 'grip_equalizer', 'Hals': 'neck', 'Achsen und Kappen Hals': 'neck_axle_caps', 'Kopf': 'head', 'Kiefer': 'jaw',
      'Hüftgelenk oben': 'hip_joint_upper', 'Hüftgelenk unten': 'hip_joint_lower', 'Seilscheibe Huefte seitlich': 'pulley_hip_side', 'Hüftkreuz': 'hip_cross', 'Seilscheibe Huefte vor': 'pulley_hip_front', 'Oberschenkel': 'thigh', 'Seilscheibe Knie': 'pulley_knee', 'Seilscheibe Wade': 'pulley_calf', 'Unterschenkel': 'shin', 'Seilanker Fuß': 'foot_rope_anchor', 'Fuß': 'foot', 'Achsen und Kappen Knöchel': 'ankle_axle_caps', 'Sohle': 'sole'}
GL = {'becken': 'pelvis', 'taille': 'waist', 'rumpf': 'trunk', 'hals': 'neck', 'kopf': 'head', 'kiefer': 'jaw', 's1': 's1', 's2': 's2', 'oberarm': 'upperarm', 'elle': 'elbow', 'unterarm': 'forearm', 'hand': 'palm', 'h1': 'h1', 'h2': 'h2', 'oberschenkel': 'thigh', 'unterschenkel': 'shin', 'kreuz': 'ankle', 'fuss': 'foot', 'da': 'thumb_a', 'db': 'thumb_b', 'dc': 'thumb_c'}; FA = {'weiss': '1_white_PETG', 'blau': '2_blue_PETG', 'schwarz': '3_black_PETG', 'TPU': '4_sole_TPU'}
G, halter = {}, []; kaputt = []
for t in MOD['teile']:
    if t['mat'] not in DRUCKMAT or 'edruckt' not in TE.get(t['teil'], {}).get('h', ''): continue
    M = mani(t['i'])
    if M.is_empty(): kaputt.append((t['teil'], t['frame'], str(M.status()))); continue
    if t['teil'] == 'Kabelhalter': halter += [(t['frame'], t['seite'], q) for q in M.decompose()]; continue
    G.setdefault((t['teil'], t['frame'], t['mat'], t['seite']), []).append(M)
ST = []                                                                         # Einzelstuecke
for (n, fr, mat, s), L in G.items():
    for q in m3.Manifold.batch_boolean(L, m3.OpType.Add).decompose():
        if q.volume() > 15: ST.append(dict(teil=n, frame=fr, mat=mat, seite=s, M=q, halter=0))
lose = 0
for fr, s, h in halter:                                                          # Oese an das Stueck, das sie am staerksten beruehrt
    dick = h.minkowski_sum(m3.Manifold.sphere(.15, 8)) if h.num_tri() < 400 else h; best = max(((x, (x['M']^dick).volume()) for x in ST if x['frame'] == fr and (x['seite'] == s or s == 'C' or x['seite'] == 'C')), key=lambda a: a[1], default=(None, 0))
    if best[1] <= 0: lose += 1; continue
    x = best[0]; x['neu'] = x.get('neu', [])+[h]
    if s == 'L' and x['seite'] == 'C': x['neu'].append(h.mirror((0, 1, 0)))
for x in ST:
    if 'neu' in x: x['M'] = m3.Manifold.batch_boolean([x['M'], *x['neu']], m3.OpType.Add); x['halter'] = len(x['neu']); r = x['M'].decompose(); x['M'] = max(r, key=lambda q: q.volume()); lose += len(r)-1
def rotm(z, w=0):
    z = np.array(z, float); z /= np.linalg.norm(z); a = np.array([1, 0, 0]) if abs(z[0]) < .9 else np.array([0, 1, 0]); x = np.cross(a, z); x /= np.linalg.norm(x); y = np.cross(z, x); c, s_ = np.cos(w), np.sin(w); return np.array([c*x-s_*y, s_*x+c*y, z])
def lage(M):
    """Orientierung mit moeglichst viel Auflage und wenig Ueberhang, die auf das Bett passt."""
    me = M.to_mesh(); v = np.asarray(me.vert_properties)[:, :3].astype(float); f = np.asarray(me.tri_verts); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.cross(b-a, c-a); A = np.linalg.norm(n, axis=1)/2; n = n/np.maximum(2*A[:, None], 1e-12); mi = (a+b+c)/3
    K = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; k = np.round(n*8).astype(int); u, inv = np.unique(k, axis=0, return_inverse=True); g = np.bincount(inv.ravel(), A); K += [tuple(-u[i]/8.) for i in np.argsort(-g)[:10] if np.any(u[i])]
    best = None
    for z in K:
        z = np.array(z, float); z /= np.linalg.norm(z); h = v@z; h0 = h.min(); hoch = h.max()-h0
        if hoch > BETT: continue
        aus = n@z; tief = mi@z-h0; auf = A[(aus < -.98) & (tief < .3)].sum(); ueb = A[(aus < -.72) & (tief >= .3)].sum(); R0 = rotm(z); q = v@R0.T; W = np.radians(np.arange(0, 180, 3.)); br = [(np.ptp(q[:, 0]*np.cos(w)-q[:, 1]*np.sin(w)), np.ptp(q[:, 0]*np.sin(w)+q[:, 1]*np.cos(w))) for w in W]; i = int(np.argmin([max(b_) for b_ in br]))
        if max(br[i]) > BETT: continue
        no = ueb-2*auf+.4*hoch*np.sqrt(A.sum())*.1
        if best is None or no < best[0]: best = (no, rotm(z, W[i]), auf, ueb, hoch, max(br[i]), min(br[i]))
    return best
def zyl_(c, r, z0, z1): return m3.Manifold.cylinder(z1-z0, r, r, 32).translate([c[0], c[1], z0])
def teilen(x):
    """Stueck, das nicht auf das Bett passt: ebener Schnitt quer zur Laengsachse, dazu Bohrungen fuer 4-mm-Stahlstifte (je 10 mm tief) in jeder Strebe, die dick genug ist. Alle Stifte parallel, damit sich die Haelften stecken lassen."""
    from scipy.ndimage import distance_transform_edt as edt, label
    M = x['M']; b = M.bounding_box(); L = b[5]-b[2]; best = None
    for z in np.arange(b[5]-248, b[2]+248, 3.) if L < 496 else []:
        o, u = M.split_by_plane((0, 0, 1), float(z))
        if len(o.decompose()) != 1 or len(u.decompose()) != 1: continue
        fl = M.slice(float(z)); bb = fl.bounds(); h = .5; X = np.arange(bb[0]-1, bb[2]+1, h); Y = np.arange(bb[1]-1, bb[3]+1, h)
        from matplotlib.path import Path
        G_ = np.zeros((len(Y), len(X)), int); q = np.stack(np.meshgrid(X, Y), -1).reshape(-1, 2)
        for P in fl.to_polygons(): G_ += Path(np.vstack([P, P[:1]]), closed=True).contains_points(q).reshape(G_.shape)
        D = edt(G_ % 2 == 1)*h; la, k = label(D > 0); st = []
        for i in range(1, k+1):
            Di = np.where(la == i, D, 0)
            for _ in range(3):                                                   # bis zu drei Stifte je Flaeche
                j = np.unravel_index(np.argmax(Di), Di.shape)
                if Di[j] < 3.2: break
                kand = [(X[j[1]], Y[j[0]])]; c = kand[0]; pr = zyl_(c, 3.2, z-10.5, z+10.5)
                if (pr-M).volume() < 6: st.append(c); yy, xx = np.meshgrid(Y, X, indexing='ij'); Di = np.where(np.hypot(xx-c[0], yy-c[1]) < 11, 0, Di)
                else: Di = np.where(np.hypot(*[g-w for g, w in zip(np.meshgrid(X, Y), c)]) < 1.6, 0, Di)
        fla = fl.area(); wert = min(len(st), 8)*200+min(fla, 1500)-.2*max(0, fla-3000)-abs(z-(b[2]+b[5])/2)*.8
        if best is None or wert > best[0]: best = (wert, float(z), st, fla, k)
    if best is None: return [x]
    _, z, st, fla, k = best; loch = m3.Manifold.batch_boolean([zyl_(c, 2.08, z-10.3, z+10.3) for c in st], m3.OpType.Add) if st else m3.Manifold(); o, u = (M-loch).split_by_plane((0, 0, 1), z); print('  geteilt:', x['teil'], 'bei z', round(z, 1), 'Streben', k, 'Stifte', len(st), 'Flaeche mm2', round(fla))
    return [{**x, 'M': o, 'halb': 'oben', 'stifte': len(st)}, {**x, 'M': u, 'halb': 'unten', 'stifte': len(st), 'halter': 0}]
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    ST.sort(key=lambda x: (list(TE).index(x['teil']), x['frame'], x['mat'], -x['M'].volume())); L = []; nr = {}
    for x in ST:
        k = (x['teil'], x['frame'], x['mat']); nr[k] = nr.get(k, 0)+1; x['nr'] = nr[k]
    ST = [y for x in ST for y in (teilen(x) if lage(x['M']) is None else [x])]
    with ThreadPoolExecutor(4) as ex: O = list(ex.map(lambda x: lage(x['M']), ST))
    schreiben = 'schreiben' in sys.argv; ziel = SK2+'/druck/stl'; import shutil; schreiben and shutil.rmtree(ziel, ignore_errors=True); [os.makedirs(f'{ziel}/{f}', exist_ok=True) for f in FA.values()]
    for x, o in zip(ST, O):
        M = x['M']; b = M.bounding_box(); gr = [b[3]-b[0], b[4]-b[1], b[5]-b[2]]; k = (x['teil'], x['frame'], x['mat']); glied = any(q['teil'] == x['teil'] and q['frame'] != x['frame'] for q in ST)
        name = EN[x['teil']]+(('_'+(GL.get(x['frame']) or x['frame'].replace('f', 'finger', 1))) if glied else '')+(f"_{x['nr']}" if nr[k] > 1 else '')+({'oben': '_top_half', 'unten': '_bottom_half'}[x['halb']] if 'halb' in x else ''); dicht = M.status() == m3.Error.NoError
        e = dict(datei=name, ordner=FA[DRUCKMAT[x['mat']]], teil=x['teil'], glied=x['frame'], farbe=DRUCKMAT[x['mat']], seite=x['seite'], stueck=2 if x['seite'] == 'L' else 1, cm3=round(M.volume()/1000, 2), gr=[round(float(q), 1) for q in gr], halter=x['halter'], stifte=x.get('stifte', 0), dicht=bool(dicht), passt=o is not None)
        if o: e.update(auflage=round(float(o[2])), ueberhang=round(float(o[3])), hoehe=round(float(o[4]), 1), breite=[round(float(o[5]), 1), round(float(o[6]), 1)])
        L.append(e)
        if schreiben and o:
            import trimesh
            for s in ((1, -1) if x['seite'] == 'L' else (1,)):
                Q = M if s > 0 else M.mirror((0, 1, 0)); R = o[1] if s > 0 else o[1]@np.diag([1, -1, 1]); R = R if np.linalg.det(R) > 0 else np.diag([-1, 1, 1])@R; me = Q.to_mesh(); v = np.asarray(me.vert_properties)[:, :3].astype(float)@R.T; v -= [(v[:, 0].min()+v[:, 0].max())/2, (v[:, 1].min()+v[:, 1].max())/2, v[:, 2].min()]
                trimesh.Trimesh(v, np.asarray(me.tri_verts), process=False).export(f"{ziel}/{FA[DRUCKMAT[x['mat']]]}/{name}{'' if x['seite'] == 'C' else '_L' if s > 0 else '_R'}.stl")
    json.dump(L, open(SK2+'/build/druckliste.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0); n = sum(e['stueck'] for e in L)
    print(len(L), 'verschiedene Stuecke,', n, 'insgesamt;', round(sum(e['cm3']*e['stueck'] for e in L)*1.27/1000, 2), 'kg; lose Oesen', lose, 'kaputt', kaputt)
    print('passt nicht:', [(e['datei'], e['gr']) for e in L if not e['passt']]); print('nicht dicht:', [e['datei'] for e in L if not e['dicht']]); print('ohne ebene Auflage (<40 mm2):', [e['datei'] for e in L if e['passt'] and e['auflage'] < 40])
