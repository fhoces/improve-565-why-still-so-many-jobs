# Improvement of "Why Are There Still So Many Jobs? The History and Future of Workplace Automation" (David H. Autor)

Journal of Economic Perspectives 29(3), 2015, pages 3 to 30.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: a Python translation of the
author's Stata code for Figures 2, 4 and 5, run on the public Census and American Community Survey files. Everything is in `improved/`. It
holds none of the author's files, no input data, and no employment count by occupation.

## Where to get the original materials

- **The paper**: https://doi.org/10.1257/jep.29.3.3.
- **The author's package** (Stata code, occupation crosswalks, price index, plotted values): openICPSR project 113956, version V1,
  https://doi.org/10.3886/E113956V1. Free, with a sign-in.
- **Census and American Community Survey files**: IPUMS USA, https://usa.ipums.org. Free, with a registration. The samples and variables
  to choose are in `improved/README.md`. The terms of IPUMS do not allow the files to be passed on.

## Running

Python 3 with pandas and numpy. The commands are in `improved/README.md`. The tests need no download. From `improved/`:

    python3 test/test_all.py
    python3 test/test_percentiles.py
