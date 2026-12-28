"""Gross und Klein nebeneinander, beide mit ihrem eigenen CAD-Modell.  python -X utf8 bild_groesse.py [breite] [samples] -> build/groesse_fertig.json"""
import os, sys, json, subprocess, numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); MINI = os.path.dirname(HIER); SK2 = os.path.join(os.path.dirname(MINI), 'sk2')
B, S = int(sys.argv[1]) if len(sys.argv) > 1 else 1900, int(sys.argv[2]) if len(sys.argv) > 2 else 64
CODE = "import sys,json,pose2 as p; w,_=p.welt(sys.argv[1]); json.dump(w,open(sys.argv[2],'w'))"
T = dict(teile=[], seile=[]); Z = {}
for ort, pose, y, off in ((SK2, "stand", -330., 0), (MINI, "gruss", 330., 5000)):
    t = os.path.join(MINI, 'build', '_welt.json'); subprocess.run([sys.executable, '-X', 'utf8', '-c', CODE, pose, t], check=True, cwd=os.path.join(SK2, 'cad'), env={**os.environ, 'KOERPER': ort, 'MODELL': 'modell'}); w = json.load(open(t)); os.remove(t); A = np.eye(4); A[1, 3] = y
    for q in w['teile']: T['teile'].append(dict(q, i=q['i']+off, M=(A@np.array(q['M'])).tolist()))
    for q in w['seile']: T['seile'].append(dict(q, P=[[a, b+y, c] for a, b, c in q['P']]))
    N = np.load(os.path.join(ort, 'build', 'modell.npz')); Z.update({f"{k[0]}{int(k[1:])+off}": N[k] for k in N.files if k[0] in 'vf' and k[1:].isdigit()})
np.savez(os.path.join(MINI, 'build', 'groesse.npz'), **Z)
job = dict(samples=S, shots=[dict(name='groesse', pose='zwei', res=[B, B*10//19], target=[0, 40, 850], dir=[1, .0, .05], dist=8.2, lens=85, light=2.6)], posen=dict(zwei=T), root=MINI.replace('\\', '/'), npz=os.path.join(MINI, 'build', 'groesse.npz').replace('\\', '/'), out='renders')
json.dump(job, open(os.path.join(MINI, 'build', 'groesse_fertig.json'), 'w')); print(len(T['teile']), 'Teile')
