"""Echtes Tempo ueber Schrittlaenge und Schrittdauer, mit Beinfedern. python -X utf8 tempofeld.py  -> k_feld.json"""
import json, sys, numpy as np, konzept
from multiprocessing import Pool
if __name__ == '__main__':
    J = [(f'{sl}|{T}', dict(sl=sl, T=T, n_schritt=14), 1, None) for T in (.40, .44, .48, .54) for sl in (.30, .34, .38, .42, .46, .50)]
    with Pool(9) as p: E = p.map(konzept.lauf, J, chunksize=1)
    json.dump(dict(E), open('k_feld.json', 'w'), indent=1, default=float)
    for n, e in E: print(n, f"Soll {e['sl']/e['T']:.2f}", f"echt {e['v']:.2f} m/s, hoechste Last {max(e['last'].values()):.2f}, Kupfer {e['kupfer']:.0f} W" if e['ok'] else 'faellt')
