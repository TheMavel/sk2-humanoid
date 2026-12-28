"""Stueckliste des Kleinen: je Bauteil Name, Zweck, Herkunft, Gewicht, Preis und Weg beim Zerlegen; dazu Kosten.  python -X utf8 teile.py -> build/teile.json, build/kosten.json
Preise: Motoren Listenpreis + 5 %, alles andere geschaetzt."""
import json, os, sys, numpy as np, trimesh
HIER = os.path.dirname(os.path.abspath(__file__)); MINI = os.path.dirname(HIER)
KG, KB, SU, AR, HA, HU, BE, FU = 'Kopf und Hals', 'Brustkorb', 'Schulter', 'Arm', 'Hand', 'Becken und Hüfte', 'Bein', 'Fuß'
D, S, E5, SV = 'druck', 'stahl', 'E05', 'M'; MO = {E5: ('RobStride EduLite 05', 242, 84), SV: ('Feetech ST3215', 55, 28)}
FI = {'hand': (0, 0, 0), **{f'f{i}{g}': (0, 0, -14*(j+1)) for i in (1, 2, 3) for j, g in enumerate('ab')}, **{f'd{g}': (0, 0, -12*(j+1)) for j, g in enumerate('ab')}}
LA = ('Zwei Kugellager 6805, je Arm drei gleiche', 4, .05)
T = {
 'Becken': ('Becken', HU, 'Trägt den Oberkörper und gibt sein Gewicht an beide Beine weiter. Die drei Motoren stecken von oben und unten darin.', D, (0, 0, 0)),
 'Motor Rumpf drehen': ('Motor Rumpf drehen', HU, 'Dreht den Oberkörper nach links und rechts. Sitzt genau auf der Drehachse, deshalb ohne Seil.', E5, (0, 0, -70)),
 'Knotenplatine Becken': ('Verteiler im Becken', HU, 'Teilt Strom und Daten auf die fünf Motoren der Hüfte und die beiden Beine auf. Jeder Abgang hat eine eigene Sicherung. Hier sitzt auch der Lagesensor.', ('Eigene Platine', 25, .03), (90, 0, 0)),
 'Taillengelenk': ('Taillengelenk', HU, 'Verbindet Becken und Brustkorb. Unten dreht es, oben beugt es.', D, (0, 0, 0)),
 'Seilscheibe Rumpf beugen': ('Seilscheiben Rumpf beugen', HU, 'Kleine Scheibe am Motor, große am Gelenk. Das macht aus der Motorkraft das Zweieinhalbfache.', D, (0, 60, 0)),
 'Seiltrommel Rumpf beugen': ('Anschlussring Rumpf beugen', HU, 'Schraubt die Seilscheibe an den Motor.', S, (0, 45, 0)),
 'Achsen und Kappen Taille': ('Achse der Taille', HU, 'Stahlwelle, 10 mm. Um sie beugt sich der Oberkörper vor.', S, (0, 100, 0)),
 'Brustkorb': ('Brustkorb', KB, 'Der größte Knochen. Trägt Akku, Rechner und Schultern und leitet alles in die Taille.', D, (0, 0, 0)),
 'Motor Rumpf beugen': ('Motor Rumpf beugen', KB, 'Richtet den Oberkörper auf und hält ihn beim Vorbeugen.', E5, (0, -90, 0)),
 'Akku': ('Akku', KB, '12 Zellen der Größe 18650 in Reihe: 43,2 V und 130 Wh. Bleibt fest eingebaut, geladen wird über die Buchse am Rücken. Für eine Reparatur nimmt man die Rippen ab und zieht ihn nach vorn heraus.', ('Zellen und Schutzschaltung', 90, None), (150, 0, 0)),
 'Rechner': ('Rechner', KB, 'Raspberry Pi 5 mit CAN-Adapter. Rechnet das Gleichgewicht und schickt die Befehle an alle Motoren.', ('Raspberry Pi 5 und CAN-Adapter', 266, None), (-60, 0, 0)),
 'Stromverteiler': ('Stromverteiler', KB, 'Hauptsicherung, sanftes Einschalten, Not-Abschaltung und Bremswiderstand.', ('Eigener Aufbau', 35, .08), (120, -40, -20)),
 'Wandler 12 V': ('Spannungswandler', KB, 'Macht aus 43 V die 12 V für die kleinen Servos und 5 V für den Rechner.', ('Wandlermodule', 20, .07), (120, 40, -20)),
 'Ladebuchse': ('Ladebuchse', KB, 'Hier kommt das Ladegerät dran. Sitzt unten am Rücken, der Akku bleibt drin.', ('XT60-Einbaubuchse', 4, .015), (-70, 0, -10)),
 'Not-Aus': ('Not-Aus', KB, 'Ein Schlag darauf trennt alle Motoren vom Akku. Der Rechner läuft weiter.', ('Pilztaster', 8, .02), (-100, 0, 30)),
 'Gummifeder Rücken': ('Rückenfeder', KB, 'Gummibänder, die beim Aufrichten helfen.', ('Gummiband', 5, None), (-70, 0, 0)),
 'Rückgrat': ('Rückgrat', KB, 'Vier Wirbel als abnehmbarer Deckel mit vier Schrauben. Der Rechner ist innen angeschraubt und kommt mit heraus.', D, (-100, 0, 0)),
 'Rippen und Brustbein': ('Rippen und Brustbein', KB, 'Schützen den Akku. Sechs Schrauben, dann lässt sich die ganze Vorderseite abnehmen.', D, (210, 0, 0)),
 'Servo Schulter vor': ('Servo Schulter vor', SU, 'Hebt den Arm nach vorn und hinten. Sitzt in der Brust.', SV, (0, -35, 0)),
 'Kugellager Schulter': ('Lager Schulter', SU, 'Trägt das Armgewicht, damit der Servo nur dreht.', ('Kugellager 6805', 4, .03), (0, 14, 0)),
 'Schulterkopf': ('Schulterkopf', SU, 'Umschließt den zweiten Servo und steckt mit seinem Zapfen im Lager.', D, (0, 0, 0)),
 'Schulterkappe': ('Schulterkappe', SU, 'Schützt Servo und Kabel wie der Deltamuskel. Nur aufgeklipst.', D, (0, 0, 55)),
 'Servo Schulter seitlich': ('Servo Schulter seitlich', SU, 'Hebt den Arm zur Seite.', SV, (70, 0, 0)),
 'Schultergabel': ('Schultergabel', SU, 'Greift um den Schulterkopf. Darunter hängt der Käfig für den Servo, der den Arm dreht.', D, dict(s2=(0, 0, 0), oberarm=(0, 0, 0))),
 'Achsen und Kappen Schulter': ('Kappen der Schulter', SU, 'Decken die Schrauben an der Gabel ab.', D, (0, 0, 0)),
 'Servo Oberarm drehen': ('Servo Oberarm drehen', SU, 'Dreht den Arm um seine Längsachse.', SV, (-60, 0, 0)),
 'Kugellager Oberarm drehen': ('Lager Oberarm', SU, 'Gleiches Lager wie in der Schulter.', ('Kugellager 6805', 4, .03), (0, 0, -14)),
 'Oberarm': ('Oberarm', AR, 'Hält den Servo für den Ellbogen.', D, (0, 0, 0)),
 'Servo Ellbogen': ('Servo Ellbogen', AR, 'Beugt und streckt den Arm. Sein Seil läuft außen zum Ellbogen.', SV, (0, -55, 0)),
 'Seilscheibe Ellbogen': ('Seilscheiben Ellbogen', AR, 'Zwei gleich große Scheiben mit einem Ringseil.', D, (0, 40, 0)),
 'Ellbogenteil': ('Ellbogenteil', AR, 'Käfig für den Servo, der die Hand umdreht.', D, dict(elle=(0, 0, 0), unterarm=(0, 0, 0))),
 'Achsen und Kappen Ellbogen': ('Achse des Ellbogens', AR, 'Stahlstift, 6 mm.', S, (0, -55, 0)),
 'Servo Unterarm drehen': ('Servo Unterarm drehen', AR, 'Dreht die Hand um.', SV, (-60, 0, 0)),
 'Kugellager Unterarm drehen': ('Lager Unterarm', AR, 'Gleiches Lager wie in der Schulter.', ('Kugellager 6805', 4, .03), (0, 0, -14)),
 'Unterarm': ('Unterarm', AR, 'Hält den Servo für die Hand.', D, (0, 0, 0)),
 'Servo Greifen': ('Servo Greifen', AR, 'Schließt alle Finger mit einem Seil. Geöffnet wird mit Gummi.', SV, (-55, 0, 0)),
 'Seilscheibe Greifen': ('Seilspule Greifen', AR, 'Wickelt das Seil der Hand auf.', D, (45, 0, 0)),
 'Hand': ('Greifhand', HA, 'Drei Finger und ein Daumen. Öffnet und schließt nur als Ganzes.', D, FI),
 'Achsen und Kappen Hand': ('Achsen der Finger', HA, 'Kurze Stahlstifte, 2 mm.', S, {k: (v[0]+16, v[1], v[2]) for k, v in FI.items()}),
 'Kraftwippe': ('Kraftwippe', HA, 'Drei kleine Wippen verteilen den Zug. Stößt ein Finger an, greifen die anderen weiter.', D, (30, 0, 0)),
 'Servo Kopf drehen': ('Servo Kopf drehen', KG, 'Dreht den Kopf.', SV, (0, -40, 30)),
 'Hals': ('Hals', KG, 'Bügel zwischen den beiden Servos für den Kopf.', D, (0, 0, 0)),
 'Achsen und Kappen Hals': ('Kappen am Hals', KG, 'Decken die Schrauben ab.', D, (0, 0, 0)),
 'Kopf': ('Kopf', KG, 'Dünne Schale. Der Rechner sitzt in der Brust, damit der Kopf leicht bleibt.', D, (0, 0, 0)),
 'Kiefer': ('Kiefer', KG, 'Sitzt mit zwei Stiften fest am Schädel, bewegt sich beim Kleinen nicht.', D, (0, 0, -25)),
 'Kamera': ('Augen', KG, 'In einem Auge sitzt die Kamera, das andere ist nur Zierde. Die Platine dahinter sitzt auf einem Winkel im Schädel.', ('Kamera', 30, .012), (25, 0, 0)),
 'Servo Kopf nicken': ('Servo Kopf nicken', KG, 'Lässt den Kopf nicken. Sitzt im Schädel.', SV, (0, 0, -50)),
 'Motor Huefte drehen': ('Motor Hüfte drehen', HU, 'Dreht das Bein um seine Längsachse. Sitzt direkt auf der Achse.', E5, (0, 0, 75)),
 'Hüftgelenk oben': ('Hüftgelenk, oberes Teil', HU, 'Hängt drehbar unter dem Becken und trägt den Motor für die Seitbewegung.', D, (0, 0, 0)),
 'Motor Huefte seitlich': ('Motor Hüfte seitlich', HU, 'Hält das Becken gerade, wenn nur ein Fuß steht.', E5, (-70, 0, 0)),
 'Seilscheibe Huefte seitlich': ('Seilscheiben Hüfte seitlich', HU, 'Verdoppeln die Kraft des Motors.', D, dict(h1=(25, 0, 0), h2=(-35, 0, 0))),
 'Seiltrommel Huefte seitlich': ('Anschlussring Hüfte seitlich', HU, 'Schraubt die Seilscheibe an den Motor.', S, (12, 0, 0)),
 'Hüftkreuz': ('Hüftkreuz', HU, 'Block mit zwei gekreuzten Wellen. Eine einzige Schraube von vorn hält beide.', D, (0, 0, 0)),
 'Achsen und Kappen Hüfte': ('Wellen der Hüfte', HU, 'Eine Welle 12 mm, eine 10 mm. Um sie schwingt das Bein zur Seite und nach vorn.', S, (45, 0, 0)),
 'Seilscheibe Huefte vor': ('Seilscheiben Hüfte vor', HU, 'Der Motor im Oberschenkel zieht sich an der großen Scheibe entlang und hebt so das Bein.', D, (0, -45, 0)),
 'Oberschenkel': ('Oberschenkel', BE, 'Trägt vier Motoren. Je weiter oben sie sitzen, desto leichter schwingt das Bein.', D, (0, 0, 0)),
 'Motor Huefte vor': ('Motor Hüfte vor', BE, 'Schwingt das Bein nach vorn und trägt beim Gehen am meisten.', E5, (0, 75, 0)),
 'Seiltrommel Huefte vor': ('Anschlussring Hüfte vor', BE, 'Schraubt die Seilscheibe an den Motor.', S, (0, -30, 0)),
 'Motor Knie': ('Motor Knie', BE, 'Beugt und streckt das Knie.', E5, (0, 75, 0)),
 'Seiltrommel Knie': ('Anschlussring Knie', BE, 'Schraubt die Seilscheibe an den Motor.', S, (0, -30, 0)),
 'Seilscheibe Knie': ('Seilscheibe Knie', BE, 'Treibt das Ringseil, das um den Schienbeinkopf läuft.', D, (0, -45, 0)),
 'Motor Wade 1': ('Motor Wade 1', BE, 'Zieht eines der zwei gekreuzten Seile zum Fuß.', E5, (0, -80, 0)), 'Motor Wade 2': ('Motor Wade 2', BE, 'Zieht das andere der zwei gekreuzten Seile zum Fuß.', E5, (0, -80, 0)),
 'Seiltrommel Wade 1': ('Anschlussring Wade 1', BE, 'Schraubt die Seilscheibe an den Motor.', S, (0, 30, 0)), 'Seiltrommel Wade 2': ('Anschlussring Wade 2', BE, 'Schraubt die Seilscheibe an den Motor.', S, (0, 30, 0)),
 'Seilscheibe Wade': ('Seilscheiben Wade', BE, 'Am Knie werden die Wadenseile einmal umgelenkt, damit das Kniebeugen den Fuß nicht mitzieht.', D, (0, 50, 0)),
 'Knotenplatine Bein': ('Verteiler im Bein', BE, 'Jeder Motor hat nur einen Stecker. Hier teilt sich das Beinkabel auf die vier Motoren auf.', ('Eigene Platine', 8, .012), (55, 0, 0)),
 'Achsen und Kappen Knie': ('Achse des Knies', BE, 'Stahlwelle, 10 mm, durch Oberschenkel und Schienbein.', S, (0, 95, 0)),
 'Unterschenkel': ('Unterschenkel', BE, 'Ganz ohne Motor. Vier Seile laufen außen zum Fuß.', D, (0, 0, 0)),
 'Achsen und Kappen Knöchel': ('Kappen am Knöchel', BE, 'Halten die Welle im Unterschenkel.', D, (0, 40, 0)),
 'Kreuzgelenk Knöchel': ('Kreuzgelenk am Knöchel', FU, 'Zwei gekreuzte Stahlstifte, 6 mm. Der Fuß kann nicken und kippen.', S, (0, 0, 0)),
 'Fuß': ('Fuß', FU, 'Gewachsener Knochen von der Ferse bis zum Ballen, mit zwei Drucksensoren.', D, (0, 0, 0)),
 'Seilanker Fuß': ('Seilanker', FU, 'Hier enden die vier Wadenseile. Mit einer Schraube lassen sie sich spannen.', D, (0, 0, 28)),
 'Sohle': ('Sohle', FU, 'Weiches TPU, damit der Fuß nicht rutscht.', D, (0, 0, -32)),
 'Kabelhalter': ('Kabelhalter', None, 'Kleine Ösen, am Knochen mitgedruckt. Das Kabel wird von der offenen Seite eingedrückt.', D, (0, 0, 0)),
 'Motorstecker': ('Motorstecker', None, 'XT30(2+2): zwei dicke Kontakte für Strom, zwei kleine für Daten.', ('Stecker XT30(2+2)', 3, .006), (0, 0, 0)),
 'Gerätestecker': ('Gerätestecker', None, 'Verbindet Kabel und Platine, damit sich jedes Teil einzeln ausbauen lässt.', ('Stecker', 2, .003), (0, 0, 0)),
}
ZF = dict(becken=(0, 0, 0), taille=(0, 0, 65), rumpf=(0, 0, 135), hals=(0, 0, 195), kopf=(0, 0, 250), kiefer=(0, 0, 250), s1=(0, 75, 135), s2=(0, 125, 125), oberarm=(0, 125, 60), elle=(0, 125, 5), unterarm=(0, 125, -50), hand=(0, 125, -105),
          h1=(0, 40, -45), h2=(0, 60, -85), oberschenkel=(0, 72, -130), unterschenkel=(0, 72, -190), kreuz=(0, 72, -225), fuss=(0, 72, -260))
PB, VB, SVT, WA = 'Knotenplatine Becken', 'Knotenplatine Bein', 'Stromverteiler', 'Wandler 12 V'; HS, ZM, ZS, DT = 'Vom Akku zu den Verteilern', 'Von den Verteilern zu den Motoren', 'Kleine Servos, 12 Volt', 'Daten und Bedienung'
KT = {
 'Akku': ('Akkukabel', HS, 'Bringt den ganzen Strom vom Akku zur Hauptsicherung.', ['Akku', SVT]),
 'Ladekabel': ('Ladekabel', HS, 'Von der Buchse am Rücken zur Schutzschaltung des Akkus.', ['Ladebuchse', SVT]),
 'Strom Becken': ('Strom zum Becken', HS, 'Läuft neben der Taillenachse hinunter und versorgt die Hüfte und beide Beine.', [SVT, PB]),
 'Rechner Strom': ('Strom zum Rechner', HS, '5 Volt für den Rechner.', [WA, 'Rechner']),
 'Beinkabel': ('Beinkabel', HS, 'Ein einziges Stromkabel geht über die Hüfte, nah an der Drehachse.', [PB, VB]),
 'Rumpf beugen': ('Kabel zum Rumpfmotor', ZM, 'Versorgt den Motor, der den Oberkörper aufrichtet.', [SVT, 'Motor Rumpf beugen']),
 'Taillenmotor': ('Kabel zum Taillenmotor', ZM, 'Versorgt den Motor, der den Oberkörper dreht.', [PB, 'Motor Rumpf drehen']),
 'Hüftmotor drehen': ('Kabel Hüfte drehen', ZM, 'Versorgt den Motor, der das Bein dreht.', [PB, 'Motor Huefte drehen']),
 'Hüftmotor seitlich': ('Kabel Hüfte seitlich', ZM, 'Versorgt den Motor, der das Becken gerade hält.', [PB, 'Motor Huefte seitlich']),
 'Motorkabel Hüfte': ('Kabel Hüfte vor', ZM, 'Vom Verteiler im Bein zum obersten Motor.', [VB, 'Motor Huefte vor']),
 'Motorkabel Knie': ('Kabel Knie', ZM, 'Vom Verteiler im Bein zum Kniemotor.', [VB, 'Motor Knie']),
 'Motorkabel Wade 1': ('Kabel Wade 1', ZM, 'Vom Verteiler im Bein zum ersten Wadenmotor.', [VB, 'Motor Wade 1']),
 'Motorkabel Wade 2': ('Kabel Wade 2', ZM, 'Vom Verteiler im Bein zum zweiten Wadenmotor.', [VB, 'Motor Wade 2']),
 'Armkabel': ('Armkabel', ZS, 'Eine Leitung für den ganzen Arm. Jeder Servo zweigt ab, so fließt durch seinen Stecker nur der eigene Strom.', [WA, 'Servo Schulter vor', 'Servo Schulter seitlich', 'Servo Oberarm drehen', 'Servo Ellbogen', 'Servo Unterarm drehen', 'Servo Greifen']),
 'Halsservos': ('Servokabel am Hals', ZS, 'Versorgt die beiden Servos für den Kopf.', ['Rechner', 'Servo Kopf drehen', 'Servo Kopf nicken']),
 'Rückenmark': ('Rückenmark', DT, 'Vier Datenleitungen vom Rechner zu allen großen Motoren.', ['Rechner', PB]),
 'Rechner Daten': ('Rechner an die Servos', DT, 'USB zum Adapter für die kleinen Servos.', ['Rechner', WA]),
 'Kamera': ('Kamerakabel', DT, 'Führt durch den Schädel und am Hals entlang zum Rechner.', ['Kamera', 'Rechner']),
 'Fußsensor': ('Fußsensorkabel', DT, 'Meldet, wie stark Ferse und Ballen auf den Boden drücken.', [VB, 'Fuß']),
 'Not-Aus': ('Leitung vom Not-Aus', DT, 'Öffnet den Hauptschalter. Reißt die Leitung, geht der Strom ebenfalls aus.', ['Not-Aus', SVT]),
}
FR = dict(kopf=KG, kiefer=KG, hals=KG, rumpf=KB, taille=HU, becken=HU, h1=HU, h2=HU, s1=SU, s2=SU, oberarm=AR, elle=AR, unterarm=AR, oberschenkel=BE, unterschenkel=BE, kreuz=FU, fuss=FU)
KOSTEN = {'Rechner und CAN-Adapter': 266, 'Akku': 90, 'Verteiler, Wandler, Sicherungen': 105, 'Ladegerät und Buchse': 45, 'Lager, Wellen, Schrauben': 130, 'Seil und Gummi': 40, 'Kabel und Stecker': 80, 'Lagesensor und Kamera': 60, 'Not-Aus und Fußsensoren': 30}
if __name__ == '__main__':
    M = json.load(open(MINI+'/build/modell.json', encoding='utf8')); Z = np.load(MINI+'/build/modell.npz'); RHO = dict(knochen=1.27e-3, schwarz=1.27e-3, blau=1.27e-3, stahl=7.85e-3*.55, gummisohle=1.2e-3); FUELL = dict(kopf=.40, kiefer=.55, hals=.8); g, gd, seite = {}, {}, {}
    KF = {q['name'].split(' ', 1)[-1] if q['name'][:5] in ('Motor', 'Servo') else q['name']: q['kg'] for q in json.load(open(MINI+'/build/kauf.json', encoding='utf8'))['teile']}
    for t in M['teile']:
        n = t['teil']; seite.setdefault(n, t['seite']); g.setdefault(n, 0.); gd.setdefault(n, 0.)
        if t['mat'] in RHO and (t['layer'] != 'servo' or t['mat'] in ('blau', 'stahl')): w = trimesh.Trimesh(Z[f"v{t['i']}"], Z[f"f{t['i']}"], process=False).volume*RHO[t['mat']]*FUELL.get(t['frame'], 1.); g[n] += w; gd[n] += w*(t['mat'] != 'stahl')
    fehl = set(g) ^ set(T); assert not fehl, fehl; out = {}
    for n, (name, reg, zweck, art, weg) in T.items():
        o = dict(n=name, r=reg, z=zweck, paar=seite[n] == 'L', weg=weg if isinstance(weg, dict) else {'*': weg})
        if art in MO: o.update(h=f'Kaufteil, {MO[art][0]}', g=MO[art][1], eur=MO[art][2], stk=1)
        elif art == D: o.update(h='Gedruckt aus TPU' if n == 'Sohle' else 'Gedruckt aus PETG', g=max(1, round(gd[n])), eur=round(gd[n]/1000*22*1.3, 1))
        elif art == S: o.update(h='Stahlteil, zugekauft oder gedreht', g=max(1, round(g[n])))
        else:
            kgw = art[2] or KF.get(n); o.update(h=f'Kaufteil, {art[0]}' if 'Eigene' not in art[0] else art[0], eur=art[1], **(dict(g=round(kgw*1000)) if kgw else {}))
        out[n] = o
    ids = {k['id'] for k in M['kabel']}; assert ids == set(KT), ids ^ set(KT); st = json.load(open(MINI+'/sim/k_strom.json', encoding='utf8')) if os.path.exists(MINI+'/sim/k_strom.json') else {}; kab = []
    for i, (name, gr, zweck, an) in KT.items():
        k = next(k for k in M['kabel'] if k['id'] == i); assert all(a in T for a in an), an
        kab.append(dict(id=i, n=name, g=gr, z=zweck, an=an, paar=k['seite'] == 'L', bau=k['aufbau'], mat=k['mat'], cm=round(k['laenge']/10), frei=len(k['info']), biege=min((x['biege'] for x in k['info']), default=None), **({'strom': st[i]} if i in st else {})))
    json.dump(dict(teile=out, frames=ZF, bereich=FR, kabel=kab), open(MINI+'/build/teile.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    zw = lambda n: 2 if out[n]['paar'] else 1; pd = sum(o['g']*zw(n) for n, o in out.items() if o['h'].startswith('Gedruckt')); nm = {t: sum(zw(n) for n, a in T.items() if a[3] == t) for t in MO}; ko = {'14 EduLite 05': nm[E5]*MO[E5][2], '14 ST3215': nm[SV]*MO[SV][2], **KOSTEN, 'Filament': round(pd/1000*22*1.3/5+.5)*5}
    assert nm == {E5: 14, SV: 14}, nm; json.dump(dict(posten=ko, summe=sum(ko.values()), druck_kg=pd/1000, kabel_m=sum(k['cm']*(2 if k['paar'] else 1) for k in kab)/100, teile_druck=sum(zw(n) for n, o in out.items() if o['h'].startswith('Gedruckt'))), open(MINI+'/build/kosten.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print(len(out), 'Bauteile beschrieben; gedruckt', round(pd/1000, 2), 'kg;', ko, 'zusammen', sum(ko.values()), 'EUR')
