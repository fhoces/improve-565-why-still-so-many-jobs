"""The 40 values of Figure 2, their comparison with the author's plotting points, and the
three printed shares. Translation of occ10-growth.do; its line numbers are in the comments.

usage: python3 03_occ10_growth.py CROSSWALK_FOLDER AUTHOR_POINTS.dta OUT_FOLDER
"""
import glob
import os
import sys
import numpy as np
import pandas as pd
from extract import stop

YEARS = [1980, 1990, 2000, 2007, 2012]
PERIODS = [(1980, 1990), (1990, 2000), (2000, 2007), (2007, 2012)]
GROUPS = {34: "Personal Care", 33: "Food/Cleaning Service", 32: "Protective Service", 31: "Operators/Laborers",
          23: "Production", 22: "Office/Admin", 21: "Sales", 13: "Technicians", 12: "Professionals", 11: "Managers"}
MIDDLE = [21, 22, 23, 31]
PRINTED = {1980: 60, 2007: 49, 2012: 46}


def levels(emp, groups, strict=True):
    """Employment by group (rows, agriculture is 40) and year (columns)."""
    wide = emp.pivot_table(index="occ1990dd", columns="year", values="lswt", aggfunc="sum", fill_value=0.0)  # 16-33
    lost = sorted(set(wide.index) - set(groups.index))
    unused = sorted(set(groups.index) - set(wide.index))
    if strict and (lost or unused):                                                                           # line 36
        stop(f"occupations with no line in the ten-group crosswalk: {lost}; crosswalk lines with no worker: {unused}")
    g = wide.join(groups, how="inner").groupby("occ10").sum()                                                 # line 64
    if strict and not (g > 0).all().all():                                                                    # line 65
        stop("a group has no employment in some year.")
    return g


def growth(g):
    """100 times the log change, group by period (lines 69 to 75)."""
    return pd.DataFrame({f"{a}_{b}": 100 * (np.log(g[b]) - np.log(g[a])) for a, b in PERIODS}).loc[list(GROUPS)]


def judge(ours, theirs):
    """The two match rules of out/choices.tsv, value by value."""
    gap = ours - theirs
    ratio = np.exp(gap / 100)
    band = (ratio - 1).abs().le(0.04) & (np.sign(ours) == np.sign(theirs))
    tight = gap.abs().le(1) & ((np.sign(ours) == np.sign(theirs)) | (theirs.abs() <= 1))
    return gap, band, tight


def shares(g):
    middle = g.loc[MIDDLE].sum()
    return 100 * middle / g.drop(index=40, errors="ignore").sum(), 100 * middle / g.sum()


def main(cw, points, out):
    groups = pd.read_stata(f"{cw}/occ1990dd_occ10/occ1990dd_occ10.dta", convert_categoricals=False)
    groups = groups.set_index("occ1990dd")["occ10"].astype(int)
    p = pd.read_stata(points).set_index("occ10")
    p.index = p.index.astype(str)
    theirs = pd.DataFrame({f"{a}_{b}": p[f"d_emp_{a}_{b}"].astype(float) for a, b in PERIODS}).loc[list(GROUPS.values())]
    theirs.index = list(GROUPS)

    g = levels(pd.read_csv(f"{out}/private/emp_author.csv"), groups)
    g.to_csv(f"{out}/private/occ10_levels.csv")
    ours = growth(g)
    named = ours.rename(index=GROUPS).rename_axis("occupation group")
    named.round(6).to_csv(f"{out}/occ10_growth.csv")
    gap, band, tight = judge(ours, theirs)
    with open(f"{out}/comparison.tsv", "w") as f:      # the author's points themselves are in the package, not here
        f.write("occupation group\tperiod\tours\tgap to the author in log points\tratio\twithin 4 percent, same sign\ttight rule\n")
        for k in GROUPS:
            for c in ours:
                f.write(f"{GROUPS[k]}\t{c}\t{ours.loc[k, c]:.4f}\t{gap.loc[k, c]:+.1e}\t"
                        f"{np.exp(gap.loc[k, c] / 100):.5f}\t{'pass' if band.loc[k, c] else 'FAIL'}\t"
                        f"{'pass' if tight.loc[k, c] else 'FAIL'}\n")
    without, with_ag = shares(g)
    ok = {n: all(round(x[y]) == PRINTED[y] for y in PRINTED) for n, x in (("without", without), ("with", with_ag))}
    with open(f"{out}/shares.tsv", "w") as f:
        # the shares with agriculture in the denominator are not written: with the others they would give the share of one group
        f.write("year\tprinted\twithout agriculture in the denominator\twith agriculture in the denominator\n")
        for y in PRINTED:
            f.write(f"{y}\t{PRINTED[y]}\t{without[y]:.1f}\t{'rounds to print' if round(with_ag[y]) == PRINTED[y] else 'does not round to print'}\n")
        f.write(f"all three round to the printed number\t\t{'pass' if ok['without'] else 'FAIL'}\t{'pass' if ok['with'] else 'FAIL'}\n")
        ag = 100 * g.loc[40] / g.sum()
        f.write(f"agriculture no more than 2.2 percent in every year\t\t{'pass' if ag.round(1).max() <= 2.2 else 'FAIL'}\t\n")
    with open(f"{out}/verdict.txt", "w") as f:
        f.write(f"values within 4 percent with the same sign: {int(band.sum().sum())} of 40\n")
        f.write(f"values that pass the tight rule: {int(tight.sum().sum())} of 40\n")
        f.write(f"largest gap: {gap.abs().max().max():.1e} log points\n")
        f.write(f"mean absolute gap: {gap.abs().mean().mean():.1e} log points\n")
        f.write(f"values equal to the author's at one decimal: {int((ours.round(1) == theirs.round(1)).sum().sum())} of 40\n")
        f.write("Figure 2 by the tight rule: " + ("MATCH\n" if tight.all().all() else "MISS\n"))

    # Wrong versions, when 02_census_reader.py was run with --wrong-versions
    rows = []
    def add(name, value):
        gp, b, t = judge(value, theirs)
        same = int((value.round(2) == theirs.round(2)).sum().sum())
        rows.append((name, int(b.sum().sum()), int(t.sum().sum()), f"{gp.abs().max().max():.2f}", same))
    for path in sorted(glob.glob(f"{out}/private/emp_*.csv")):
        name = os.path.basename(path)[4:-4]
        if name != "author":
            w = levels(pd.read_csv(path), groups, strict=False)
            add(name, growth(w))
    if rows:
        w = g.copy()
        w.loc[31] = w.loc[31] + w.loc[40]
        add("agriculture_in_operators", growth(w))
        # its gap is the change of one group's share, so only the numbers of values that pass are written
        rows[-1] = rows[-1][:3] + ("not shown",) + rows[-1][4:]
        add("no_change_at_all", ours * 0)
        with open(f"{out}/wrong-versions.tsv", "w") as f:
            f.write("wrong version\tpass 4 percent band, of 40\tpass tight rule, of 40\tlargest gap\tequal at two decimals, of 40\n")
            f.writelines("\t".join(map(str, r)) + "\n" for r in rows)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
