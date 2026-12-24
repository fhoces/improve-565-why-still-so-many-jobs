"""Tests on a small made-up extract shaped like the real one: sorted by sample, a quoted header, blanks
in MULTYEAR, CBSERIAL and WKSWORK1 where the sample lacks them, pieces that end inside and between samples.
The expected totals are added up row by row in plain Python, apart from the code under test.

usage: python3 test/test_all.py      (no real data needed)
"""
import gzip
import importlib.util
import os
import random
import struct
import subprocess
import sys
import tempfile
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..", "code")
sys.path.insert(0, CODE)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(CODE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


reader, grower = load("02_census_reader"), load("03_occ10_growth")
HEADER = ["YEAR", "MULTYEAR", "SAMPLE", "SERIAL", "CBSERIAL", "HHWT", "CLUSTER", "STRATA", "GQ", "GQTYPE", "GQTYPED",
          "PERNUM", "PERWT", "SEX", "AGE", "CLASSWKR", "CLASSWKRD", "OCC", "OCC1990", "WKSWORK1", "WKSWORK2",
          "UHRSWORK", "INCWAGE"]
FILES = {198001: "occ1980", 199001: "occ1990", 200001: "occ2000", 200803: "occ2005", 201201: "occ2010"}
YEAR = {198001: 1980, 199001: 1990, 200001: 2000, 200803: 2008, 201201: 2012}
OCC10 = [11, 12, 13, 21, 22, 23, 31, 32, 33, 34, 40]
f32 = lambda x: struct.unpack("f", struct.pack("f", x))[0]


def crosswalks(folder):
    for name in FILES.values():
        os.makedirs(f"{folder}/occ_occ1990dd", exist_ok=True)
        step = 10 if name == "occ2010" else 1
        occ = [(i + 1 + (list(FILES.values()).index(name))) * step for i in range(22)]
        pd.DataFrame({"occ": np.array(occ, "int16"), "occ1990dd": np.array([100 + i for i in range(22)], "float32")}
                     ).to_stata(f"{folder}/occ_occ1990dd/{name}_occ1990dd.dta", write_index=False)
    os.makedirs(f"{folder}/occ1990dd_occ10", exist_ok=True)
    pd.DataFrame({"occ1990dd": np.arange(100, 122, dtype="int16"), "occ10": np.array(OCC10 * 2, "int8")}
                 ).to_stata(f"{folder}/occ1990dd_occ10/occ1990dd_occ10.dta", write_index=False)


def make_rows(seed=1, n=400):
    rnd = random.Random(seed)
    rows, truth, kept = [], {}, {}
    wk = [0, 7.96, 21.08, 32.91, 42.30, 48.17, 51.83]
    for k, s in enumerate(FILES):
        acs = s in (200803, 201201)
        for i in range(n):
            j = i % 22
            code = (j + 1 + k) * (10 if acs else 1)
            age, gq = rnd.choice([15, 16, 30, 64, 65]), rnd.choice([0, 0, 0, 99, 100, 499, 500])
            cls, o90 = rnd.choice([22, 22, 13, 29]), rnd.choice([5, 5, 5, 905])
            pw, hours = rnd.choice([0.0, 20.0, 37.5, 101.0]), rnd.choice([0, 20, 40, 99])
            w1, w2 = rnd.choice([0, 10, 52]), rnd.randrange(7)
            if i < 22:      # one certain worker in every occupation
                age, gq, cls, o90, pw, hours, w1, w2 = 40, 0, 22, 5, 20.0 + k + j, 40, 52, 6
            if i == 22:     # outside the labor force: a code with no line in the crosswalk
                code, hours, w1, w2 = 9990 if acs else 999, 0, 0, 0
            r = dict.fromkeys(HEADER, "1")
            r.update(YEAR=YEAR[s], MULTYEAR=rnd.choice([2006, 2007, 2008]) if s == 200803 else "", SAMPLE=s,
                     CBSERIAL=i if acs else "", GQTYPED=gq, PERWT=pw, AGE=age, CLASSWKRD=cls, OCC=code, OCC1990=o90,
                     WKSWORK1="" if acs else w1, WKSWORK2=w2, UHRSWORK=hours)
            rows.append(r)
            if pw > 0 and 16 <= age <= 64 and not 100 <= gq <= 499 and cls != 29 and o90 != 905:
                kept[s] = kept.get(s, 0) + 1
                weeks = f32(wk[w2]) if acs else w1
                w = f32(pw * (hours / 35) * (weeks / 50))
                if w > 0:
                    key = (2007 if s == 200803 else YEAR[s], 100 + j)
                    truth[key] = truth.get(key, 0.0) + w
    return rows, truth, kept


def write(path, rows):
    with gzip.open(path, "wt") as f:
        f.write(",".join(f'"{h}"' for h in HEADER) + "\n")
        for r in rows:
            f.write(",".join(str(r[h]) for h in HEADER) + "\n")


def stops(what, *args, **kw):
    try:
        reader.main(*args, **kw)
    except SystemExit as e:
        assert what in str(e), f"wrong message: {e}"
        return
    raise AssertionError(f"did not stop: {what}")


with tempfile.TemporaryDirectory() as t:
    cw, x, out = f"{t}/cw", f"{t}/x.csv.gz", f"{t}/out"
    crosswalks(cw)
    rows, truth, kept = make_rows()
    write(x, rows)
    reference = None
    for size in (7, 400, 401, 100_000):     # pieces inside a sample, exactly at a border, across borders, one piece
        reader.main(x, cw, out, wrong=True, chunk_rows=size)
        got = {(r.year, r.occ1990dd): r.lswt for r in pd.read_csv(f"{out}/private/emp_author.csv").itertuples()}
        assert got.keys() == truth.keys() and all(abs(got[k] - truth[k]) < 1e-9 * truth[k] for k in truth), size
        counts = pd.read_csv(f"{out}/row-counts.tsv", sep="\t", index_col=0)
        assert list(counts.loc[reader.STEPS[4]]) == [kept[s] for s in FILES]
        assert (counts.loc["read"] == 400).all()
    assert len(counts) == 6 and not any("905" in str(k) or str(k).startswith("not military") for k in counts.index)
    print("pass: totals equal a row by row count, for four piece sizes")

    groups = pd.read_stata(f"{cw}/occ1990dd_occ10/occ1990dd_occ10.dta").set_index("occ1990dd")["occ10"].astype(int)
    g = grower.levels(pd.read_csv(f"{out}/private/emp_author.csv"), groups)
    d = grower.growth(g)
    a = sum(v for (y, o), v in truth.items() if y == 1980 and OCC10[(o - 100) % 11] == 23)
    b = sum(v for (y, o), v in truth.items() if y == 1990 and OCC10[(o - 100) % 11] == 23)
    assert abs(d.loc[23, "1980_1990"] - 100 * np.log(b / a)) < 1e-9
    pts = d.astype("float32").rename(index=grower.GROUPS).rename(columns=lambda c: "d_emp_" + c).rename_axis("occ10").reset_index()
    pts.to_stata(f"{t}/points.dta", write_index=False)
    grower.main(cw, f"{t}/points.dta", out)
    assert "MATCH" in open(f"{out}/verdict.txt").read()
    pts.loc[4, "d_emp_2007_2012"] += np.float32(1.01)
    pts.to_stata(f"{t}/points.dta", write_index=False)
    grower.main(cw, f"{t}/points.dta", out)
    v = open(f"{out}/verdict.txt").read()
    assert "MISS" in v and "39 of 40" in v
    print("pass: log changes, a match is called a match and one value 1.01 log points away a miss")

    # nothing that gives a count for one occupation is in a file outside private/
    points = f"{t}/points.dta"
    wrong = pd.read_csv(f"{out}/wrong-versions.tsv", sep="\t", index_col=0)
    assert wrong.loc["agriculture_in_operators", "largest gap"] == "not shown"
    subprocess.run([sys.executable, f"{CODE}/01_format_checks.py", x, cw, out], check=True)
    assert "no worker has" not in open(f"{out}/format-checks.tsv").read()
    assert "no worker has" in open(f"{out}/private/format-checks-occ.tsv").read()
    # the author's points are read only for the comparison: other points, the same 40 values
    before = open(f"{out}/occ10_growth.csv").read()
    pts[[c for c in pts if c.startswith("d_emp")]] = np.float32(123)
    pts.to_stata(points, write_index=False)
    grower.main(cw, points, out)
    assert open(f"{out}/occ10_growth.csv").read() == before and "0 of 40" in open(f"{out}/verdict.txt").read()
    assert "author\t" not in open(f"{out}/comparison.tsv").readline()
    print("pass: no count of one occupation outside private/, and the 40 values do not depend on the author's points")

    stops("is not at", f"{t}/nothing.csv.gz", cw, out)
    write(x, [r for r in rows if r["SAMPLE"] != 200001])
    stops("no rows for sample(s) 200001", x, cw, out)
    write(x, [dict(r, SAMPLE=200702) if r["SAMPLE"] == 200803 else r for r in rows])
    stops("holds sample 200702", x, cw, out)
    write(x, [dict(r, OCC=998) if i == 401 else r for i, r in enumerate(rows)])
    stops("no line in the crosswalk", x, cw, out)
    write(x, [dict(r, WKSWORK2="") if i == 1601 else r for i, r in enumerate(rows)])
    stops("WKSWORK2", x, cw, out)
    write(x, rows)
    raw = open(x, "rb").read()
    open(x, "wb").write(raw[:len(raw) // 2])
    stops("cut short", x, cw, out)
    print("pass: stops for a missing file, a missing or foreign sample, an unknown occupation, missing weeks, a cut file")
