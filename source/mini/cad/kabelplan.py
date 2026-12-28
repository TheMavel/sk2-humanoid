"""Kabelplan SK-2 Mini. Der EduLite 05 hat EINEN Stecker (XT30 mit CAN): darum Verteilerplatinen im Becken und in jedem Oberschenkel statt Kette von Motor zu Motor.
Servos (12 V) haengen je Arm an einer durchgehenden dreiadrigen Leitung mit Abzweigen; so fliesst durch keinen Servostecker mehr als der eigene Strom."""
import masse as ma
HINTEN = ma.HINTEN; STRAFF = {}                                               # keine Hohlachsen: alle Gelenke mit freier Schlaufe
_alle = haltungen
def haltungen(): return [p for p in _alle() if p.get('huefte_seit', 0) > -6]      # Beine stehen beim Kleinen enger: mehr als 6 Grad heranziehen nur einzeln, die Bewegungen prueft pruef_bew.py
# Aufbau, Aussenradius im Geflechtschlauch (mm), kleinster Biegeradius bewegt (mm) = 4 x Durchmesser der dicksten Silikonader (AWG 16: 3,0 / AWG 18: 2,3 / AWG 20: 1,8 mm), Farbe
LEITUNG = dict(haupt=('2 × AWG 16', 2.7, 10, 'strom'), bein=('2 × AWG 18 + CAN-Paar AWG 28', 2.4, 9, 'strom'), stich=('2 × AWG 20 + CAN-Paar AWG 28', 1.9, 7, 'strom'), arm=('3-adrig AWG 20', 1.8, 7, 'strom'), servo=('3-adrig AWG 22', 1.5, 6, 'strom'), mark=('4 × CAN-Paar AWG 28', 1.7, 7, 'daten'), daten=('USB, flexibel', 1.5, 7, 'daten'), sensor=('4-adrig AWG 28', 1.2, 5, 'daten'), knopf=('2 × AWG 24', 1.2, 5, 'daten'))
K_ = ma.S; kx, ky, kz = [float(v) for v in getattr(kn, 'KNOTEN', (24, 18, -72))]; X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1); n_ = lambda v: tuple(-q for q in v)
PLAN = [
 # --- Rumpf ---
 dict(id='Akku', typ='haupt', seite='C', w=[P_('rumpf', (49.5, -26, 80), X_, 8), P_('rumpf', (63, -26, 66), n_(Z_), 6, 0), P_('rumpf', (53.5, -26, 50), n_(X_), 8)]),
 dict(id='Ladekabel', typ='haupt', seite='C', w=[P_('rumpf', (-27, -1, 60), (.35, 0, .94), 8), P_('rumpf', (-10, -6, 65.4), (.9, -.4, 0), 5), P_('rumpf', (14, -27, 65.4), (.75, -.6, -.25), 5), P_('rumpf', (28, -34, 52), (.25, 0, -.97), 8)]),
 dict(id='Strom Becken', typ='haupt', seite='C', w=[P_('rumpf', (32, -29, 21.5), n_(Z_), 8), P_('rumpf', (27.9, -26.6, 6.6), (-.22, .73, -.65), 6), P_('becken', (52.2, -17.4, 75.7), (-.21, -.1, -.97), 6), P_('becken', (39, -15, 59), (-.95, 0, -.3), 8)]),
 dict(id='Rückenmark', typ='mark', seite='C', w=[P_('rumpf', (-31, -27.4, 67.5), n_(Z_), 8), P_('rumpf', (-16.3, -29.9, 8.4), (-.66, .21, -.72), 6), P_('becken', (-31, -27.4, 78.8), (.18, .15, -.97), 6), P_('becken', (30.5, -15, 46.5), Z_, 8)]),
 dict(id='Rechner Strom', typ='servo', seite='C', w=[P_('rumpf', (24.5, 34, 48), n_(X_), 8), P_('rumpf', (-31, 29.5, 84), n_(Y_), 8)]),
 dict(id='Rechner Daten', typ='daten', seite='C', w=[P_('rumpf', (24.5, 31, 56), n_(X_), 8), P_('rumpf', (-37, 29.5, 97), n_(Y_), 8)]),
 dict(id='Not-Aus', typ='knopf', seite='C', w=[P_('rumpf', (-41, -10, 159.5), n_(Y_), 8), P_('rumpf', (39, -39, 58), Y_, 8)]),
 dict(id='Rumpf beugen', typ='stich', seite='C', w=[P_('rumpf', (30, -17, 21.5), (-.5, 0, -.87), 8), P_('rumpf', (8, -21.5, 15.4), n_(X_), 6, 0), M_('Rumpf beugen', (-.7, 0, -.7), 't')]),
 dict(id='Halsservos', typ='servo', seite='C', w=[P_('rumpf', (-31, -30, 80), n_(Y_), 8), P_('rumpf', (-6, -37, 149), None, 9), P_('rumpf', (-27.6, -8.4, 176), Z_, 6), P_('kopf', (-18, -8, 12), Z_, 6), P_('kopf', (-3, -11, 37.5), X_, 9)]),
 dict(id='Kamera', typ='daten', seite='C', w=[P_('kopf', (24, 0, 40), n_(X_), 9), P_('kopf', (-20, 12, 14), n_(Z_), 6), P_('rumpf', (-27.6, 8.4, 176), n_(Z_), 6), P_('rumpf', (-31, 20, 155), n_(Z_), 8)]),
 # --- Arm: eine Leitung von der Schulter bis zur Greifhand ---
 dict(id='Armkabel', typ='arm', seite='L', w=[P_('rumpf', (30, 38, 30), Y_, 8), P_('rumpf', (0, 49.3, 111.5), None, 9), P_('rumpf', (-20.6, 81.6, 150.1), (-1, -.03, -.09), 6), P_('s1', (-29.2, -4.2, 21.9), (.1, .98, -.16), 6), P_('s1', (-16, 0, 38), None, 9), P_('s1', (-27, 6, 30), n_(Z_), 6), P_('s2', (-38, 4, -30), n_(Z_), 7), P_('s2', (-39, 0, -46), n_(Z_), 6),
      P_('oberarm', (-23, -8, -84), n_(Z_), 6), P_('oberarm', (0, -11.5, -125), None, 9), P_('oberarm', (0, -23, -133), n_(Z_), 6), P_('elle', (0, -24.5, -15), (-.4, 0, -.92), 6), P_('elle', (-37, -5, -33), None, 9), P_('elle', (-45.9, 5, -51.7), (0, -.14, -.99), 6), P_('unterarm', (-8.7, -31.2, -87.8), (-.2, -.15, -.97), 6), P_('unterarm', (-18, 0, -125), None, 9)]),
 # --- Becken und Bein ---
 dict(id='Taillenmotor', typ='stich', seite='C', w=[P_('becken', (30.5, 9, 47), n_(Z_), 8), M_('Rumpf drehen', X_)]),
 dict(id='Hüftmotor drehen', typ='stich', seite='L', w=[P_('becken', (30.5, 20, 68), Y_, 8), M_('Huefte drehen', (.5, .866, 0), 'n')]),
 dict(id='Hüftmotor seitlich', typ='stich', seite='L', w=[P_('becken', (30.5, 20, 60), Y_, 8), P_('becken', (-30, 66, 82), n_(X_), 6), M_('Huefte seitlich')]),
 dict(id='Beinkabel', typ='bein', seite='L', w=[P_('becken', (30.5, 15, 47), n_(Z_), 8), P_('becken', (26, 14.5, 36), (-.45, 0, -.9), 5, 0), P_('becken', (3, 12.5, 18), (-.3, 0, -.95), 6), P_('oberschenkel', (1, -41, -34), n_(Z_), 6), P_('oberschenkel', (34, -26, -58), (.4, .5, -.76), 60, 0), P_('oberschenkel', (kx, ky-14, kz), Y_, 8)]),
 dict(id='Motorkabel Hüfte', typ='stich', seite='L', w=[P_('oberschenkel', (kx-3.5, ky-5, kz+7), n_(X_), 8), M_('Huefte vor', (.37, 0, -.93), 'n')]),
 dict(id='Motorkabel Knie', typ='stich', seite='L', w=[P_('oberschenkel', (kx-3.5, ky-6, kz), n_(X_), 8), M_('Knie', X_, 'n')]),
 dict(id='Motorkabel Wade 1', typ='stich', seite='L', w=[P_('oberschenkel', (kx-3.5, ky+7, kz-6), n_(X_), 8), M_('Wade 1', (.37, 0, .93), 'n')]),
 dict(id='Motorkabel Wade 2', typ='stich', seite='L', w=[P_('oberschenkel', (kx-3.5, ky-11, kz+3), n_(X_), 8), P_('oberschenkel', (19, -18.6, -97), (-.25, 0, -1), 5, 0), P_('oberschenkel', (12, -17.8, -121), n_(Z_), 6, 0), M_('Wade 2', (.79, 0, -.61), 't')]),
 dict(id='Fußsensor', typ='sensor', seite='L', w=[P_('oberschenkel', (kx, ky-14, kz-6), n_(Y_), 8), P_('oberschenkel', (0, -39, -200), n_(Z_), 5), P_('unterschenkel', (0, -39, -23), n_(Z_), 5), P_('unterschenkel', (2.1, -21.9, -204.5), (-.25, -.41, -.88), 5), P_('fuss', (-.2, -22.8, -16.8), (-.69, .41, -.59), 5), P_('fuss', (-24, 0, -28.6), n_(X_), 9), P_('fuss', (70, 0, -28.6), X_, 9)]),
]
