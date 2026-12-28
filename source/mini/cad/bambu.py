"""Paths for the plate scripts (platten.py, alle_platten.py, schaedel_druck.py).

BAMBU_STUDIO    path to bambu-studio(.exe)
BAMBU_PROFILES  folder with your own presets, exported from Bambu Studio as JSON:
                machine.json, process020_baum.json (0.20 mm, tree supports), f_black.json, f_white.json, f_blue.json
"""
import os
BAMBU = os.environ.get('BAMBU_STUDIO', 'bambu-studio')
PROF = os.environ.get('BAMBU_PROFILES', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles'))
