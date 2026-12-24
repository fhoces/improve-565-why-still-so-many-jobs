# Employment change by occupation group, 1979 to 2012, without Stata

Python code that computes Figure 2 of David H. Autor, "Why Are There Still So Many Jobs? The History and Future of
Workplace Automation" (Journal of Economic Perspectives, 2015), from public Census and American Community Survey files.
It is a translation of the author's Stata code. Figures 4 and 5 are translated too. See the [report](../IMPROVEMENT-REPORT.md).

## The data
Nothing here holds data. Two things are needed:

1. **The author's package**, openICPSR project 113956, version V1 (free, with a sign-in): the six occupation crosswalks
   (`cw/`), the price index (`dta/pce/`) and the plotting points the results are compared with (`out/`). Unpack it.
2. **One IPUMS USA extract** (free, with a registration, https://usa.ipums.org). Choose
   - samples: 1980 5%, 1990 5%, 2000 5%, 2006-2008 ACS 3-year, 2012 ACS;
   - variables: MULTYEAR, PERWT, SEX, AGE, CLASSWKR (detailed: CLASSWKRD), GQTYPE (detailed: GQTYPED), OCC, OCC1990,
     WKSWORK1, WKSWORK2, UHRSWORK, INCWAGE (YEAR and SAMPLE come by themselves);
   - all persons, no case selection, rectangular, format CSV. Keep the file packed (`.csv.gz`, about 660 MB).

   One file holds all five samples. The code splits it by SAMPLE and stops with a message when the file, a variable or a
   sample is missing.

## The commands
Python 3.11 with pandas 2.2 and numpy 1.26. Under 2 GB of memory, about three minutes in all.

```
cd improved
EXTRACT=/path/to/usa_000NN.csv.gz
PACKAGE=/path/to/113956-V1

python3 code/01_format_checks.py  "$EXTRACT" "$PACKAGE/cw" out
python3 code/02_census_reader.py  "$EXTRACT" "$PACKAGE/cw" out --wrong-versions
python3 code/03_occ10_growth.py   "$PACKAGE/cw" "$PACKAGE/out/occ10-growth/occ10-growth-plotting-points.dta" out
python3 code/04_occ_percentiles.py "$EXTRACT" "$PACKAGE" out
```

Tests on made-up data, no download needed:

```
python3 test/test_all.py
python3 test/test_percentiles.py
```

A second route to the 40 values, in awk (about two minutes):

```
python3 test/crosswalk_lines.py "$PACKAGE/cw" > out/private/crosswalk-lines.txt
gunzip -c "$EXTRACT" | awk -f test/second_route.awk out/private/crosswalk-lines.txt -
```

## What is in `out/`
| File | Content |
|---|---|
| `verdict.txt` | Figure 2 against the author's values, in six lines |
| `occ10_growth.csv`, `comparison.tsv` | the 40 values, and the gap of each one to the author's |
| `shares.tsv` | the three shares printed in the paper, and whether each of two denominators rounds to print |
| `wrong-versions.tsv` | how many values each wrong version gets right |
| `percentiles-verdict.tsv` | Figures 4 and 5: gaps, pass or fail |
| `row-counts.tsv`, `format-checks.tsv` | rows by sample after each step; ranges and codes of each variable |
| `choices.tsv`, `frozen_at.txt` | every choice, and when it was fixed |

**Not passed on.** The programs also write `out/private/`: employment counts by occupation and wages by percentile, made
from the IPUMS extract. They are not in this repository, and the terms of IPUMS are the reason. Anyone with the extract
gets them by running the commands. Do not publish that folder.
