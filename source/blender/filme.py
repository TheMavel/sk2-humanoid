"""Alle Filmszenen eines Koerpers.  [KOERPER=<ordner>] python -X utf8 filme.py daten|probe|voll [szene ...]
daten: film_daten.py je Szene; probe: kleine Einzelbilder als Kontaktbogen; voll: 1080p-Bilder und mp4 je Szene nach <koerper>/film/"""
import os, sys, json, subprocess, glob, shutil
HIER = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HIER); K = os.environ.get('KOERPER') or ROOT+'/sk2'; MINI = bool(os.environ.get('KOERPER')); BL = os.environ.get('BLENDER', 'blender'); TMP = os.environ['FILMTMP']+('/mini' if MINI else '/sk2')
# name: art, von, bis (Zeit im Simulationsprotokoll), Kamera
SZ = {
 'stand':   ('dreh', 0, 5, dict(dir=[1, .75, .12], dist=3.0, dreh=360, blickhoehe=.5)),
 'zerlegt': ('zerlegt', 0, 6, dict(dir=[1, -.1, .1], dist=4.7, dreh=100, blickhoehe=.6, licht=3.3)),
 'gehen':   ('gang', 2, 6.2, dict(dir=[.75, -1, .16], dist=3.0, blickhoehe=.49)),
 'treppe':  ('bew', 1.4, 6.6, dict(dir=[.35, -1, .16], dist=3.1, blickhoehe=.51)),
 'kiste':   ('bew', .9, 5.9, dict(dir=[1, -.8, .14], dist=3.0, blickhoehe=.49)),
 'schuss':  ('bew', 1.2, 4.2, dict(dir=[.6, -1, .13], dist=3.1, blickhoehe=.49)),
 'boxen':   ('bew', 1.0, 4.6, dict(dir=[1, .6, .1], dist=2.95, blickhoehe=.5)),
 'tanz':    ('bew', 2.4, 7.2, dict(dir=[1, .3, .1], dist=3.0, blickhoehe=.49)),
 'gruss':   ('bew', 1.0, 4.8, dict(dir=[1, .35, .1], dist=2.95, blickhoehe=.5)),
}
if not MINI: SZ['zerlegt'][3].update(dist=5.25, blickhoehe=.5); SZ['stand'][3].update(dist=3.25)      # der Grosse geht weiter auseinander
was = sys.argv[1]; namen = sys.argv[2:] or list(SZ); os.makedirs(TMP, exist_ok=True)
for n in namen:
    art, a, b, cam = SZ[n]; dat = f'{K}/build/film_{n}.npz'
    if was == 'daten':
        r = subprocess.run([sys.executable, '-X', 'utf8', HIER+'/film_daten.py', n, art, str(a), str(b), '25', '1'], capture_output=True, text=True, encoding='utf8'); print((r.stdout or r.stderr).strip()[-300:], flush=True); continue
    z = f'{TMP}/{was}_{n}'; shutil.rmtree(z, ignore_errors=True); c = dict(cam)
    if was == 'probe': c.update(res=[480, 270], samples=8, schritt=45)
    else: c.update(res=[1920, 1080], samples=14)
    r = subprocess.run([BL, '-b', '-P', HIER+'/film.py', '--', dat, z, json.dumps(c)], capture_output=True, text=True, encoding='utf8', errors='replace'); print('\n'.join(l for l in (r.stdout+r.stderr).splitlines() if 'FILM' in l or 'Error' in l)[-400:], flush=True)
    if was == 'voll': os.makedirs(K+'/film', exist_ok=True); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '25', '-i', z+'/%05d.jpg', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', f'{K}/film/{n}.mp4'], check=True)
if was == 'probe':
    B = [sorted(glob.glob(f'{TMP}/probe_{n}/*.jpg'))[:5] for n in namen]; from PIL import Image
    W = Image.new('RGB', (480*5, 270*len(B)))
    for i, r in enumerate(B): [W.paste(Image.open(f), (480*j, 270*i)) for j, f in enumerate(r)]
    W.resize((W.width*2//3, W.height*2//3)).save(f'{TMP}/bogen.jpg', quality=88); print(f'{TMP}/bogen.jpg')
