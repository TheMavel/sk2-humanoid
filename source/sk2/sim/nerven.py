"""Wie schnell muss die Regelung laufen, wie viele Platinen und Datenleitungen braucht es?  python -X utf8 nerven.py takt | bus"""
import sys, json, math
from multiprocessing import Pool
if __name__ == '__main__':
    if sys.argv[1] == 'takt':
        import konzept
        J = [(f'{int(round(4000/sub))} Hz, {v} Takt Verzug', dict(sub=sub, verzug=v, n_schritt=12), 1, None) for sub in (4, 8, 12, 16, 20) for v in (0, 1, 2)]
        with Pool(9) as p: E = p.map(konzept.lauf, J, chunksize=1)
        json.dump(dict(E), open('k_takt.json', 'w'), indent=1, default=float)
        for n, e in E: print(f'{n:26s}', f"geht {e['v']:.2f} m/s, hoechste Last {max(e['last'].values()):.2f}" if e['ok'] else 'faellt')
    if sys.argv[1] == 'bus':
        # RobStride: CAN 2.0B, 29-Bit-Kennung, 1 Mbit/s (Seeed-Wiki). 8 Datenbyte: 131 Bit + bis 29 Stopfbit. Je Motor Befehl + Antwort.
        hz, us = 500, 160.; je = 2*us; voll = 1e6/hz; grenze = .70; maxm = int(grenze*voll/je)
        # Beine: Leitung 1 = Huefte drehen, Huefte seitlich (links zuerst Rumpf drehen), Leitung 2 = Huefte vor, Knie, Wade 1, Wade 2 (nur EIN Stromkabel quert die Huefte)
        P = [('Hals und Kopf', [], 3), ('Linker Arm', [4], 8), ('Rechter Arm', [4], 8), ('Rumpf und Lagesensor', [1], 0), ('Linkes Bein und Taille', [3, 4], 0), ('Rechtes Bein', [2, 4], 0)]
        assert sum(sum(b) for _, b, _ in P) == 22 and sum(s for *_, s in P) == 19 and all(m <= maxm for _, b, _ in P for m in b)
        out = dict(hz=hz, max_je_leitung=maxm, platinen=[dict(name=n, can=b, last=[m*je/voll for m in b], servos=s) for n, b, s in P])
        # ST3215: 1 Mbit/s, 10 Bit je Byte. Sammelbefehl 8+7n Byte, Abfrage 22 Byte + 100 us Umschalten (ANNAHME) je Servo; Hand mit 100 Hz
        out['servo_last'] = ((8+7*8)*10+8*(220+100))/1e6*100
        # Rueckenmark: CAN FD, 1/5 Mbit/s, 64-Byte-Rahmen ca. 160 us (30 Bit bei 1 Mbit/s + rund 650 Bit bei 5 Mbit/s). Beine + Rumpf 500 Hz, Arme + Hals 100 Hz, je Platine hin und zurueck
        out['mark_last'] = 3*2*us*1e-6*500+3*2*us*1e-6*100; out['mark_alle_500'] = 6*2*us*1e-6*500
        json.dump(out, open('k_nerven.json', 'w'), indent=1); print(json.dumps(out, indent=0)[:1500])
