"""Full-time equivalent employment by year and detailed occupation (occ1990dd).

Translation to Python of the parts of the author's census-reader.do that Figure 2
needs, and of the first collapse of occ10-growth.do. Line numbers in the comments
are those of census-reader.do.

usage: python3 02_census_reader.py EXTRACT.csv.gz CROSSWALK_FOLDER OUT_FOLDER [--wrong-versions]

Writes OUT/row-counts.tsv, OUT/private/weeks-means.tsv and OUT/private/emp_<version>.csv.
The files in private/ are made from the extract: do not pass them on.
"""
import os
import sys
import numpy as np
import pandas as pd
from extract import read_chunks, SAMPLES, stop

CROSSWALK = {198001: "occ1980", 199001: "occ1990", 200001: "occ2000", 200803: "occ2005", 201201: "occ2010"}
COLUMNS = ["MULTYEAR", "PERWT", "AGE", "CLASSWKRD", "GQTYPED", "WKSWORK1", "WKSWORK2", "UHRSWORK", "OCC", "OCC1990"]
# Lines 87 to 93: weeks worked for each interval of WKSWORK2, held as Stata floats
WEEKS = np.array([0, 7.96, 21.08, 32.91, 42.30, 48.17, 51.83], dtype="float32").astype("float64")
AUTHOR_MEANS = [7.96128, 21.0828, 32.9101, 42.2952, 48.1707, 51.8267]   # lines 77 to 82
INTERVALS = [(1, 13), (14, 26), (27, 39), (40, 47), (48, 49), (50, 52)]
STEPS = ["read", "PERWT above 0", "age 16 to 64", "not in an institution",
         "not unpaid family worker, not military", "with labor supply above 0"]
# The last two exclusions are counted together: one line for each would give the number of people in the
# military, which is one occupation code. The file of row counts may be passed on, so it must not hold that.

# The version of the author, and wrong versions named before any result was seen (see out/choices.tsv)
WRONG = {
    "no_hours_weights": dict(weight="persons"),
    "no_weeks_weights": dict(weight="hours"),
    "no_person_weights": dict(weight="unweighted"),
    "all_ages": dict(ages=(16, 200)),
    "institutions_kept": dict(institutions=True),
    "unpaid_family_kept": dict(unpaid=True),
    "wrong_crosswalk_1990": dict(crosswalk={199001: "occ1980"}),
    "wrong_crosswalk_2012": dict(crosswalk={201201: "occ2005"}),
    "only_2008_of_the_pool": dict(multyear=2008),
}


def stata_float(x):
    return x.astype("float32").astype("float64")


def load_crosswalk(folder, name):
    t = pd.read_stata(f"{folder}/occ_occ1990dd/{name}_occ1990dd.dta", convert_categoricals=False)
    if t["occ"].duplicated().any():
        stop(f"the crosswalk {name} has an OCC code twice.")
    table = np.full(10001, np.nan)
    table[t["occ"].astype(int)] = t["occ1990dd"].astype(float)
    return table


def clean(d, s, tables, counts=None, weight="author", ages=(16, 64), institutions=False, unpaid=False,
          crosswalk=None, multyear=None):
    """Returns (occ1990dd, labor supply weight) of the workers of one piece."""
    author = counts is not None

    def keep(rows, mask, step):
        rows = rows[mask]
        if author:
            counts[step] += len(rows)
        return rows

    if author:
        counts["read"] += len(d)
    if multyear and s == 200803:
        d = d[d.MULTYEAR == multyear]
    # Lines 52 to 58. A missing value counts as larger than any number in Stata, so it would pass
    # "> 0", "> 499" and "!= 29"; the blanks are filled with infinity to keep that reading.
    d = keep(d, d.PERWT.fillna(np.inf) > 0, STEPS[1])
    d = keep(d, d.AGE.between(*ages), STEPS[2])                                    # line 55
    gq = d.GQTYPED.fillna(np.inf)
    d = keep(d, ((gq < 100) | (gq > 499)) | institutions, STEPS[3])                # line 56
    d = keep(d, ((d.CLASSWKRD != 29) | unpaid) & (d.OCC1990 != 905), STEPS[4])     # lines 57 and 58
    if s in (200803, 201201):                                                      # lines 85 to 96
        if not d.WKSWORK2.isin(range(7)).all():
            stop(f"sample {s}: a WKSWORK2 value outside 0 to 6 (line 94 of the author's code).")
        weeks = WEEKS[d.WKSWORK2.to_numpy(dtype=int)]
    else:
        weeks = d.WKSWORK1.to_numpy()
    lswt = stata_float(d.PERWT.to_numpy() * (d.UHRSWORK.to_numpy() / 35) * (weeks / 50))   # line 115
    if np.isnan(lswt).any():
        stop(f"sample {s}: a missing weight, hours or weeks value among the people kept.")
    occ = d.OCC.to_numpy()
    name = (crosswalk or {}).get(s, CROSSWALK[s])
    if s == 200803 or (s == 201201 and name == "occ2005"):                         # lines 127 to 130
        occ = occ / 10
        if s == 200803 and (occ != np.floor(occ)).any():
            stop("sample 2006-2008: an OCC code that is not a multiple of 10.")
        occ = np.floor(occ)
    if np.isnan(occ).any() or (occ < 0).any() or (occ > 10000).any():
        stop(f"sample {s}: an OCC code that is blank or out of range.")
    dd = tables[name][occ.astype(int)]                                             # lines 125 to 135
    worker = lswt > 0
    if author and (np.isnan(dd[worker]).any() or (dd[worker] == 999).any()):       # line 138
        bad = sorted(set(occ[worker & (np.isnan(dd) | (dd == 999))]))
        stop(f"sample {s}: workers whose OCC code has no line in the crosswalk: {bad}")
    if author:
        counts[STEPS[5]] += int(worker.sum())
    if weight == "persons":
        lswt = d.PERWT.to_numpy()
    elif weight == "hours":
        lswt = d.PERWT.to_numpy() * d.UHRSWORK.to_numpy() / 35
    elif weight == "unweighted":
        lswt = d.UHRSWORK.to_numpy() / 35 * weeks / 50
    use = worker & ~np.isnan(dd)                                                   # line 142
    return dd[use].astype(int), lswt[use]


def weeks_sums(d, cleaned):
    """Weighted sums of WKSWORK1 by interval in the 2000 sample (comment of lines 61 to 83)."""
    if cleaned:
        d = d[(d.PERWT > 0) & d.AGE.between(16, 64) & ((d.GQTYPED < 100) | (d.GQTYPED > 499))
              & (d.CLASSWKRD != 29) & (d.OCC1990 != 905)]
    out = np.zeros((6, 2))
    for i, (a, b) in enumerate(INTERVALS):
        x = d[d.WKSWORK1.between(a, b)]
        out[i] = (x.PERWT * x.WKSWORK1).sum(), x.PERWT.sum()
    return out


def main(path, cw, out, wrong=False, chunk_rows=1_000_000):
    os.makedirs(f"{out}/private", exist_ok=True)
    tables = {n: load_crosswalk(cw, n) for n in CROSSWALK.values()}
    versions = {"author": {}, **(WRONG if wrong else {})}
    emp = {v: {s: np.zeros(1000) for s in SAMPLES} for v in versions}
    counts = {s: dict.fromkeys(STEPS, 0) for s in SAMPLES}
    means = {k: np.zeros((6, 2)) for k in ("all persons", "cleaned sample")}
    for s, d in read_chunks(path, COLUMNS, chunk_rows):
        for v, options in versions.items():
            dd, w = clean(d, s, tables, counts[s] if v == "author" else None, **options)
            emp[v][s] += np.bincount(dd, weights=w, minlength=1000)
        if s == 200001:
            means["all persons"] += weeks_sums(d, False)
            means["cleaned sample"] += weeks_sums(d, True)
    for v in versions:
        rows = [(SAMPLES[s][1], c, repr(float(emp[v][s][c]))) for s in SAMPLES for c in np.flatnonzero(emp[v][s])]
        pd.DataFrame(rows, columns=["year", "occ1990dd", "lswt"]).to_csv(f"{out}/private/emp_{v}.csv", index=False)
    table = pd.DataFrame({SAMPLES[s][0]: counts[s] for s in SAMPLES}).rename_axis("rows after each step")
    table.to_csv(f"{out}/row-counts.tsv", sep="\t")
    with open(f"{out}/private/weeks-means.tsv", "w") as f:
        f.write("weeks\tauthor\tall persons\tcleaned sample\n")
        for i, (a, b) in enumerate(INTERVALS):
            m = [means[k][i, 0] / means[k][i, 1] if means[k][i, 1] else float("nan") for k in means]
            f.write(f"{a}-{b}\t{AUTHOR_MEANS[i]}\t{m[0]:.6g}\t{m[1]:.6g}\n")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 3:
        sys.exit(__doc__)
    main(*args, wrong="--wrong-versions" in sys.argv)
