"""Akku von SK-2: Laufzeit und Ladezeit aus der simulierten Leistung.  python -X utf8 akku.py  -> k_akku.json
Zellen: 24 x 21700 mit 5 Ah (Samsung 50S: 72 g; laden 2,5 A in 150 min, schnell 6 A in 100 min laut zitiertem Datenblatt). ANNAHMEN: 85 % nutzbar, 25 W fuer Rechner, Kamera, Platinen und Servos."""
import os, json; H = os.path.dirname(os.path.abspath(__file__)); J = lambda n: json.load(open(f'{H}/{n}', encoding='utf8'))
Wh, NUTZ, FEST = 12*3.6*2*5., .85, 25.; A, G = J('k_ausbau.json')['akku'], J('k_gang.json'); f = A['fest']; std = lambda W: Wh*NUTZ/(W+FEST)
P = {'gehen': f['0.38|0.48']['W'], 'schnell': f['0.42|0.46']['W'], 'stehen': G['stehen']['kupfer'], 'ruhe': 0.}; P['show'] = P['gehen']/3+P['stehen']*2/3      # Show: 20 min je Stunde gehen, sonst stehen
o = dict(Wh=Wh, nutz=NUTZ, fest=FEST, watt={k: v+FEST for k, v in P.items()}, stunden={k: std(v) for k, v in P.items()}, laden={'A': [5, 12], 'min': [150, 100], 'W': [5*50.4, 12*50.4]}, kg_zellen=24*.072, kg=2.1, liter=.84*1.62*.76)
json.dump(o, open(f'{H}/k_akku.json', 'w'), indent=1); print({k: (round(o['watt'][k]), round(v, 1)) for k, v in o['stunden'].items()}, o['laden'], round(o['liter'], 2), 'l')
