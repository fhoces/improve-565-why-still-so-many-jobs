"""Format checks of the extract. No count by occupation is computed here: the
occupation variable is looked at only as a set of codes. Which codes no worker has is a
count of zero by occupation: those lines go to OUT/private/format-checks-occ.tsv.

usage: python3 01_format_checks.py EXTRACT.csv.gz CROSSWALK_FOLDER OUT_FOLDER
"""
import os
import sys
import numpy as np
import pandas as pd
from extract import read_chunks, SAMPLES

path, cw, out = sys.argv[1:4]
CW = {198001: "occ1980", 199001: "occ1990", 200001: "occ2000", 200803: "occ2005", 201201: "occ2010"}
codes = {s: set(pd.read_stata(f"{cw}/occ_occ1990dd/{f}_occ1990dd.dta", convert_categoricals=False)["occ"]) for s, f in CW.items()}
VARS = ["YEAR", "MULTYEAR", "PERWT", "AGE", "SEX", "CLASSWKRD", "GQTYPED", "WKSWORK1", "WKSWORK2",
        "UHRSWORK", "OCC", "OCC1990", "INCWAGE"]
info = {}
runs = []
for s, d in read_chunks(path, VARS):
    if not runs or runs[-1] != s:
        runs.append(s)
    r = info.setdefault(s, dict(rows=0, perwt=0.0, blank={}, lo={}, hi={}, sets={}, occ_worker=set(), occ_all=set()))
    r["rows"] += len(d)
    r["perwt"] += d["PERWT"].sum()
    for v in VARS:
        r["blank"][v] = r["blank"].get(v, 0) + int(d[v].isna().sum())
        if d[v].notna().any():
            r["lo"][v] = min(r["lo"].get(v, np.inf), d[v].min())
            r["hi"][v] = max(r["hi"].get(v, -np.inf), d[v].max())
    for v in ["YEAR", "MULTYEAR", "CLASSWKRD", "GQTYPED", "WKSWORK2"]:
        r["sets"].setdefault(v, set()).update(d[v].dropna().unique())
    wk = d["WKSWORK1"] if s < 200800 else d["WKSWORK2"]
    ok = (d.PERWT > 0) & d.AGE.between(16, 64) & ((d.GQTYPED < 100) | (d.GQTYPED > 499)) \
        & (d.CLASSWKRD != 29) & (d.OCC1990 != 905)
    r["occ_all"].update(d["OCC"].unique())
    r["occ_worker"].update(d.loc[ok & (wk > 0) & (d.UHRSWORK > 0), "OCC"].unique())
lines = [("sample", "check", "value")]
private = [("sample", "check", "value")]
lines.append(("all", "order of samples in the file", " ".join(map(str, runs))))
for s, r in info.items():
    n = SAMPLES[s][0]
    lines += [(n, "rows", r["rows"]), (n, "sum of PERWT", round(r["perwt"]))]
    for v in VARS:
        lines.append((n, f"{v}: blanks, lowest, highest", f"{r['blank'][v]}, {r['lo'].get(v)}, {r['hi'].get(v)}"))
    for v, x in r["sets"].items():
        lines.append((n, f"{v}: codes", " ".join(str(int(k)) for k in sorted(x))))
    occ = {k / 10 if s == 200803 else k for k in r["occ_worker"]}
    al = {k / 10 if s == 200803 else k for k in r["occ_all"]}
    lines.append((n, "OCC codes of workers with no line in the crosswalk", " ".join(map(str, sorted(occ - codes[s]))) or "none"))
    private.append((n, "OCC codes of anyone with no line in the crosswalk", " ".join(map(str, sorted(al - codes[s]))) or "none"))
    private.append((n, "crosswalk OCC codes that no worker has", " ".join(str(int(k)) for k in sorted(codes[s] - occ)) or "none"))
os.makedirs(f"{out}/private", exist_ok=True)
for name, rows in (("format-checks.tsv", lines), ("private/format-checks-occ.tsv", private)):
    with open(f"{out}/{name}", "w") as f:
        f.writelines("\t".join(map(str, x)) + "\n" for x in rows)
