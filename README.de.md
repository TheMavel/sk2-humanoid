# SK-2: humanoides Roboterskelett zum Drucken, mit Seilen als Sehnen

![SK-2 und SK-2 Mini tanzen nebeneinander in der Simulation](media/hero.gif)

> [!WARNING]
> **Noch nicht gedruckt.** Ich habe keinen der beiden Roboter gedruckt oder gebaut. Alle Bilder und Videos sind gerendert, alle Zahlen gerechnet oder simuliert. Das hier ist ein Datensatz zum Weiterbauen, kein fertiger Bausatz. Rechne damit, dass du Teile ändern musst.

**[3D-Modell im Browser öffnen](https://themavel.github.io/sk2-humanoid/)**: drehen, zerlegen, aufschneiden und alle simulierten Bewegungen abspielen.

**[Bauanleitung mit Einkaufsliste](https://themavel.github.io/sk2-humanoid/build.html)** (Englisch): je Körperteil, was du kaufst, druckst und in welcher Reihenfolge du baust.

| | [SK-2 Mini](sk2-mini/) | [SK-2](sk2/) |
|---|---|---|
| Größe | 90 cm | 1,70 m |
| Gewicht (gerechnet) | 8,1 kg | 22,6 kg |
| Motoren | 28 | 41 |
| Druckteile | 147 | 167 |
| Druck (Slicer-Schätzung) | 10 Platten, rund 100 h, 2,3 kg PETG | 23 Platten, rund 310 h, 9,5 kg PETG |
| Teileliste | rund 2.500 € | rund 6.050 € |
| Gehtempo (simuliert) | 0,49 m/s | 0,75 m/s |

Ersatzteile, Versand und Werkzeug sind nicht eingerechnet. Beim Mini rechne ich mit insgesamt 3.000 bis 3.300 €.

## Die Challenge

Nimm die Daten, druck sie, mach sie kaputt, reparier sie, mach sie besser.

1. Ein Teil drucken. Gut zum Anfangen: der [Schädel vom Mini](sk2-mini/skull/), rund 9 Stunden, 180 g, keine Schrauben
2. Ein Bein oder einen Arm ohne Motoren bauen und an den Seilen ziehen
3. Motoren in ein Bein oder einen Arm setzen
4. Den ganzen Roboter zum Stehen bringen
5. Ihn gehen lassen

**Du hast etwas gedruckt? [Zeig es hier](https://github.com/TheMavel/sk2-humanoid/issues/new?template=build_report.yml).** Ich würde es sehr gerne sehen, auch wenn es schiefgegangen ist.

## Was hier liegt

- `sk2-mini/` und `sk2/`: Bambu-Projekte für den ganzen Roboter und je Körperteil, STL in Drucklage, Einkaufslisten je Körperteil, URDF für die eigene Simulation
- `docs/`: [Bauen](docs/building.md), [Konstruktion](docs/design.md), [Simulation](docs/simulation.md) auf Englisch
- `source/`: Python-Quellcode von CAD und Simulation, Kommentare auf Deutsch

ZIP-Dateien und Trailer gibt es unter [Releases](https://github.com/TheMavel/sk2-humanoid/releases). Die vollständige Beschreibung steht in der [englischen README](README.md).

## Was noch fehlt

Schraublöcher an vielen Seilscheiben und Halterungen, Seilspanner, Schaltpläne und Firmware. Echte Reibung, echtes Spiel und die Festigkeit gedruckter Schichten kennt noch niemand. Genau hier kannst du helfen.

## Sicherheit

Die Akkus haben 43 V, und die Beinmotoren können Finger quetschen oder brechen. Baue eine Sicherung und einen Not-Aus ein, halte die Hände von den Seilen fern und sichere den Roboter vor dem ersten Einschalten mit einem Seil von oben. Bei Not-Aus sackt er zusammen. Du baust und betreibst ihn auf eigenes Risiko.

## Lizenz

[CC BY-NC-SA 4.0](LICENSE.md): nachbauen, verändern und teilen ist erlaubt. Nenne TheMavel mit Link auf diese Seite, teile deine Version unter derselben Lizenz und verkaufe sie nicht.
