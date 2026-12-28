"""Groessenvergleich: gross, 90 cm und 60 cm nebeneinander als Renderjob. Gleiche Form, nur verkleinert (fuer die kleinen gibt es noch kein CAD).
python -X utf8 groesse.py [breite] [samples]  -> build/groesse_fertig.json, dann blender -b -P ../blender/render.py -- build/groesse_fertig.json"""
import sys, json, numpy as np, pose2 as p
B, S = int(sys.argv[1]) if len(sys.argv) > 1 else 1900, int(sys.argv[2]) if len(sys.argv) > 2 else 64
T = dict(teile=[], seile=[])
for name, f, y in (('stand', 1., -470.), ('gruss', 90/170, 270.), ('stand', 60/170, 760.)):
    w, _ = p.welt(name); A = np.diag([f, f, f, 1.]); A[1, 3] = y
    for t in w['teile']: T['teile'].append(dict(t, M=(A@np.array(t['M'])).tolist()))
    for s in w['seile']: T['seile'].append(dict(s, r=s['r']*f, P=[[f*q[0], f*q[1]+y, f*q[2]] for q in s['P']]))
job = dict(samples=S, shots=[dict(name='SK2_groesse', pose='dreier', res=[B, B*10//19], target=[0, 140, 860], dir=[1, .0, .05], dist=8.9, lens=85, light=2.6)], posen=dict(dreier=T), root=p.SK2.replace('\\', '/'), npz=p.os.path.join(p.SK2, 'build', 'modell.npz').replace('\\', '/'), out='renders')
json.dump(job, open(p.os.path.join(p.SK2, 'build', 'groesse_fertig.json'), 'w')); print(len(T['teile']), 'Teile')
