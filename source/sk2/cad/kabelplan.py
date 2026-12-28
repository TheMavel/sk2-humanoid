"""Kabelplan SK-2: Leitungen und Wege. Wird von kabel.py eingelesen (exec); P_ = fester Punkt, M_ = Motorstecker."""
# Leitungen: Aufbau, Aussenradius im Geflechtschlauch (mm), kleinster Biegeradius (mm) = rund 4 x Durchmesser der dicksten Silikonader (3,6 / 2,3 / 2,1 mm laut Datenblatt), Farbe
LEITUNG = dict(haupt=('2 × AWG 14', 3.0, 14, 'strom'), bein=('2 × AWG 16 + CAN-Paar AWG 26', 2.7, 9, 'strom'), arm=('2 × AWG 18 + CAN-Paar AWG 26', 2.4, 8, 'strom'), servo=('3-adrig AWG 22', 1.5, 6, 'strom'), mark=('CAN-FD-Paar, geschirmt', 1.5, 8, 'daten'), daten=('USB, flexibel', 1.5, 8, 'daten'), sensor=('4-adrig AWG 28', 1.2, 5, 'daten'), knopf=('2 × AWG 24', 1.2, 5, 'daten'))
S0 = np.array([30., 185, 340]); joch = [P_('s1', p, klemme=0, eng=9) for p in kn.KANAL_JOCH[1:]]; joch[0]['d'] = nrm((0, 1, 0)); joch[-1]['d'] = nrm((-.35, 1, 0))
brustk = [P_('rumpf', p, klemme=0, eng=60) for p in kn.KANAL_BRUST]; brustk[0]['d'] = nrm((.6, .3, .75)); brustk[0]['eng'] = 7; brustk[-1]['d'] = nrm((0, 1, 0))      # Bohrung im Fuehrungsblock vor der Hohlachse
kopfk = [P_('kopf', p, klemme=0, eng=60) for p in kn.KANAL_KOPF]; kopfk[-1]['d'] = nrm((0, 0, -1))
PLAN = [
 # --- Rumpf, mittig ---
 dict(id='Akku', typ='haupt', seite='C', w=[P_('rumpf', (81, -58, 211), (0, 0, 1), 8), P_('rumpf', (67, -62, 235), (-1, 0, 0), 8)]),
 dict(id='Strom Wirbelsäule', typ='bein', seite='C', w=[P_('rumpf', (13, -60, 232), (-1, 0, 0), 8), P_('rumpf', (-43.4, -24, 242), (0, 1, 0), 8), P_('rumpf', (-43.2, -8, 256), (0, 0, 1), 60, 0), P_('rumpf', (-43.2, -8, 350), (0, 0, 1), 60, 0)]),
 dict(id='Strom Becken', typ='haupt', seite='C', w=[P_('rumpf', (13, -70, 228), (-1, 0, 0), 8), P_('rumpf', (-.8, -58.6, 15.7), (-.12, -.08, -.99), 6), P_('taille', (-7.4, -58, 39), (.32, .12, -.94), 6), P_('taille', (19.2, -25, 33.3), (.89, .27, .38), 6), P_('becken', (27.7, -16.7, 82.2), (-.51, .3, -.81), 8)]),
 dict(id='Rückenmark', typ='mark', seite='C', w=[P_('rumpf', (-43.0, 6, 356), (0, 0, -1), 60, 0), P_('rumpf', (-43.0, 6, 172), (0, 0, -1), 60, 0), P_('rumpf', (0, 57.5, 20), (0, 0, -1), 6), P_('taille', (-6, 56, 34), (0, -.2, -1), 6), P_('taille', (18.7, 25, 22.1), (.42, -.9, -.05), 6), P_('becken', (25.4, 18, 81.5), (.35, .36, -.86), 8)]),
 dict(id='Rechner Strom', typ='servo', seite='C', w=[P_('rumpf', (40, 48, 238), (0, -1, 0), 8), P_('rumpf', (40, 40, 238), (0, -1, 0), 8)], direkt=1),
 dict(id='Wandler Strom', typ='servo', seite='C', w=[P_('rumpf', (66, -52, 240), (1, 0, 0), 8), P_('rumpf', (66, 52, 240), (-1, 0, 0), 8)]),
 dict(id='Rechner Daten', typ='daten', seite='C', w=[P_('rumpf', (13, 16, 240), (-1, 0, 0), 8), P_('rumpf', (-44, 24, 242), (0, -1, 0), 8)]),
 dict(id='Not-Aus', typ='knopf', seite='C', w=[P_('rumpf', (-49.6, -12, 384), (0, -1, 0), 8), P_('rumpf', (13, -76, 238), (1, 0, 0), 8)]),
 dict(id='Rumpf beugen', typ='bein', seite='C', w=[P_('rumpf', (-46, -24, 190), (0, -1, 0), 8), M_('Rumpf beugen')]),
 dict(id='Halsservos', typ='servo', seite='C', w=[P_('rumpf', (-44, 24, 346), (0, 1, 0), 8), P_('rumpf', (18.5, 28, 326), None, 9), P_('rumpf', (4, 0, 322), None, 9), P_('rumpf', (18.5, -28, 326), None, 9)]),
 dict(id='Armkabel links, Anfang', typ='arm', seite='C', w=[P_('rumpf', (-46, 24, 294), (0, 1, 0), 8), M_('Schulter seitlich')]),
 dict(id='Armkabel rechts, Anfang', typ='arm', seite='C', w=[P_('rumpf', (-46, -24, 242), (0, -1, 0), 8), dict(M_('Schulter seitlich'), spiegel=1)]),
 # --- Arm: eine Leitung von Motor zu Motor bis zur Handplatine ---
 dict(id='Armkabel', typ='arm', seite='L', w=[M_('Schulter seitlich'), M_('Schulter vor'), *brustk, *joch, P_('s2', (-48, 3.2, -21), (-.23, -.23, -.95), 6), M_('Oberarm drehen', (-.13, .99, 0), 'n'), P_('s2', (-38.4, -5.6, -61), (-.75, -.2, -.62), 5), P_('oberarm', (-41, -6.2, -117), (.12, .12, -.98), 5), M_('Ellbogen'), P_('oberarm', (-3.7, -52.6, -285), (-.13, -.07, -.99), 5),
      P_('elle', (-1.6, -51.5, -17), (.37, .29, -.88), 5), *[P_('elle', p, d, 6 if j == 0 else 9, 0) for j, (p, d) in enumerate(zip(kn.KANAL_ELLE, kn.RICHT_ELLE))], P_('unterarm', (0, 0, -112), (0, 0, -1), 6, 0), P_('unterarm', (-1.9, 0, -122), (-.5, 0, -.87), 6, 0), P_('unterarm', (-7, 0, -127.1), (-.87, 0, -.5), 6, 0), P_('unterarm', (-14, 0, -129), (-1, 0, 0), 5, 0), P_('unterarm', (-30, 0, -131), (-1, 0, 0), 9), P_('unterarm', (-21, -34, -150), (1, 0, 0), 7)]),
 dict(id='Handservos', typ='servo', seite='L', w=[P_('unterarm', (-19, -34, -128), (-1, 0, 0), 7), *[P_('unterarm', (-28, y, z), None, 7, 0) for y, z in ((-16.4, -70), (16.4, -70), (16.4, -115), (-16.4, -115), (-16.4, -161), (16.4, -161), (16.4, -206), (-16.4, -206))]]),
 # --- Bein ---
 dict(id='Taillenkabel', typ='bein', seite='C', w=[P_('becken', (32, 20, 74), (0, 0, 1), 8), M_('Rumpf drehen', (.92, -.39, 0))]),
 dict(id='Hüftkabel', typ='bein', seite='L', w=[P_('becken', (45, 42, 62), (0, 1, 0), 8), M_('Huefte drehen', (-.39, -.92, 0), 'n'), P_('becken', (-37, 87.4, 123), (-.48, .83, -.27), 6), M_('Huefte seitlich', (0, 0, 1), 'n')]),
 dict(id='Beinkabel', typ='bein', seite='L', w=[P_('becken', (36, 42, 52), (0, 1, 0), 8), P_('becken', (3.5, 56.9, 18.8), (-.92, -.39, -.1), 6), P_('oberschenkel', (-5.4, -38.8, -33.4), (.41, .84, -.35), 6), M_('Huefte vor', (.38, 0, -.93)), M_('Knie', (.38, 0, -.93), 'n'), M_('Wade 1', (.99, 0, -.14)), M_('Wade 2', (.79, 0, -.61))]),
 dict(id='Fußsensor', typ='sensor', seite='L', w=[P_('becken', (50, 42, 52), (0, 1, 0), 8), P_('becken', (-8, 50, 20), (0, 0, -1), 6), P_('oberschenkel', (-8, -41, -34), (0, 0, -1), 6), P_('oberschenkel', (0, -40, -391), (0, 0, -1), 5), P_('unterschenkel', (0, -40, -25), (0, 0, -1), 5), P_('unterschenkel', (0, -39.5, -394), (0, 0, -1), 5), P_('fuss', (-4, -39.5, -22), (-.2, 0, -1), 5), P_('fuss', (-46, 0, -54), (-1, 0, 0), 9), P_('fuss', (140, 0, -54), (1, 0, 0), 9)]),
 dict(id='Kamera', typ='daten', seite='L', w=[*kopfk, P_('hals', (-15, 17.4, 39), (-.42, 0, -.91), 6), P_('hals', (-16.3, 14.7, 31), (-.76, .64, .07), 6), P_('rumpf', (-1.6, 16.9, 404.7), (.5, -.22, -.84), 9), P_('rumpf', (12, 28, 252), (1, 0, 0), 8)]),
]
