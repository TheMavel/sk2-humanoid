"""Druckplatten des Kleinen fuer den P2S packen und mit der Bambu-CLI slicen.  [SLICE=<sk2>] python -X utf8 platten.py  -> druck/SK2-Mini_<farbe>.3mf, build/platten.json
Einstellungen: 0,2 mm, 100 % Fuellung (so ist die Festigkeit gerechnet), Baumstuetzen, Raender automatisch. Nur PETG; die Sohlen (TPU) stehen als STL daneben."""
import os, sys, json, glob, shutil, subprocess, struct, numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); MINI = (os.environ.get('SLICE') or os.path.dirname(HIER)).replace('\\', '/'); NAME = 'SK2' if MINI.endswith('sk2') else 'SK2-Mini'; import bambu as BP
B = 240; FIL = {'1_white_PETG': (2, 'white'), '2_blue_PETG': (3, 'blue'), '3_black_PETG': (1, 'black')}
def masz(p): b = open(p, 'rb').read(); n = struct.unpack('<I', b[80:84])[0]; v = np.frombuffer(b, np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), n, 84)['v'].reshape(-1, 3); return np.ptp(v, axis=0)
def packen(T, G):
    """Regale: groesste Tiefe zuerst, hohe Teile unter sich."""
    P = []
    for n, e in sorted(T, key=lambda t: (-int(t[1][2] > 90), -float(t[1][1]))):
        for q in P:
            for r in q['r']:
                if e[1] <= r['h'] and r['x']+e[0] <= B: q['t'].append((n, r['x']+e[0]/2, r['y']+e[1]/2)); r['x'] += e[0]+G; break
            else:
                y = q['r'][-1]['y']+q['r'][-1]['h']+G
                if y+e[1] > B: continue
                q['r'].append(dict(x=e[0]+G, y=y, h=e[1])); q['t'].append((n, e[0]/2, y+e[1]/2))
            break
        else: P.append(dict(t=[(n, e[0]/2, e[1]/2)], r=[dict(x=e[0]+G, y=0, h=e[1])]))
    E = dict(T)
    for q in P:                                                                # Platte mittig aufs Bett (grosse Einzelteile sind breiter als B)
        for i in (1, 2): d = B/2-(min(t[i]-E[t[0]][i-1]/2 for t in q['t'])+max(t[i]+E[t[0]][i-1]/2 for t in q['t']))/2; q['t'] = [tuple(x+d if k == i else x for k, x in enumerate(t)) for t in q['t']]
    return P
if __name__ == '__main__':
    pr = json.load(open(os.path.join(BP.PROF, 'process020_baum.json'), encoding='utf8')); pr.update(wall_loops='4', sparse_infill_density='100%', sparse_infill_pattern='zig-zag', support_threshold_angle='30', brim_type='auto_brim'); aus = []
    was = sys.argv[1:] or list(FIL)
    def lauf(f):
        fi, fn = FIL[f]; W = f'{MINI}/build/slice_{fn}'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True); T = []
        for p in glob.glob(f'{MINI}/druck/stl/{f}/*.stl'): shutil.copy(p, W); T.append((os.path.basename(p), masz(p)))
        for G in ((28 if NAME == 'SK2' else 16,) if fn == 'white' else (8,)):                                                             # feste Plaetze: die automatische Anordnung der CLI bricht ab
            P = packen([(n, [float(x) for x in e]) for n, e in T], G); json.dump(pr, open(W+'/proc.json', 'w')); name = f'{NAME}_{fn}_PETG.3mf'
            PL = [dict(plate_name=f'{fn} {k+1}', need_arrange=False, objects=[dict(path=n, count=1, subtype='normal_part', filaments=[fi], assemble_index=[0], pos_x=[round(x+(256-B)/2, 2)], pos_y=[round(y+(256-B)/2, 2)], pos_z=[0]) for n, x, y in q['t']]) for k, q in enumerate(P)]; json.dump(dict(plates=PL), open(W+'/liste.json', 'w'), indent=1)
            cmd = [BP.BAMBU, '--load-assemble-list', 'liste.json', '--load-settings', os.path.join(BP.PROF, 'machine.json')+';proc.json', '--load-filaments', ';'.join(os.path.join(BP.PROF, x) for x in ('f_black.json', 'f_white.json', 'f_blue.json')), '--curr-bed-type', 'Textured PEI Plate', '--slice', '0', '--outputdir', W, '--export-3mf', name]
            rc = subprocess.call(cmd, cwd=W, stdout=open(W+'/log.txt', 'w'), stderr=subprocess.STDOUT); r = json.load(open(W+'/result.json')) if os.path.exists(W+'/result.json') else {}; o = []
            for q, s in zip(PL, r.get('sliced_plates', [])): o.append(dict(name=q['plate_name'], teile=[x['path'][:-4] for x in q['objects']], h=round(s['total_predication']/3600, 1), g=round(sum(x['total_used_g'] for x in s.get('filaments', []))), warn=(s.get('warning_message') or '').strip()))
            break
        subprocess.call([c for i, c in enumerate(cmd) if c != '--slice' and cmd[i-1] != '--slice'][:-1]+['projekt.3mf'], cwd=W, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)      # ohne G-Code, zum Weitergeben
        return fn, rc, r.get('error_string'), len(PL), o, name, W
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex: R = list(ex.map(lauf, was))
    for fn, rc, err, n, o, name, W in R:
        print(fn, 'exit', rc, err, n, 'Platten', round(sum(x['h'] for x in o), 1), 'h', sum(x['g'] for x in o), 'g')
        for x in o: print('  ', x['name'], x['h'], 'h', x['g'], 'g', len(x['teile']), 'Teile', x['warn'][:140])
        if os.path.exists(f'{W}/projekt.3mf'): shutil.copy(f'{W}/projekt.3mf', f'{MINI}/druck/{name}')
        aus.append(dict(farbe=fn, platten=o, err=err))
    pj = MINI+'/build/platten.json'; alt = json.load(open(pj, encoding='utf8')) if os.path.exists(pj) else []; aus = [x for x in alt if x['farbe'] not in {y['farbe'] for y in aus}]+aus      # nur neu gerechnete Farben ersetzen
    json.dump(aus, open(pj, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
