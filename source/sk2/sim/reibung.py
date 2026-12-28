"""Reibung in den Gleitroehrchen und an den Rollen (Umschlingung, e^(mu*Winkel)), Weg des Schulterseils beim Drehen.  python -X utf8 reibung.py  -> k_reibung.json"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cad')); import pose2, knochen as kn
MU, MUR = .10, .02                                                        # Stahlseil in PTFE (Annahme aus Literaturbereich 0,05-0,15); Rolle mit Kugellager, wirksam je rad
FREI = dict(pose2.LOCKER); GRIFF = dict(pose2.FAUST)
def winkel(name, pose, haelfte=0):
    """Summe aller Knicke des Zugseils (erstes Seil dieses Antriebs) in rad."""
    W = pose2.fk(pose, 1); c = [q for q in pose2.MOD['seile'] if q['muskel'] == name and q['seite'] == 'L' and q['mat'] == 'seil'][haelfte]; P = np.array([(W[q[0]] @ [*q[1:4], 1])[:3] for q in c['pts']]); d = np.diff(P, axis=0); L = np.linalg.norm(d, axis=1); d = d[L > .5]/L[L > .5][:, None]
    return float(np.arccos(np.clip((d[1:]*d[:-1]).sum(1), -1, 1)).sum()), float(L.sum())
o = {}
for n in ('Zeigefinger', 'Mittelfinger', 'Daumen beugen'):
    a, L = winkel(n, FREI); b, _ = winkel(n, GRIFF); o[n] = dict(offen=np.degrees(a), griff=np.degrees(b), verlust_offen=1-np.exp(-MU*a), verlust=1-np.exp(-MU*b), laenge=L); print(f"{n:16s} offen {np.degrees(a):4.0f} Grad, Griff {np.degrees(b):4.0f} Grad, Verlust {100*o[n]['verlust_offen']:.0f} -> {100*o[n]['verlust']:.0f} %   ({L:.0f} mm)")
# ---- Schulter seitlich: Fuehrungsauge (Kante, PTFE) + eine Rolle; beide Seile drehen sich beim Vor- und Zurueckschwingen umeinander
a, Lk, th = 2., 101.6, np.radians(np.linspace(-40, 135, 36)); y1 = 185-46.; mitte = np.radians(47.5); weg = np.sqrt((y1-Lk)**2+(2*a*np.sin((th-mitte)/2))**2)-(y1-Lk)
ab = np.array([2*a*np.cos((t-mitte)/2) for t in th])                      # Abstand der beiden Seile in der Mitte zwischen Auge und Rolle
w_auge = np.degrees(np.arctan2(13.5-2, 92-73)); w_rolle = 44.; v = 1-np.exp(-MU*np.radians(w_auge)*2-MUR*np.radians(w_rolle)); ges = 2*(66+32+34+30)
o['schulter'] = dict(auge=w_auge, rolle=w_rolle, verlust=v, weg=float(np.ptp(weg)), abstand=float(ab.min()), dehnung=float(np.ptp(weg)*2/ges)); print('Schulterseil: Verlust %.1f %%, Laengenaenderung beim Schwingen %.2f mm je Trum, kleinster Seilabstand %.1f mm (Seil 2 mm)' % (100*v, np.ptp(weg), ab.min()))
o['ellbogen'] = dict(verlust=0.); json.dump(dict(o, mu=MU), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'k_reibung.json'), 'w'), indent=1)
