# Source code

Python scripts that draw, check, simulate and export both robots. Comments, part names and output are in German. The code grew with the project and is dense. The exported files do not need it.

```
cad/        geometry helpers shared by both robots
sk2/cad/    SK-2: bones, model, cables, checks, STL and URDF export
sk2/sim/    motors and joints (plan2.py), dynamics, controller, motions
mini/cad/   SK-2 Mini: all dimensions (masse.py), bones, model, skull, plates
mini/sim/   SK-2 Mini in the simulation
blender/    pictures and film scenes
*/build/    grown bones (wuchs_*.npz), building spaces (raum_*.npz) and results of the checks
```

## Setup

Tested with Python 3.13 on Windows.

```
pip install -r source/requirements.txt
```

Start every script inside its own folder. Without `KOERPER` the shared scripts in `sk2/` work on SK-2. For the Mini, set `KOERPER` to the full path of `source/mini`.

## Typical steps

| Goal | Command | Folder |
|---|---|---|
| Build the SK-2 model | `python -X utf8 koerper2.py` | `sk2/cad` |
| Build the Mini model | `python -X utf8 koerper.py` | `mini/cad` |
| Grow a bone again (minutes each) | `python -X utf8 knochen.py becken 30` | `sk2/cad` or `mini/cad` |
| Route the cables | `OHNE_KABEL=1` with the model script, then `MODELL=modell_roh python -X utf8 kabel.py` | `sk2/cad` |
| Check collisions and ropes | `python -X utf8 pruefen.py kollision` or `seile` | `sk2/cad` |
| Strength of a finished bone | `FERTIG=1 python -X utf8 fest.py becken` | `sk2/cad` |
| Export STL files | `python -X utf8 druckdaten.py schreiben` | `sk2/cad` |
| Export the URDF | `python -X utf8 urdf.py` | `sk2/cad` |
| Check the physics | `python -X utf8 pruef_dyn.py` | `sk2/sim` |
| Simulate motions of SK-2 | `python -X utf8 bewegung.py alle` | `sk2/sim` |
| Simulate the Mini | `python -X utf8 klein.py gang` or `bew`, `stoss`, `fehler` | `mini/sim` |

`sk2/sim/plan2.py` is the only source for motors, joints and gear ratios of SK-2. `mini/cad/masse.py` is the only source for the dimensions of the Mini.

## External programs

- **Blender** for pictures and films: set `BLENDER` to the program file.
- **Bambu Studio** for the plates: see `mini/cad/bambu.py`. You need your own presets, exported as JSON.
- The name plate of the skull uses the Windows font Bahnschrift. On other systems change the path in `mini/cad/schaedel.py`.

## German words you will meet

Knochen bone, Becken pelvis, Rumpf trunk, Oberschenkel thigh, Unterschenkel shin, Fuß foot, Oberarm upper arm, Unterarm forearm, Schulter shoulder, Hüfte hip, Knie knee, Wade calf, Seil rope, Seilscheibe pulley, Feder spring, Kabel cable, Gang gait, Stoß push, Masse mass or dimensions, prüfen check, vor / seit / dreh pitch / roll / yaw.
