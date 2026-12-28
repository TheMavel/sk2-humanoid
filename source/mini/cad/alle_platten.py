"""Alle Druckplatten eines Roboters (weiss, blau, schwarz) in ein einziges Bambu-Projekt ohne G-Code legen; nutzt die fertigen Listen aus platten.py.
[SLICE=<sk2>] python -X utf8 alle_platten.py -> druck/<name>_all_plates.3mf"""
import os, json, glob, shutil, subprocess, platten as pl
BP = pl.BP; W = pl.MINI+'/build/slice_alle'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W, exist_ok=True); PL = []; pr = []
for f in ('white', 'blue', 'black'):
    q = f'{pl.MINI}/build/slice_{f}'; L = json.load(open(q+'/liste.json'))['plates']; pr.append(json.load(open(q+'/proc.json'))); N = {}
    for s in glob.glob(q+'/*.stl'):                                            # gleicher Name in zwei Farben: Farbe anhaengen, sonst ueberschreibt eins das andere
        n = os.path.basename(s); N[n] = n if not os.path.exists(W+'/'+n) else n[:-4]+'_'+f+'.stl'; shutil.copy(s, W+'/'+N[n])
    for p in L:
        for o in p['objects']: o['path'] = N[o['path']]
    PL += L
assert pr[0] == pr[1] == pr[2], 'Druckeinstellungen verschieden'
json.dump(pr[0], open(W+'/proc.json', 'w')); json.dump(dict(plates=PL), open(W+'/liste.json', 'w'), indent=1)
cmd = [BP.BAMBU, '--load-assemble-list', 'liste.json', '--load-settings', os.path.join(BP.PROF, 'machine.json')+';proc.json', '--load-filaments', ';'.join(os.path.join(BP.PROF, x) for x in ('f_black.json', 'f_white.json', 'f_blue.json')), '--curr-bed-type', 'Textured PEI Plate', '--outputdir', W, '--export-3mf', 'projekt.3mf']
rc = subprocess.call(cmd, cwd=W, stdout=open(W+'/log.txt', 'w'), stderr=subprocess.STDOUT); z = f'{pl.MINI}/druck/{pl.NAME}_all_plates.3mf'
if rc or not os.path.exists(W+'/projekt.3mf'): raise SystemExit(f'Fehler {rc}, siehe {W}/log.txt')
shutil.copy(W+'/projekt.3mf', z); print(z, len(PL), 'Platten', sum(len(p['objects']) for p in PL), 'Teile', round(os.path.getsize(z)/1e6, 1), 'MB')
