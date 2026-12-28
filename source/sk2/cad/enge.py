import json,numpy as np,kabel
from scipy.spatial import cKDTree
D=kabel.daten(); R=json.load(open(kabel.SK2+'/build/kabel_roh.json')); typ={k['id']:k for k in kabel.PLAN}; seite=typ
bau={}; MO=json.load(open(kabel.SK2+'/build/'+kabel.os.environ['MODELL']+'.json',encoding='utf8')); AR=(lambda z: {q: z[q] for q in z.files if q[0]=='v'})(np.load(kabel.SK2+'/build/'+kabel.os.environ['MODELL']+'.npz'))
import trimesh
def wer(f,p):
    b=(99,'')
    for q in MO['teile']:
        if q['frame']!=f: continue
        for s_ in ((1,-1) if q['seite']=='L' and f in('rumpf','becken') else (1,)):
            V=AR[f"v{q['i']}"]; d=np.linalg.norm(V-np.array(p)*[1,s_,1],axis=1).min()
            if (V.min(0)-1<np.array(p)*[1,s_,1]).all() and (V.max(0)+1>np.array(p)*[1,s_,1]).all() and d<b[0]: b=(round(float(d),1),q['teil']+' '+q['mat'])
    return b[1]
def B(f,mitte):
    if f not in bau:
        A=[v for (g,s),v in D['fein'].items() if g==f]; S=[v for (g,s),v in D['seil'].items() if g==f]
        if (f,'C') in D['fein']: A+=[v*[1,-1,1] for (g,s),v in D['fein'].items() if g==f and s=='L']; S+=[v*[1,-1,1] for (g,s),v in D['seil'].items() if g==f and s=='L']
        bau[f]=(cKDTree(np.vstack(A)),cKDTree(np.vstack(S)) if S else None)
    return bau[f]
for a in R['teile']:
    P=np.array(a['P']); r=kabel.LEITUNG[typ[a['id']]['typ']][1]; n=len(P)
    X=np.vstack([P[i]+(P[i+1]-P[i])*np.linspace(0,1,6)[:,None] for i in range(n-1)]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]
    for t,nm in zip(B(a['f'],0),('Teil','Seil')):
        if t is None: continue
        d,i=t.query(X); ok=(L>6)&(L<L[-1]-6); 
        if not ok.any(): continue
        d=np.where(ok,d,99); j=d.argmin()
        if d[j]-r<.4: print(f"{a['id']:24s}{a['i']:3d} {a['f']:12s} {nm} {d[j]-r:5.1f} bei {L[j]:.0f}/{L[-1]:.0f} {X[j].round(0)} an {wer(a['f'],t.data[i[j]]) if nm=='Teil' else 'Seil'}")
