"""Rueckengummi so rechnen, wie es im Modell liegt: Laenge je Winkel aus der Zeichnung, Kraft aus Latex (Neo-Hooke), Moment = -Kraft * dL/dWinkel.
Gummis an Huefte und Knie gibt es nicht mehr: am Knie kamen real nur 7 statt der angenommenen 38 Nm heraus, an der Huefte sparten sie 7 % Waerme und streiften am Gelenk.   python -X utf8 gummi.py -> gummi.json"""
import os, sys, json, numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); GS = .35                    # Schubmodul Latex in MPa (ANNAHME; Datenblatt: 3 MPa bei 500 % Dehnung, Riss bei 850 %)
FED = {'Aufrichtfeder': (8., 90.)}                                          # Name im Modell: (Strangdurchmesser mm, Laenge ohne Zug mm)
def kraft(L, d, L0): l = np.maximum(L/L0, 1.); return GS*(l-1/l**2)*np.pi*d*d/4
def laengen(name, p):
    import pose2
    W = pose2.fk(p, 1); return np.array([sum(np.linalg.norm(b-a) for a, b in zip(P, P[1:])) for P in [[(W[q[0]]@[*q[1:4], 1])[:3] for q in c['pts']] for c in pose2.MOD['seile'] if c['muskel'] == name and c['seite'] != 'R']])
def moment(name, g, p, h=.5):
    """Nm am Gelenk g; alle Straenge zusammen."""
    a, b = laengen(name, {**p, g: p.get(g, 0)-h}), laengen(name, {**p, g: p.get(g, 0)+h}); return float(-(kraft((a+b)/2, *FED[name])*(b-a)/np.radians(2*h)).sum()/1000)
if __name__ == '__main__':
    sys.path.insert(0, HIER+'/../cad'); N = list(range(-15, 46, 5)); o = dict(nick=N, ruecken=[moment('Aufrichtfeder', 'rumpf_nick', dict(rumpf_nick=w)) for w in N]); d, L0 = FED['Aufrichtfeder']; La, Lb = laengen('Aufrichtfeder', {}), laengen('Aufrichtfeder', dict(rumpf_nick=45))
    print(f'Ruecken: {len(La)} Straenge {d:.0f} mm, {L0:.0f} mm lang ohne Zug, gedehnt auf {La.min()/L0:.2f} bis {Lb.max()/L0:.2f}-fach, zusammen {kraft(La, d, L0).sum():.0f} bis {kraft(Lb, d, L0).sum():.0f} N; Nm je Winkel', dict(zip(N, np.round(o['ruecken'], 1).tolist())))
    json.dump(o, open(HIER+'/gummi.json', 'w'))
