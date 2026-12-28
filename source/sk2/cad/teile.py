"""Stueckliste fuer die Ansicht: je Bauteil Name, Zweck, Herkunft, Gewicht, Preis und Weg beim Zerlegen.  python -X utf8 teile.py -> build/teile.json"""
import json, os, sys, numpy as np, trimesh
HIER = os.path.dirname(os.path.abspath(__file__)); SK2 = os.path.dirname(HIER); sys.path[:0] = [os.path.join(SK2, 'sim')]
import plan2
KG, KB, SU, AR, HA, HU, BE, FU = 'Kopf und Hals', 'Brustkorb', 'Schulter', 'Arm', 'Hand', 'Becken und Hüfte', 'Bein', 'Fuß'
D, S = 'druck', 'stahl'; M0, M2, SV = 'RS00', 'RS02', 'M'
FI = {'hand': (0, 0, 0), **{f'f{i}{g}': (0, 0, -22*(j+1)) for i in (1, 2, 3, 4) for j, g in enumerate('abc')}, **{f'd{g}': (0, 0, -18*(j+1)) for j, g in enumerate('abc')}}      # Fingerglieder ziehen sich beim Zerlegen laengs auseinander
# Name im Modell: (Anzeige, Bereich, Zweck, Herkunft, Weg beim Zerlegen in mm im Koerperteil; je Frame, wenn verschieden)
T = {
 'Becken': ('Becken', HU, 'Trägt den Oberkörper und gibt sein Gewicht an beide Beine weiter. Hier sitzen die Motoren, die Rumpf und Beine drehen.', D, (0, 0, 0)),
 'Motor Rumpf drehen': ('Motor Rumpf drehen', HU, 'Dreht den Oberkörper nach links und rechts. Sitzt genau auf der Drehachse, deshalb ohne Seil.', M0, (0, 0, 75)),
 'Platinen im Becken': ('Zwei Platinen im Becken', HU, 'Steuern je ein Bein, die linke dazu die Taille. Jede Leitung zu den Motoren hat hier ihre eigene Sicherung.', ('Eigene Platine', 20, .15), (130, 0, 0)),
 'Taillengelenk': ('Taillengelenk', HU, 'Verbindet Becken und Brustkorb. Unten dreht es, oben beugt es.', D, (0, 0, 0)),
 'Seilscheibe Rumpf beugen': ('Seilscheiben Rumpf beugen', HU, 'Kleine Scheibe am Motor, große am Gelenk. Das verdreifacht die Kraft.', D, (0, 80, 0)),
 'Achsen und Kappen Taille': ('Achse der Taille', HU, 'Stahlwelle, um die sich der Oberkörper vorbeugt.', S, (0, 150, 0)),
 'Brustkorb': ('Brustkorb', KB, 'Der größte Knochen. Trägt Akku, Rechner, Schultermotoren und leitet alles in die Taille.', D, (0, 0, 0)),
 'Motor Rumpf beugen': ('Motor Rumpf beugen', KB, 'Richtet den Oberkörper auf und hält ihn beim Vorbeugen.', M2, (0, -130, 0)),
 'Akku': ('Akku', KB, '12 Zellen in Reihe, 2 parallel: 43,2 V und 432 Wh. Reicht rechnerisch für knapp zwei Stunden Gehen oder gut drei Stunden Stehen. Lässt sich nach vorn herausziehen, sobald das Brustbein ab ist.', ('Zellen und Schutzschaltung', 200, 1.75), (200, 0, -20)),
 'Rechner': ('Rechner', KB, 'Raspberry Pi 5 mit CAN-Adapter. Rechnet das Gleichgewicht und schickt 500-mal je Sekunde Befehle an die Platinen.', ('Raspberry Pi 5 und CAN-Adapter', 266, .25), (200, 0, 40)),
 'Stromverteiler': ('Stromverteiler', KB, 'Hauptsicherung, sanftes Einschalten und Not-Abschaltung. Beim Bremsen speisen die Motoren Strom zurück, ein Bremswiderstand verheizt den Überschuss.', ('Eigener Aufbau', 60, .18), (200, -70, 40)),
 'Spannungswandler': ('Spannungswandler', KB, 'Macht aus 43 V die 5 V für den Rechner und 12 V für die Halsservos.', ('Zwei Wandlermodule', 30, .15), (200, 70, 40)),
 'Not-Aus': ('Not-Aus', KB, 'Ein Schlag darauf trennt alle Motoren vom Akku. Der Rechner läuft weiter. Sitzt im Nacken, damit man ihn von hinten erreicht.', ('Pilztaster', 15, .04), (-190, 0, 50)),
 'Gummifeder Rücken': ('Rückenfeder', KB, 'Gummibänder, die beim Aufrichten helfen.', ('Gummiband', 5, None), (-110, 0, 0)),
 'Rippen und Brustbein': ('Rippen und Brustbein', KB, 'Schützen Akku und Rechner. Tragen fast keine Last und sind deshalb dünn. Zum Akkuwechsel abschraubbar.', D, (330, 0, 0)),
 'Motor Schulter vor': ('Motor Schulter vor', SU, 'Hebt den Arm nach vorn und hinten. Sitzt in der Brust, damit der Arm leicht bleibt.', M0, (-190, 30, -60)),
 'Seilscheibe Schulter vor': ('Seilscheiben Schulter vor', SU, 'Kleine Scheibe am Motor, große auf der Hohlachse. Verdoppelt die Kraft.', D, dict(rumpf=(0, 60, -60), s1=(0, -40, 0))),
 'Schultergürtel': ('Schlüsselbein und Schulterblatt', SU, 'Ein Knochen von Brustbein über das Schulterdach bis zum Rücken. Hält das Schultergelenk von oben.', D, (0, 50, 140)),
 'Schrauben Schultergürtel': ('Schrauben am Schultergürtel', SU, 'Sieben Schrauben M5 je Seite.', S, (0, 50, 200)),
 'Schneckenscheibe Armfeder': ('Schneckenscheibe', SU, 'Rollt das Seil der Armfeder so auf, dass sie immer passend zum Armgewicht zieht.', D, (-110, 30, -110)),
 'Achsen und Kappen Brustkorb': ('Achsen der Armfeder', SU, 'Halten Feder und Schneckenscheibe.', S, (-110, 30, -110)),
 'Motor Schulter seitlich': ('Motor Schulter seitlich', SU, 'Hebt den Arm zur Seite. Sein Seil läuft durch die hohle Schulterachse in die Gelenkkugel.', M0, (-190, 40, 60)),
 'Seilscheibe Schulter seitlich': ('Seilscheibe Schulter seitlich', SU, 'Wickelt das Seil, das durch die Hohlachse geht.', D, (-95, 40, 60)),
 'Kreuzrollenlager Schulter': ('Kreuzrollenlager', SU, 'Trägt das ganze Armgewicht und lässt die Hohlachse leicht drehen. 30 × 55 × 10 mm.', ('Kreuzrollenlager', 45, .12), (0, 50, 0)),
 'Hohlachse Schulter': ('Hohlachse', SU, 'Hohles Stahlrohr als Schulterachse. Innen laufen zwei Seile und das Armkabel.', S, (0, -95, 0)),
 'Schulterjoch': ('Schulterjoch', SU, 'Greift wie eine Gabel um die Gelenkkugel. Im hinteren Bügel steckt der Kanal für das Armkabel.', D, (0, 0, 0)),
 'Umlenkrollen Schulter': ('Umlenkrollen', SU, 'Zwei kleine Rollen leiten das Seil aus der Achse in die Rille der Kugel.', S, (70, 0, 0)),
 'Achsen und Kappen Schulter': ('Achse der Gelenkkugel', SU, 'Um sie schwenkt der Arm zur Seite.', S, (120, 0, 0)),
 'Schulterkugel': ('Gelenkkugel', SU, 'Das Seil liegt in ihrer Rille und schwenkt sie. Darunter hängt der ganze Arm.', D, (0, 0, 0)),
 'Deltakäfig': ('Deltakäfig', SU, 'Umschließt den Motor, der den Arm dreht, und verbindet ihn mit der Kugel.', D, (0, 0, -55)),
 'Motor Oberarm drehen': ('Motor Oberarm drehen', SU, 'Dreht den Arm um seine Längsachse, ganz ohne Seil.', M0, (0, 0, -135)),
 'Oberarm': ('Oberarm', AR, 'Zwei Röhren im Knochen führen die Ellbogenseile. Außen klemmt das Armkabel.', D, (0, 0, 0)),
 'Achsen und Kappen Oberarm': ('Deckel und Welle am Oberarm', AR, 'Verbinden den Oberarm mit dem Motor darüber und lagern die Seilscheibe.', S, (0, 0, 40)),
 'Motor Ellbogen': ('Motor Ellbogen', AR, 'Beugt und streckt den Arm. Sitzt möglichst weit oben.', M0, (0, -100, 0)),
 'Seilscheibe Ellbogen': ('Seilscheiben Ellbogen', AR, 'Verdoppeln die Kraft des Motors am Ellbogen.', D, (0, 70, 0)),
 'Ellbogenteil': ('Ellbogenteil', AR, 'Dreht sich im Ellbogen und trägt die Schelle, in der sich der Unterarm dreht. Das Armkabel läuft genau durch die Drehachse.', D, (0, 0, 0)),
 'Achsen und Kappen Ellbogen': ('Achse des Ellbogens', AR, 'Stahlwelle durch Oberarm und Ellbogenteil.', S, (0, -90, 0)),
 'Unterarm': ('Unterarm', AR, 'Hält acht Servos und führt alle Fingerseile zum Handgelenk.', D, (0, 0, 0)),
 'Servo Unterarm drehen': ('Servo Unterarm drehen', AR, 'Zieht sich an einem festen Ring am Ellbogen herum.', SV, (-95, 0, 0)),
 'Servo Handgelenk': ('Zwei Servos fürs Handgelenk', AR, 'Ziehen gemeinsam zum Beugen und gegeneinander zum Kippen.', (SV, 2), (-95, 0, 0)),
 'Servo Daumen beugen': ('Servo Daumen beugen', AR, 'Schließt den Griff.', SV, (-95, 0, 0)), 'Servo Zeigefinger': ('Servo Zeigefinger', AR, 'Beugt und streckt den Zeigefinger.', SV, (-95, 0, 0)),
 'Servo Ring- und Kleinfinger': ('Servo Ring- und Kleinfinger', AR, 'Zieht beide Finger mit einem Seil.', SV, (-95, 0, 0)), 'Servo Mittelfinger': ('Servo Mittelfinger', AR, 'Beugt und streckt den Mittelfinger.', SV, (-95, 0, 0)), 'Servo Daumen gegenueber': ('Servo Daumen gegenüber', AR, 'Stellt den Daumen den Fingern gegenüber.', SV, (-95, 0, 0)),
 'Servoträger': ('Servoträger', AR, 'Platte, auf der alle acht Servos verschraubt sind. Als Ganzes herausnehmbar.', D, (-45, 0, 0)),
 'Handplatine': ('Handplatine', AR, 'Macht aus 43 V die 12 V für die acht Servos und gibt die Befehle weiter.', ('Eigene Platine', 20, .03), (0, -80, 0)),
 'Kopf': ('Kopf', KG, 'Schale mit zwei Kameras. Der Rechner sitzt in der Brust, damit der Kopf leicht bleibt.', D, (0, 0, 0)),
 'Achsen und Kappen Kopf': ('Achsen am Kiefer', KG, 'Lagern den Kiefer.', S, (0, 50, 0)),
 'Hals': ('Hals', KG, 'Säule mit Kugelgelenk. Drei Seile halten sie wie einen Zeltmast.', D, (0, 0, 0)),
 'Servo Kopf': ('Drei Servos für den Kopf', KG, 'Je nachdem, welches Seil zieht, dreht, nickt oder neigt sich der Kopf.', (SV, 3), (-120, 0, 60)),
 'Hand': ('Hand', HA, 'Vier Finger mit je drei Gliedern und ein Daumen. Alle Seile laufen innen.', D, FI),
 'Achsen und Kappen Hand': ('Achsen der Finger', HA, 'Kurze Stahlstifte in jedem Fingergelenk.', S, {k: (v[0]+26, v[1], v[2]) for k, v in FI.items()}),
 'Motor Huefte drehen': ('Motor Hüfte drehen', HU, 'Dreht das Bein um seine Längsachse. Sitzt direkt auf der Achse.', M0, (0, 0, 115)),
 'Hüftgelenk oben': ('Hüftgelenk, oberes Teil', HU, 'Hängt drehbar im Becken und trägt den Motor für die Seitbewegung.', D, (0, 0, 0)),
 'Achsen und Kappen Hüfte': ('Achsen der Hüfte', HU, 'Zwei gekreuzte Stahlwellen. Um sie schwingt das Bein nach vorn und zur Seite.', S, dict(h1=(0, 0, 60), h2=(100, 0, 0))),
 'Motor Huefte seitlich': ('Motor Hüfte seitlich', HU, 'Hält das Becken gerade, wenn nur ein Fuß steht.', M2, (-120, 0, 0)),
 'Seilscheibe Huefte seitlich': ('Seilscheiben Hüfte seitlich', HU, 'Machen aus der Motorkraft das Zweieinhalbfache.', D, (-60, 0, 0)),
 'Hüftgelenk unten': ('Hüftgelenk, unteres Teil', HU, 'Kreuzstück zwischen Hüfte und Oberschenkel.', D, (0, 0, 0)),
 'Seilscheibe Huefte vor': ('Seilscheiben Hüfte vor', HU, 'Der Motor im Oberschenkel zieht sich an der großen Scheibe entlang und hebt so das Bein.', D, (0, -75, 0)),
 'Oberschenkel': ('Oberschenkel', BE, 'Trägt vier Motoren. Je weiter oben sie sitzen, desto leichter schwingt das Bein.', D, (0, 0, 0)),
 'Motor Huefte vor': ('Motor Hüfte vor', BE, 'Schwingt das Bein nach vorn und trägt beim Gehen am meisten.', M2, (0, 105, 0)),
 'Motor Knie': ('Motor Knie', BE, 'Beugt und streckt das Knie.', M2, (0, 105, 0)),
 'Seilscheibe Knie': ('Seilscheibe Knie', BE, 'Treibt das Ringseil, das um den Schienbeinkopf läuft.', D, (0, -70, 0)),
 'Motor Wade 1': ('Motor Wade 1', BE, 'Zieht eines der zwei gekreuzten Seile zum Fuß.', M0, (0, -115, 0)), 'Motor Wade 2': ('Motor Wade 2', BE, 'Zieht das andere der zwei gekreuzten Seile zum Fuß.', M0, (0, -115, 0)),
 'Seilscheibe Wade': ('Seilscheiben Wade', BE, 'Am Knie werden die Wadenseile einmal umgelenkt, damit das Kniebeugen den Fuß nicht mitzieht.', D, (0, 85, 0)),
 'Achsen und Kappen Knie': ('Achse des Knies', BE, 'Stahlwelle durch Oberschenkel und Schienbein.', S, (0, 150, 0)),
 'Unterschenkel': ('Unterschenkel', BE, 'Ganz ohne Motor. Hohl gewachsen, vier Seile laufen außen zum Fuß.', D, (0, 0, 0)),
 'Achsen und Kappen Knöchel': ('Wellen an Knie und Knöchel', BE, 'Lagern den Unterschenkel oben und unten.', S, (0, 80, 0)),
 'Kreuzgelenk Knöchel': ('Kreuzgelenk am Knöchel', FU, 'Zwei gekreuzte Wellen. Der Fuß kann nicken und kippen.', S, (0, 0, 0)),
 'Fuß': ('Fuß', FU, 'Gewachsener Knochen von der Ferse bis zum Ballen, mit zwei Drucksensoren.', D, (0, 0, 0)),
 'Seilanker Fuß': ('Seilanker', FU, 'Hier enden die vier Wadenseile. Mit einer Schraube lassen sie sich spannen.', D, (0, 0, 45)),
 'Sohle': ('Sohle', FU, 'Weiches TPU, damit der Fuß nicht rutscht.', D, (0, 0, -55)),
 'Gleitröhrchen': ('Gleitröhrchen', HA, 'Durchsichtige PTFE-Röhrchen, in denen die Seile laufen.', ('PTFE-Schlauch', 10, None), (0, 0, 0)),
 'Kabelhalter': ('Kabelhalter', None, 'Kleine Ösen, am Knochen mitgedruckt. Das Kabel wird von der offenen Seite eingedrückt.', D, (0, 0, 0)),
 'Motorstecker': ('Motorstecker', None, 'XT30(2+2): zwei dicke Kontakte für Strom, zwei kleine für Daten. Das Kabel kommt an und geht gleich zum nächsten Motor weiter.', ('Stecker XT30(2+2)', 3, .006), (0, 0, 0)),
 'Gerätestecker': ('Gerätestecker', None, 'Verbindet Kabel und Platine, damit sich jedes Teil einzeln ausbauen lässt.', ('Stecker', 2, .004), (0, 0, 0)),
}
for i, (was, m) in enumerate((('Hals und Kopf', 'Steuert die drei Servos für den Kopf.'), ('linker Arm', 'Steuert den linken Arm mit vier Motoren und der Hand.'), ('rechter Arm', 'Steuert den rechten Arm mit vier Motoren und der Hand.'), ('Rumpf', 'Steuert den Motor zum Beugen und trägt den Lagesensor, das Gleichgewichtsorgan.')), 1):
    T[f'Wirbel {i}'] = (f'Wirbel {i}', KB, f'Gehäuse für die Platine „{was}“, von hinten zugänglich.', D, (-70, 0, 0)); T[f'Platine Wirbel {i}'] = (f'Platine {was}', KB, m+' Jede Leitung hat hier ihre eigene Sicherung.', ('Eigene Platine', 10, .035), (-165, 0, 0))
ZF = dict(becken=(0, 0, 0), taille=(0, 0, 110), rumpf=(0, 0, 230), hals=(0, 0, 330), kopf=(0, 0, 430), kiefer=(0, 0, 430), s1=(0, 130, 230), s2=(0, 230, 230), oberarm=(0, 230, 60), elle=(0, 230, -40), unterarm=(0, 230, -110), hand=(0, 230, -200),
          h1=(0, 70, -70), h2=(0, 110, -140), oberschenkel=(0, 130, -210), unterschenkel=(0, 130, -310), kreuz=(0, 130, -370), fuss=(0, 130, -430))      # Wege der Koerperteile beim Zerlegen, Koerperachsen
P4 = [f'Platine Wirbel {i}' for i in (1, 2, 3, 4)]; PB = 'Platinen im Becken'
# Kabel: Anzeige, Gruppe, Aufgabe, verbundene Teile (in der Reihenfolge des Weges), Zeile der Stromrechnung (sim/strom.py)
HS, ZM, DT = 'Vom Akku zu den Platinen', 'Von den Platinen zu den Motoren', 'Daten und Bedienung'
KT = {
 'Akku': ('Akkukabel', HS, 'Bringt den ganzen Strom vom Akku zur Hauptsicherung.', ['Akku', 'Stromverteiler'], 'Akku'),
 'Strom Becken': ('Strom zum Becken', HS, 'Läuft außen am Brustkorb hinunter, über die Taille und versorgt beide Beine.', ['Stromverteiler', PB], 'Strom zum Becken'),
 'Strom Wirbelsäule': ('Strom in der Wirbelsäule', HS, 'Steigt hinter den Wirbeln hoch. Jede Platine zapft ihn an.', ['Stromverteiler', *P4[::-1]], 'Strom in der Wirbelsäule'),
 'Wandler Strom': ('Strom zum Spannungswandler', HS, 'Speist den Wandler. Er sitzt vor dem Not-Aus, damit der Rechner immer weiterläuft.', ['Stromverteiler', 'Spannungswandler'], None),
 'Rechner Strom': ('Strom zum Rechner', HS, '5 Volt für den Rechner.', ['Spannungswandler', 'Rechner'], None),
 'Beinkabel': ('Beinkabel', ZM, 'Ein einziges Stromkabel geht über die Hüfte. Danach läuft es von Motor zu Motor.', [PB, 'Motor Huefte vor', 'Motor Knie', 'Motor Wade 1', 'Motor Wade 2'], 'Bein, Hüfte bis Wade'),
 'Hüftkabel': ('Hüftkabel', ZM, 'Versorgt die beiden Motoren, die das Bein drehen und zur Seite halten.', [PB, 'Motor Huefte drehen', 'Motor Huefte seitlich'], 'Hüftgelenk'),
 'Taillenkabel': ('Taillenkabel', ZM, 'Versorgt den Motor, der den Oberkörper dreht.', [PB, 'Motor Rumpf drehen'], 'Taille'),
 'Rumpf beugen': ('Kabel zum Rumpfmotor', ZM, 'Versorgt den Motor, der den Oberkörper aufrichtet.', [P4[3], 'Motor Rumpf beugen'], 'Rumpf beugen'),
 'Armkabel links, Anfang': ('Armkabel links, Anfang', ZM, 'Von der Wirbelsäule zum ersten Schultermotor.', [P4[1], 'Motor Schulter seitlich'], 'Arm'),
 'Armkabel rechts, Anfang': ('Armkabel rechts, Anfang', ZM, 'Von der Wirbelsäule zum ersten Schultermotor.', [P4[2], 'Motor Schulter seitlich'], 'Arm'),
 'Armkabel': ('Armkabel', ZM, 'Ein Kabel für den ganzen Arm. Es geht durch die Hohlachse der Schulter, durch den hinteren Bügel des Jochs und unten genau durch die Drehachse des Unterarms. So verdreht es sich, statt zu knicken.', ['Motor Schulter seitlich', 'Motor Schulter vor', 'Hohlachse Schulter', 'Motor Oberarm drehen', 'Motor Ellbogen', 'Handplatine'], 'Arm'),
 'Handservos': ('Servokabel der Hand', ZM, 'Verbindet die acht Servos im Unterarm der Reihe nach, 12 Volt.', ['Handplatine', 'Servo Unterarm drehen', 'Servo Handgelenk', 'Servo Zeigefinger', 'Servo Mittelfinger', 'Servo Ring- und Kleinfinger', 'Servo Daumen beugen', 'Servo Daumen gegenueber'], None),
 'Halsservos': ('Servokabel am Hals', ZM, 'Versorgt die drei Servos für den Kopf, 12 Volt.', [P4[0], 'Servo Kopf'], None),
 'Rückenmark': ('Rückenmark', DT, 'Die Datenleitung verbindet alle sechs Platinen. Über sie kommen alle Befehle und alle Messwerte.', [*P4, PB], None),
 'Rechner Daten': ('Rechner ans Rückenmark', DT, 'Hier speist der Rechner seine Befehle ein.', ['Rechner', P4[2]], None),
 'Kamera': ('Kamerakabel', DT, 'Führt durch den Schädel und am Hals entlang zum Rechner. Je Auge eines.', ['Kopf', 'Rechner'], None),
 'Fußsensor': ('Fußsensorkabel', DT, 'Meldet, wie stark Ferse und Ballen auf den Boden drücken.', [PB, 'Fuß'], None),
 'Not-Aus': ('Leitung vom Not-Aus', DT, 'Öffnet den Hauptschalter. Reißt die Leitung, geht der Strom ebenfalls aus.', ['Not-Aus', 'Stromverteiler'], None),
}
FR = dict(kopf=KG, kiefer=KG, hals=KG, rumpf=KB, taille=HU, becken=HU, h1=HU, h2=HU, s1=SU, s2=SU, oberarm=AR, elle=AR, unterarm=AR, oberschenkel=BE, unterschenkel=BE, kreuz=FU, fuss=FU)      # Bereich je Koerperteil fuer Halter und Stecker
MO = {M0: 'RobStride 00', M2: 'RobStride 02', SV: 'Feetech ST3215'}
if __name__ == '__main__':
    M = json.load(open(SK2+'/build/modell.json', encoding='utf8')); Z = np.load(SK2+'/build/modell.npz'); RHO = dict(knochen=1.27e-3, schwarz=1.27e-3, blau=1.27e-3, stahl=7.85e-3*.55, gummisohle=1.2e-3); FUELL = dict(kopf=.40, kiefer=.55, hals=.8); g, seite, fr = {}, {}, {}
    for t in M['teile']:
        n = t['teil']; seite.setdefault(n, t['seite']); fr.setdefault(n, set()).add(t['frame']); g.setdefault(n, 0.)
        if t['mat'] in RHO and (t['layer'] != 'servo' or t['mat'] in ('blau', 'stahl')): g[n] += trimesh.Trimesh(Z[f"v{t['i']}"], Z[f"f{t['i']}"], process=False).volume*RHO[t['mat']]*FUELL.get(t['frame'], 1.)
    fehl = set(g) ^ set(T); assert not fehl, fehl; out = {}
    for n, (name, reg, zweck, art, weg) in T.items():
        a = art[0] if isinstance(art, tuple) and art[0] in MO else art; k = art[1] if isinstance(art, tuple) and art[0] in MO else 1; o = dict(n=name, r=reg, z=zweck, paar=seite[n] == 'L', weg=weg if isinstance(weg, dict) else {'*': weg})
        if a in MO: o.update(h=f'Kaufteil, {MO[a]}', g=round(plan2.MOTOR[a]['kg']*1000*k), eur=plan2.MOTOR[a]['eur']*k, stk=k)
        elif a == D: o.update(h='Gedruckt aus TPU' if n == 'Sohle' else 'Gedruckt aus PETG', g=round(g[n]), eur=round(g[n]/1000*22*1.3, 1))
        elif a == S: o.update(h='Stahlteil, zugekauft oder gedreht', g=round(g[n]))
        else: o.update(h=f'Kaufteil, {a[0]}' if 'Eigene' not in a[0] else a[0], eur=a[1], **(dict(g=round(a[2]*1000)) if a[2] else {}))
        out[n] = o
    ST = {l['name']: l for l in json.load(open(SK2+'/sim/k_strom.json', encoding='utf8'))['leitungen']}; ids = {k['id'] for k in M['kabel']}; assert ids == set(KT), ids ^ set(KT); kab = []
    for i, (name, gr, zweck, an, lt) in KT.items():
        k = next(k for k in M['kabel'] if k['id'] == i); assert all(a in T for a in an), an; l = ST.get(lt); lo = [x for x in k['info']]
        kab.append(dict(id=i, n=name, g=gr, z=zweck, an=an, paar=k['seite'] == 'L', bau=k['aufbau'], mat=k['mat'], cm=round(k['laenge']/10), frei=len(lo), biege=min((x['biege'] for x in lo), default=None), **({'rueck': 1} if i == 'Fußsensor' else {}), **({'strom': {q: l[q] for q in ('eff', 'max', 'voll', 'sicherung', 'abfall_voll')}} if l else {})))
    json.dump(dict(teile=out, frames=ZF, bereich=FR, kabel=kab), open(SK2+'/build/teile.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0); print(len(out), 'Bauteile beschrieben'); pd = sum(o['g']*(2 if o['paar'] else 1) for o in out.values() if o['h'].startswith('Gedruckt'))
    print('Gedruckt zusammen', round(pd/1000, 2), 'kg; Kabelhalter', out['Kabelhalter']['g'], 'g je Seite, dazu mittig')
