"""Writes the author's crosswalks as plain lines for second_route.awk.
usage: python3 test/crosswalk_lines.py CROSSWALK_FOLDER > crosswalk-lines.txt"""
import sys
import pandas as pd
cw = sys.argv[1]
for s, f in {198001: "1980", 199001: "1990", 200001: "2000", 200803: "2005", 201201: "2010"}.items():
    t = pd.read_stata(f"{cw}/occ_occ1990dd/occ{f}_occ1990dd.dta", convert_categoricals=False)
    for occ, dd in zip(t["occ"], t["occ1990dd"]):
        print("A", s, int(occ) * (10 if s == 200803 else 1), int(dd))
t = pd.read_stata(f"{cw}/occ1990dd_occ10/occ1990dd_occ10.dta", convert_categoricals=False)
for dd, g in zip(t["occ1990dd"], t["occ10"]):
    print("B", dd, g)
