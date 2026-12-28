"""SK-2 Mini (90 cm): einzige Quelle fuer Masse in mm. Weltkoordinaten, Neutralstellung, linke Seite; x vorn, y links, z oben, Boden z = 0.
Beine genau im Verhaeltnis 90/170 (der Gangregler rechnet damit), alles andere so, wie die kleinen Motoren es verlangen."""
import numpy as np
LAM = 90/170.; A = lambda *p: np.array(p, float)
HUEFTE, KNIE, KNOECHEL = A(0, 95, 900)*LAM, A(0, 95, 484)*LAM, A(0, 95, 68)*LAM          # 50.3 / 476.5, 256.2, 36.0
BEIN = 416*LAM                                                                  # Ober- und Unterschenkel je 220.2
TAILLE, LENDE, NACKEN = A(0, 0, 555.5), A(0, 0, 593.5), A(-6, 0, 777)
SCHULTER, ELLBOGEN, HANDGELENK = A(0, 112, 742), A(0, 112, 581), A(0, 112, 451); KOPFNICK = A(-6, 0, 808)
# RobStride EduLite 05, Handbuch EL05 (Zeichnung): rund 46 x 44, vorn 8 x M3 auf 41.5 (Gehaeuse), Abtrieb 6 x M4 auf 24 + 3 Stifte 4 mm auf 17.7, hinten 4 x M3 auf 38.5, ein Stecker XT30(2+2) seitlich hinten
RM, LM = 23., 44.; PLATTE = 3.5; PL, OUT = 7., 10.                               # Motorplatte vorn; Seilebene und Vorderkante der Spule vor der Motorstirn
# ST3215: 45.2 x 24.7 x 35, Abtrieb 11.3 aus der Mitte
SV = (45.2, 24.7, 35.); LAGER = (12.5, 18.5, 7.)                                 # 6805: innen 25, aussen 37, breit 7
# Seilradien
RS, RG = 14., 28.; RSH, RGH = 12., 24.; RSN, RGN = 11., 27.5                     # Knie und Huefte seitlich 1:2, Huefte vor 1:2 (kleiner: sonst stoesst die Scheibe beim Heranziehen an die Hueftplatte), Rumpf beugen 1:2.5
# Huefte (lokal zum Gelenkpunkt)
HD_Z = 42.5; SEIT_X, SEIT_Z = -47., 50.; SEIT_E = SEIT_X+PL                      # Huefte drehen: Stirn nach unten bei z = 42.5; Huefte seitlich: Stirn nach vorn bei x = -47, Seilebene x = -40
RD_Z = 79.                                                                       # Rumpf drehen: Stirn nach oben (555.5)
# Oberschenkel (lokal): Motormitten, Ebenen
OS = dict(vor=(13., -42.), knie=(-13., -81.5), w1=(13., -121.), w2=(-13., -160.5)); YI, YA = -14., 30.; YS = YI-PL      # Motorkoerper y -14..30; Hueft- und Knieseil in y = -21
WADE_Y = dict(w1=43., w2=37.); WADE_R = dict(w1=14., w2=9.)                       # Ebenen und Umlenkradien der Wadenseile auf der Knieachse
FUSS_X, FUSS_Y, FUEHR_Z = 1.6*RS, .8*RS, -186.                                   # Seilanker am Fuss 22.4 / 11.2 -> 1.6 nicken, 0.8 kippen
# Rumpf (lokal zur Lendenachse)
NICK_Z, NICK_Y = 44., 15.; NICK_E = NICK_Y+PL
AKKU = (A(-14, -40, 70), A(48, 40, 142)); PI = (A(-43, -28, 69), A(-21, 28, 154)); STROM = (A(26, -38, 22), A(52, 38, 66))
S = SCHULTER-LENDE
# Arm: Drehmodul = Servo + Lager 6805 + Klemmscheibe
OA_SERVO = -88.; ELL = float((ELLBOGEN-SCHULTER)[2]); HG = float((HANDGELENK-ELLBOGEN)[2])
HINTEN = 7.5                                                                    # Stecker 7,5 mm vor der Rueckseite (aus der Handbuchzeichnung gemessen)
# Aufraeumen der gewachsenen Knochen (bau.py): g Voxel, steg kleinster Strebenradius, rund Glaettung, dick Aufmass
ISO = dict(rumpf=.34, oberschenkel=.31, unterschenkel=.38, oberarm=.30, unterarm=.34, becken=.33, fuss=.32)
SAUBER = dict(rumpf=dict(g=1.1, steg=2.1, sym=True, rund=1.5), becken=dict(g=.9, steg=2.5, sym=True, rund=1.3, dick=.25), oberschenkel=dict(g=.95, steg=2.4, rund=1.4, dick=.25), unterschenkel=dict(g=.8, steg=2.0, rund=1.3, dick=.6), fuss=dict(g=.7, steg=2.1, rund=1.1, dick=.35), oberarm=dict(g=.7, steg=2.0, rund=1.1, dick=.3), unterarm=dict(g=.7, steg=1.6, rund=1.1))
def wade_oben():
    return [(w, s, (OS[w][0]+s*RS, WADE_Y[w], OS[w][1]), (s*WADE_R[w], WADE_Y[w], -BEIN)) for w in ('w1', 'w2') for s in (1, -1)]
def wade_unten():
    """w1 vorn aussen + hinten innen, w2 vorn innen + hinten aussen: Summe nickt, Differenz kippt."""
    return [(w, s, (s*WADE_R[w], WADE_Y[w], 0.), (s*FUSS_X, s*q*FUSS_Y, FUEHR_Z)) for w, q in (('w1', 1), ('w2', -1)) for s in (1, -1)]
if __name__ == '__main__':
    # kommen sich Seile zu nah? kuerzeste Abstaende der Wadenseile zueinander
    def dist(a, b, c, d):
        t = np.linspace(0, 1, 200)[:, None]; P, Q = a+(b-a)*t, c+(d-c)*t; return np.linalg.norm(P[:, None]-Q[None], axis=-1).min()
    for f in (wade_oben, wade_unten):
        L = f()
        for i in range(4):
            for j in range(i): print(f.__name__, L[i][:2], L[j][:2], round(dist(*[np.array(x, float) for x in (L[i][2], L[i][3], L[j][2], L[j][3])]), 1))
