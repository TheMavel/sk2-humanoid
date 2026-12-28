"""Schnelle Kontrollbilder des Kleinen.  python -X utf8 schau.py <ausgabe.png> <pose> <ansicht,...> [frames,...] [breite] [ziel x,y,z]"""
import os, sys, json, numpy as np
MINI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ['KOERPER'] = MINI; sys.path[:0] = [os.path.join(os.path.dirname(MINI), 'sk2', 'cad')]
import pose2, schnellbild as sb
from PIL import Image
DIR = dict(vorn=(1, 0, 0), hinten=(-1, 0, 0), links=(0, 1, 0), rechts=(0, -1, 0), schraeg=(1, .8, .25), hschraeg=(-1, .8, .3), oben=(0.001, 0, 1), unten=(0.001, 0, -1))
def szene(p, nur=None, ohne=(), rechts=True):
    p = json.loads(p) if isinstance(p, str) and p[0] == '{' else p; P = dict(z=p, l=p, r=p) if isinstance(p, dict) and 'z' not in p else p if isinstance(p, dict) else pose2.POSEN[p]; W = {1: pose2.fk({**P['z'], **P['l']}, 1), -1: pose2.fk({**P['z'], **P['r']}, -1)}; Zn = np.load(pose2.MODELL+'.npz'); N, S = [], []
    for t in pose2.MOD['teile']:
        if nur and t['frame'] not in nur or t['teil'] in ohne or t['mat'] in ohne: continue
        for s in ((1, -1) if t['seite'] == 'L' and rechts else (1,)): T = W[s][t['frame']]; v = Zn[f"v{t['i']}"]@T[:3, :3].T+T[:3, 3]; f = Zn[f"f{t['i']}"]; N.append((v, f if s > 0 else f[:, ::-1], t['mat']))
    for c in pose2.MOD['seile']+[dict(k, kabel=1) for k in pose2.MOD.get('kabel', [])]:
        if nur and not any(q[0] in nur for q in c['pts']): continue
        for s in ((1, -1) if c['seite'] == 'L' and rechts else (1,)): S.append((np.array(pose2.kabelpunkte(c, W[s])) if c.get('kabel') else np.array([(W[s][q[0]]@[*q[1:4], 1])[:3] for q in c['pts']]), c['r'], c['mat']))
    return N, S
if __name__ == '__main__':
    a = sys.argv; nur = a[4].split(',') if len(a) > 4 and a[4] != '-' else None; ohne = os.environ.get('OHNE', '').split(','); N, S = szene(a[2], nur, ohne, not os.environ.get('NURLINKS')); b = float(a[5]) if len(a) > 5 else 960.; z = tuple(map(float, a[6].split(','))) if len(a) > 6 else (0, 0, 445); r = tuple(map(int, os.environ.get('RES', '640x940').split('x')))
    Image.fromarray(np.hstack([np.asarray(sb.bild(N, S, z, DIR[d] if d in DIR else tuple(map(float, d.split(':'))), b*r[0]/r[1], r)) for d in a[3].split(',')])).save(a[1])
