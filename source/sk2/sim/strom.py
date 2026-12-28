"""Stromrechnung zu cad/kabel.py: Strom, Spannungsabfall, Sicherung je Leitung; Kabelmassen fuer plan2.  python -X utf8 strom.py  -> k_strom.json, k_kabelmasse.json"""
import os, json, numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); U = 43.2                    # 12 Zellen in Reihe, Nennspannung
R20 = {'AWG 14': 8.21e-3, 'AWG 16': 15.6e-3, 'AWG 18': 24.4e-3, 'AWG 22': 56e-3}      # Ohm je m und Ader (Datenblaetter der Silikonlitzen; AWG 22: Tabellenwert)
GM = dict(haupt=60, bein=40, arm=29, servo=17, mark=13, daten=12, sensor=8, knopf=7)    # g je m, aus Kupferquerschnitt + Mantel gerechnet (ANNAHME)
# Leitung: (Kabel im Modell, Ader, Sicherung A, Motorgelenke, Zusatzlast W dauernd / kurz, von, bis, Platine)
LEIT = [
 ('Akku', ['Akku'], 'AWG 14', 40, 'alle', 25, 60, 'Akku', 'Stromverteiler'),
 ('Strom zum Becken', ['Strom Becken'], 'AWG 14', 30, ['huefte_dreh', 'huefte_seit', 'huefte_vor', 'knie', 'fuss_nick', 'fuss_seit', 'huefte_drehR', 'huefte_seitR', 'huefte_vorR', 'knieR', 'fuss_nickR', 'fuss_seitR', 'rumpf_dreh'], 1, 2, 'Stromverteiler', 'zwei Platinen im Becken'),
 ('Strom in der Wirbelsäule', ['Strom Wirbelsäule'], 'AWG 16', 20, ['schulter_vor', 'schulter_seit', 'schulter_dreh', 'ellbogen', 'schulter_vorR', 'schulter_seitR', 'schulter_drehR', 'ellbogenR', 'rumpf_nick'], 12, 100, 'Stromverteiler', 'vier Platinen in den Wirbeln'),
 ('Bein, Hüfte bis Wade', ['Beinkabel'], 'AWG 16', 15, ['huefte_vor', 'knie', 'fuss_nick', 'fuss_seit'], 0, 0, 'Platine im Becken', 'Wade 2'),
 ('Hüftgelenk', ['Hüftkabel'], 'AWG 16', 10, ['huefte_dreh', 'huefte_seit'], 0, 0, 'Platine im Becken', 'Hüfte seitlich'),
 ('Taille', ['Taillenkabel'], 'AWG 16', 10, ['rumpf_dreh'], 0, 0, 'Platine im Becken', 'Rumpf drehen'),
 ('Rumpf beugen', ['Rumpf beugen'], 'AWG 16', 10, ['rumpf_nick'], 0, 0, 'Wirbel 4', 'Rumpf beugen'),
 ('Arm', ['Armkabel links, Anfang', 'Armkabel'], 'AWG 18', 10, ['schulter_vor', 'schulter_seit', 'schulter_dreh', 'ellbogen'], 6, 50, 'Wirbel 2', 'Handplatine'),
]
if __name__ == '__main__':
    import plan2
    K = {k['id']: k for k in json.load(open(HIER+'/../build/kabel.json', encoding='utf8'))['kabel']}; L = np.load(HIER+'/gang_final.npz'); G = plan2.baue()['gel']; PK, DA, W0, J, PV = map(np.array, plan2.grenzen(G)); T = float(L['T']); i0, i1 = np.searchsorted(L['t'], [L['t_geh'][0]+4*T, L['t_geh'][1]-4*T])
    P = L['tm']*L['om']+PV*L['tm']**2; ix = lambda n: G.index(n if n in G else n+'L'); kurz = PV*PK**2; out = []      # Leistung aus dem Akku: mechanisch + Kupferverlust; kurz: alle Motoren zugleich mit voller Kraft im Stillstand
    for name, kab, ader, sich, gel, dau, spitze, von, bis in LEIT:
        J_ = list(range(len(G))) if gel == 'alle' else [ix(g) for g in gel]; p = P[i0:i1][:, J_].sum(1)+dau; eff, mx, mn = float(np.sqrt((p**2).mean()))/U, float(p.max())/U, float(p.min())/U
        fuss = [j for j in J_ if G[j].startswith('fuss_seit')]; w = (sum(kurz[j] for j in J_ if j not in fuss)+spitze)/U; l = sum(K[k]['laenge'] for k in kab)/1000; R = 2*R20[ader]*l
        out.append(dict(name=name, kabel=kab, ader=ader, von=von, bis=bis, laenge=round(l, 2), eff=round(eff, 1), max=round(mx, 1), min=round(mn, 1), voll=round(w, 1), sicherung=sich, abfall_eff=round(eff*R, 3), abfall_voll=round(min(w, sich*2)*R, 2), waerme=round(eff**2*R, 2)))
        print(f'{name:26s} {ader} {l:5.2f} m  Gehen {eff:4.1f} A (Spitze {mx:4.1f}, zurueck {mn:5.1f})  alle voll {w:5.1f} A  Sicherung {sich} A  Abfall {eff*R:.3f} V / {min(w, sich*2)*R:.2f} V  Waerme {eff**2*R:.2f} W')
    ges = sum(k['laenge']*(2 if k['seite'] == 'L' else 1) for k in K.values())/1000; pg = P[i0:i1].sum(1)
    # Kabelmassen je Koerper
    M = json.load(open(HIER+'/../build/modell.json', encoding='utf8'))['frames']; O = {}
    for n, f in M.items(): O[n] = np.array(f['off'], float)+(O[f['parent']] if f['parent'] else 0)
    ZU = lambda f: 'rumpf' if f in ('hals', 'kopf') else 'unterarm' if f == 'elle' else f; S = {}
    for k in K.values():
        Q = k['pts']; m = {j: i for i, j in enumerate(k['frei'])}
        for i, (a, b) in enumerate(zip(Q, Q[1:])):
            A, B = [np.array(q[1:])+O[q[0]] for q in (a, b)]; w = (k['L'][m[i]] if i in m else np.linalg.norm(B-A))*GM[k['typ']]*1e-6; z = ZU(a[0]); zentral = z in ('becken', 'taille', 'rumpf'); S.setdefault(z, []).append((w*(2 if zentral and k['seite'] == 'L' else 1), (A+B)/2000*([1, 0, 1] if zentral and k['seite'] == 'L' else [1, 1, 1])))
    KM = {z: [round(sum(w for w, _ in v), 4), np.round(sum(w*p for w, p in v)/sum(w for w, _ in v), 4).tolist()] for z, v in S.items()}
    json.dump(KM, open(HIER+'/k_kabelmasse.json', 'w'), indent=1); mg = sum(v[0]*(1 if z in ('becken', 'taille', 'rumpf') else 2) for z, v in KM.items())
    json.dump(dict(U=U, leitungen=out, meter=round(ges, 1), stueck=sum(2 if k['seite'] == 'L' else 1 for k in K.values()), masse=round(mg, 2), leistung=dict(mittel=float(pg.mean()), eff=float(np.sqrt((pg**2).mean())), max=float(pg.max()), min=float(pg.min()))), open(HIER+'/k_strom.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    print(f'Kabel gesamt {ges:.1f} m, {mg:.2f} kg, Roboter beim Gehen {pg.mean():.0f} W im Mittel, {pg.max():.0f} W Spitze, {pg.min():.0f} W zurueck')
