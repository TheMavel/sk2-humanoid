"""Strom je Leitung, Akkulaufzeit und Kabelbilanz des Kleinen aus dem simulierten Gang.  python -X utf8 strom_klein.py -> k_strom.json (je Kabel), k_akku.json, k_leitung.json
Akku: 12 Zellen 18650 mit 3,0 Ah (groessere passen nicht ins Fach). ANNAHMEN: 85 % des Akkus nutzbar, 20 W fuer Rechner, Kamera, Platinen und ruhende Servos, Servo 0,2 A im Betrieb und 2,7 A blockiert (12 V)."""
import json, numpy as np, klein as k
U, FEST, NUTZ, WH = 43.2, 20., .85, 12*3.6*3.; b, g = k.b, k.g; GEL = list(g.GEL); R20 = {'AWG16': 15.6e-3, 'AWG18': 24.4e-3, 'AWG20': 38e-3}
KA = {q['id']: q for q in json.load(open(k.MINI+'/build/kabel.json', encoding='utf8'))['kabel']}; J = lambda n: json.load(open(k.HIER+'/'+n)); GA, BW = J('k_klein_gang.json'), J('k_klein_bew.json')
L = dict(np.load(k.HIER+'/gang_klein.npz')); i0, i1 = k.konzept.fenster(L); P = (L['tm']*L['om']+b.PV*L['tm']**2)[i0:i1]*k.PW; voll = b.PV*b.PK**2*k.PW; ix = lambda n: GEL.index(n if n in GEL else n+'L'); Fu = ['fuss_nick', 'fuss_seit']; BEIN = ['huefte_vor', 'knie']+Fu; H = ['huefte_dreh', 'huefte_seit']; ZW = [x+s for s in 'LR' for x in H+BEIN]
# Kabel: (Ader, Sicherung A, Gelenke, Anteil, Zusatzlast W)
LEIT = {'Akku': ('AWG16', 20, 'alle', 1, FEST), 'Strom Becken': ('AWG16', 15, ZW+['rumpf_dreh'], 1, 1), 'Beinkabel': ('AWG18', 10, BEIN, 1, 0), 'Rumpf beugen': ('AWG20', 5, ['rumpf_nick'], 1, 0), 'Taillenmotor': ('AWG20', 5, ['rumpf_dreh'], 1, 0), 'Hüftmotor drehen': ('AWG20', 5, ['huefte_dreh'], 1, 0),
        'Hüftmotor seitlich': ('AWG20', 5, ['huefte_seit'], 1, 0), 'Motorkabel Hüfte': ('AWG20', 5, ['huefte_vor'], 1, 0), 'Motorkabel Knie': ('AWG20', 5, ['knie'], 1, 0), 'Motorkabel Wade 1': ('AWG20', 5, Fu, .5, 0), 'Motorkabel Wade 2': ('AWG20', 5, Fu, .5, 0)}
if __name__ == '__main__':
    o = {}
    for n, (ad, si, gel, an, zu) in LEIT.items():
        q = list(range(len(GEL))) if gel == 'alle' else [ix(x) for x in gel]; p = P[:, q].sum(1)*an+zu; eff, mx = float(np.sqrt((p**2).mean()))/U, float(p.max())/U; alle = (sum(voll[j]/(1 if not GEL[j].startswith('fuss') else 2 if an == 1 else 4) for j in q)+zu)/U; l = KA[n]['laenge']/1000
        o[n] = dict(eff=round(eff, 2), max=round(mx, 1), sicherung=si, ader=ad, voll=round(alle, 1), abfall=round(2*R20[ad]*l*mx, 3)); print(f'{n:20s} {ad} {l:4.2f} m  Gehen {eff:4.2f} A, Spitze {mx:4.1f} A, alle Motoren zugleich voll {alle:4.1f} A, Sicherung {si} A, Abfall {o[n]["abfall"]:.3f} V')
    json.dump(o, open(k.HIER+'/k_strom.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    m = sum(q['laenge']*(2 if q['seite'] == 'L' else 1) for q in KA.values())/1000; kg = sum(x[2] for x in k.LI if x[1] == 'Kabel'); gn = next(GA[x] for x in ('nenn', 'langsam', 'sehr_langsam') if GA[x]['ok']); W = dict(gehen=gn['W'], stehen=GA['stehen']['W'], ruhe=0.); W['show'] = W['gehen']/3+W['stehen']*2/3
    ak = dict(Wh=WH, fest=FEST, watt={a: x+FEST for a, x in W.items()}, stunden={a: WH*NUTZ/(x+FEST) for a, x in W.items()}, laden=dict(A=1.5, W=76, min=170)); json.dump(ak, open(k.HIER+'/k_akku.json', 'w'), indent=1); json.dump(dict(meter=round(m, 1), masse=round(kg, 3), alle_voll=o['Akku']['voll'], servo_block_A=12*2.7), open(k.HIER+'/k_leitung.json', 'w'), indent=1)
    print({a: (round(ak['watt'][a]), round(x, 1)) for a, x in ak['stunden'].items()}, f'{m:.1f} m Kabel, {kg:.2f} kg')
