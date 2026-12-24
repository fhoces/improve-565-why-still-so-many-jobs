"""Figures 4 (wages) and 5 (employment shares) by skill percentile. Translation of occ-percentiles.do
and of the wage lines of census-reader.do.

usage: python3 04_occ_percentiles.py EXTRACT.csv.gz PACKAGE_FOLDER OUT_FOLDER

PACKAGE_FOLDER is the author's unpacked package (crosswalks in cw/, price index in dta/pce/, plotting points in
out/occ-percentiles/). Writes OUT/percentiles-verdict.tsv (gaps, pass or fail) and, in OUT/private/, the values.
"""
import importlib
import sys
import numpy as np
import pandas as pd
from extract import read_chunks, SAMPLES, stop

base = importlib.import_module("02_census_reader")
stata_float = base.stata_float
PRICE_YEAR = {198001: 1980, 199001: 1990, 200001: 2000, 200803: 2008, 201201: 2012}
LABEL = {1980: 1979, 1990: 1989, 2000: 1999, 2007: 2007, 2012: 2012}
SPANS = [(1979, 2012), (1979, 1989), (1989, 1999), (1999, 2007), (2007, 2012)]
TOLERANCE = {"wage": 1.0, "emp": 0.01}        # log points; percentage points of employment


def lowess(y, x, bwidth=0.75):
    """Stata's lowess: running lines, tricube weights, k = floor((N*bwidth - 0.5)/2) neighbours on each side."""
    n = len(x)
    k = int((n * bwidth - 0.5) // 2)
    fit = np.empty(n)
    for i in range(n):
        a, b = max(0, i - k), min(n - 1, i + k)
        xs, ys = x[a:b + 1], y[a:b + 1]
        far = 1.0001 * max(x[b] - x[i], x[i] - x[a])
        w = (1 - (np.abs(xs - x[i]) / far) ** 3) ** 3
        mx, my = np.average(xs, weights=w), np.average(ys, weights=w)
        fit[i] = my + (x[i] - mx) * (w * (xs - mx) * (ys - my)).sum() / (w * (xs - mx) ** 2).sum()
    return fit


def split(emp_1980, order):
    """Spreads the occupations, lowest 1980 wage first, over 100 percentiles of 1980 employment."""
    e = emp_1980[order]
    end = stata_float(100 * (stata_float(np.cumsum(e)) / stata_float(np.array([e.sum()]))))
    end[-1] = 100.0
    start = np.r_[0.0, end[:-1]]
    m = np.zeros((101, len(emp_1980)))
    for occ, a, b in zip(order, start, end):
        for p in range(max(1, int(np.ceil(a))), max(1, int(np.ceil(b))) + 1):
            m[p, occ] += (min(b, p) - max(a, p - 1)) / (b - a)
    if (np.abs(m.sum(axis=0)[order] - 1) >= 0.01).any():
        stop("the parts of an occupation do not add to 1.")
    return m[1:]


def main(path, pkg, out):
    cw = f"{pkg}/cw"
    tables = {n: base.load_crosswalk(cw, n) for n in base.CROSSWALK.values()}
    pce = pd.read_stata(f"{pkg}/dta/pce/pce-1959-2012.dta").set_index("year")["pce"].astype(float)
    zero = lambda: {s: np.zeros(1000) for s in SAMPLES}
    emp, inc, wks, inc_all, wks_all = zero(), zero(), zero(), zero(), zero()
    n, wl, w0 = np.zeros(1000), np.zeros(1000), np.zeros(1000)
    codes_na = 0
    for s, d in read_chunks(path, base.COLUMNS + ["INCWAGE"]):
        d = d[(d.PERWT > 0) & d.AGE.between(16, 64) & ((d.GQTYPED < 100) | (d.GQTYPED > 499))
              & (d.CLASSWKRD != 29) & (d.OCC1990 != 905)]
        weeks = base.WEEKS[d.WKSWORK2.to_numpy(int)] if s > 200800 else d.WKSWORK1.to_numpy()
        hours, perwt, income = d.UHRSWORK.to_numpy(), d.PERWT.to_numpy(), d.INCWAGE.to_numpy().copy()
        if np.isnan(income).any() or (income < 0).any():
            stop("a wage income that is blank or negative.")
        if s == 198001:
            income[income == 999999] = 0
            if (income > 75000).any():
                stop("a 1980 wage income above 75,000.")
            income[income == 75000] = 75000 * 1.4
        lswt = stata_float(perwt * (hours / 35) * (weeks / 50))
        worker = lswt > 0
        codes_na += int((income[worker] >= 999998).sum())
        income = income / pce[PRICE_YEAR[s]]
        occ = d.OCC.to_numpy() / (10 if s == 200803 else 1)
        dd = tables[base.CROSSWALK[s]][occ.astype(int)]
        if np.isnan(dd[worker]).any():
            stop("a worker whose occupation has no line in the crosswalk.")
        add = lambda total, mask, w: np.add(total, np.bincount(dd[mask].astype(int), weights=w[mask], minlength=1000), out=total)
        add(emp[s], worker, lswt)
        full = (weeks >= 48) & (hours >= 35)
        incwt, wkswt = stata_float(income * perwt), stata_float(weeks * perwt)
        add(inc[s], full, incwt), add(wks[s], full, wkswt)
        add(inc_all[s], worker, incwt), add(wks_all[s], worker, wkswt)
        if s == 198001:
            wage = np.zeros(len(d))
            wage[worker] = stata_float(income[worker] / (hours[worker] * weeks[worker]))
            use = wage > 0.25 * 7.74
            lwage = np.zeros(len(d))
            lwage[use] = stata_float(np.log(wage[use]))
            add(n, use, np.ones(len(d))), add(w0, use, lswt), add(wl, use, lswt * lwage)
    lines = [f"workers with a wage income code of 999998 or 999999, all samples\t{codes_na}\t\t"]
    have = np.flatnonzero(emp[198001])
    ranked = np.flatnonzero(n)
    if set(have) != set(ranked):
        stop("an occupation of 1980 has no ranked wage.")
    if (n[ranked] < 50).any():
        stop("an occupation with fewer than 50 wage earners in 1980.")
    groups = pd.read_stata(f"{cw}/occ1990dd_occ10/occ1990dd_occ10.dta", convert_categoricals=False)["occ1990dd"]
    if set(groups) != set(have):
        stop(f"1980 occupations and ten-group crosswalk differ: {sorted(set(groups) ^ set(have))}")
    lines.append(f"occupations ranked\t{len(ranked)}\t\t")
    m = split(emp[198001], ranked[np.argsort(wl[ranked] / w0[ranked], kind="stable")])
    share, wage, wage_all = {}, {}, {}
    for s in SAMPLES:
        y = LABEL[SAMPLES[s][1]]
        e = m @ emp[s]
        share[y], wage[y], wage_all[y] = e / e.sum(), (m @ inc[s]) / (m @ wks[s]), (m @ inc_all[s]) / (m @ wks_all[s])
    x = np.arange(1, 101, dtype=float)
    change = {"emp": lambda a, b: 100 * (share[b] - share[a]), "wage": lambda a, b: 100 * np.log(wage[b] / wage[a])}
    versions = {"author's code": {k: lambda y: lowess(y, x) for k in change},
                "bandwidth 0.8": {k: lambda y: lowess(y, x, 0.8) for k in change},
                "no smoothing": {k: lambda y: y for k in change}}
    keep = pd.DataFrame({"perc": x.astype(int)})
    for name, smooth in versions.items():
        for k in change:
            t = pd.read_stata(f"{pkg}/out/occ-percentiles/occ-percentiles-{k}-plotting-points.dta").sort_values("perc")
            gaps = []
            for a, b in SPANS:
                ours = smooth[k](change[k](a, b))
                gaps.append(np.abs(ours - t[f"pred_{a}_{b}"].to_numpy(float)))
                if name == "author's code":
                    keep[f"{k}_{a}_{b}"] = ours
            gaps = np.concatenate(gaps)
            lines.append(f"Figure {4 if k == 'wage' else 5}, {name}: values within {TOLERANCE[k]} of the author's\t"
                         f"{int((gaps <= TOLERANCE[k]).sum())} of {len(gaps)}\t{gaps.max():.3g}\t"
                         f"{'pass' if (gaps <= TOLERANCE[k]).all() else 'FAIL'}")
    t = pd.read_stata(f"{pkg}/out/occ-percentiles/occ-percentiles-wage-plotting-points.dta").sort_values("perc")
    gaps = np.concatenate([np.abs(lowess(100 * np.log(wage_all[b] / wage_all[a]), x) - t[f"pred_{a}_{b}"].to_numpy(float))
                           for a, b in SPANS])
    lines.append(f"Figure 4, all workers in place of full-time full-year: values within 1.0 of the author's\t"
                 f"{int((gaps <= 1).sum())} of {len(gaps)}\t{gaps.max():.3g}\t{'pass' if (gaps <= 1).all() else 'FAIL'}")
    keep.to_csv(f"{out}/private/percentile-curves.csv", index=False)
    raw = pd.DataFrame({"perc": x.astype(int), **{f"wkwage{y}": wage[y] for y in wage}, **{f"occsh{y}": share[y] for y in share}})
    raw.to_csv(f"{out}/private/percentile-levels.csv", index=False)
    with open(f"{out}/percentiles-verdict.tsv", "w") as f:
        f.write("check\tresult\tlargest gap\tverdict\n" + "\n".join(lines) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
