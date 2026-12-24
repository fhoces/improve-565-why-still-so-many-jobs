# Improvement report: employment change by occupation group, 1979 to 2012, without Stata

| | |
|---|---|
| Study | Why Are There Still So Many Jobs? The History and Future of Workplace Automation |
| Authors | David H. Autor, 2015 |
| Version used | Journal of Economic Perspectives 29(3), pages 3 to 30, https://doi.org/10.1257/jep.29.3.3, with the replication package openICPSR 113956, version V1 |
| Census score before | 4 of 7: licensed software, needs Stata |
| Census score after | 7 of 7: runs from raw public data and matches. Mark: code translated to Python; the author's six occupation crosswalks used as published |
| Date | 23 December 2026 |
| Done by | Claude Opus 5.6, under the census project's improvement protocol |
| Cost | 4.04 dollars at API list prices: 1.94 for the searches, the code and its checks and 2.10 for the second check and this repository |

## 1. Summary
The author published the code, but it needs Stata, and the package leaves out the Census files. This work translates the
code to Python and runs it on the public Census and American Community Survey files. All 40 values of Figure 2 (change in
employment for ten occupation groups in four periods) equal the author's own values, with a largest gap of 0.000002 log points.
A gap this small is the rounding of the author's file, which stores about seven digits.

## 2. What the authors published
The package on openICPSR (project 113956) was read on 18 November 2026. It holds three Stata programs, six occupation
crosswalks, a price index, and the plotted values of Figures 2, 4 and 5. It holds no Census data and says how to order them.
A web search and a search of the Harvard Dataverse gave no second package. A library index (EconPapers) lists two more files
on the journal's site, one of data and one that looks like a disclosure statement. The site refused the script and they were
not opened, so a difference between them and the package would not be known here.

## 3. What was improved
- **Figure 2 in Python** (`improved/code/01` to `03`). A line by line translation of the author's two programs. It reads the
  Census files, keeps civilians aged 16 to 64 outside institutions who are not unpaid family workers, weights each worker by
  hours and weeks, and sums by occupation group. It keeps the author's stops on weeks, occupations and groups.
- **Figures 4 and 5 in Python** (`improved/code/04`). Wage and employment changes along the skill ranking of occupations, with the
  smoother that Stata uses written out.
- **Tests** (`improved/test/`) on made-up data, and a second route to Figure 2 in another language.

## 4. How it was checked
The checks were run by the agent that wrote the code. A second agent then computed the 40 values and the
shares with code of its own, written before it opened this one, and later the wrong versions and Figures 4 and 5. It got the same results. The match rule and the wrong versions were fixed before any count
by occupation was computed (`improved/out/frozen_at.txt`).

| Check | Result |
|---|---|
| Figure 2, all 40 values within 1 log point and same sign (the rule that decides) | 40 of 40, largest gap 0.000002 |
| Figure 2, ratio of end to start employment within 4 percent and same sign | 40 of 40 |
| Do the author's values enter the calculation? The points were replaced by a constant and the programs run again | The 40 values stay the same and 0 of 40 match: they are read only for the comparison |
| Second route, in awk, without the crosswalk or reading code of the first | same 40 values at four decimals |
| Share of the four middle groups, printed 60, 49 and 46 percent (1979, 2007, 2012) | 60.1, 48.7 and 45.7 without agriculture in the total: pass. With agriculture in the total none of the three rounds to print: fail. A weak check: counting heads also gives the printed numbers |
| Agriculture at most 2.2 percent of employment in every year | **Fell short** in the first year, passes in the other four, with employment in full-time equivalents as in Figure 2. The note of the figure does not list the occupations it counts as agricultural. Heads in farm occupations alone pass in every year |
| Average weeks worked in the 2000 sample, six values in the author's code | pass, within 0.01 percent |
| Every worker has an occupation in the crosswalk; every crosswalk occupation has workers | pass |
| Figure 5, 500 smoothed values within 0.01 percentage points | 500 of 500, largest gap 0.0000001 |
| Figure 4, 500 smoothed values within 1 log point | 500 of 500, largest gap 0.001 |

**Wrong versions of Figure 2.** Nine of the eleven fail the rule: no hours and weeks, no weeks, no person weights, all ages, the
wrong crosswalk in 1990 or in 2012, one year in place of the three pooled, agriculture counted with operators, and no
change at all. (The one-year version fails mostly because its weights add up to a third of the population. With the weights
tripled, a check added after the results were seen, it still fails: 24 of 40 pass, largest gap 5.1.) Two small ones pass it: keeping people in institutions (largest gap 0.71) and keeping unpaid family workers
(0.19). So the rule alone would not catch those two. The exact agreement does: at two decimals they equal the author's
values in 2 and 9 cases of 40.

**Wrong versions of Figures 4 and 5.** No smoothing fails for both. Wages of all workers fail for Figure 4. A bandwidth of 0.8
fails for Figure 5 and just passes for Figure 4 (largest gap 0.99), so the rule for Figure 4 is a weak one.

## 5. What it does not do
- It does not rebuild the occupation crosswalks. They are the author's files. They hold only pairs of codes, no
  count, weight or result. Four are the same line for line as the files on David Dorn's public data page. The one for 2012 was made by
  the author's research assistant from the double coding in IPUMS, with changes where needed. The sixth, the ten groups, is from
  Acemoglu and Autor (2011).
- It does not cover Figures 1, 3 and 6, which are not in the author's package.
- It does not judge whether the grouping of occupations or the sample is a good one.
- It does not pass on employment counts by occupation. The terms of IPUMS are the reason.

## 6. Choices the paper does not state
The author's code settles almost everything. What was left:

- **Denominator of the three printed shares.** The text says "employment" and no more. Both were computed. Without agriculture they round to the printed numbers.
- **Weights of the 2006-2008 file.** Used as delivered. They already add up to one population.
- **How Stata handles missing values and number storage.** Followed in the translation. It changes nothing visible.
- **Bandwidth of the smoother in Figures 4 and 5.** The code says 0.75 and the notes of both figures say 0.8. The code is
  followed, and only 0.75 gives the author's plotted values.

All of them are in `improved/out/choices.tsv`.

## 7. How to get the data
- **Census and American Community Survey files**: IPUMS USA, https://usa.ipums.org, free with a registration. One extract with
  five samples (1980 5%, 1990 5%, 2000 5%, 2006-2008 ACS 3-year, 2012 ACS), all persons, CSV format. Variables: MULTYEAR, PERWT,
  SEX, AGE, CLASSWKR and GQTYPE with their detailed versions, OCC, OCC1990, WKSWORK1, WKSWORK2, UHRSWORK, INCWAGE. The extract used
  here was made on 21 November 2026 and has 50,003,722 rows: 11,343,120, 12,501,046, 14,081,466, 8,965,060 and 3,113,030.
- **The author's package**: openICPSR project 113956, version V1, free with a sign-in.

The repository holds no data.

## 8. How to run it
Python 3.11, pandas 2.2.3, numpy 1.26.4. From the folder `improved/`: four commands, about three minutes, under 2 GB of memory.
They are in `improved/README.md`, with the two test commands and the second route.

## 9. Files
In `improved/`:

- `code/`: the reader of the extract and the four programs.
- `test/`: tests on made-up data, and the second route.
- `improved/out/`: the 40 values, their gaps to the author's, the checks, the choices and the time they were fixed.

The author's files and the plotted values as a file are not copied. The README says where they are.
