# Code and derived data for: Does MAUDE know which spine implants fail?

Code and class-level tables for an [issue of Spine Signal](https://davidkurlandmd.com/signal/does-maude-know/) by
[David B. Kurland, MD, PhD](https://davidkurlandmd.com). The analysis fits a gamma-Poisson
shrinker (DuMouchel 1999) to every MAUDE adverse-event report filed under the 22 FDA product codes for spinal implants,
by device type. Source: openFDA device adverse-event endpoint, queried September 24, 2026. The code was written with
AI assistance.

## Files
| Path | Contents |
|---|---|
| `code/pull_maude.py` | Pulls one row per (report, in-scope product code) from openFDA into `data/raw/` |
| `code/categories.py` | Maps MAUDE terms to 9 device-problem and 13 patient-problem categories |
| `code/ebgm.py` | Gamma-Poisson shrinker and BCPNN information component, with a check on a simulated table |
| `code/analyze.py` | Builds tables A and B and the sensitivity tables, fits the shrinker, counts rows by year |
| `data/results/table_A_counts.csv` | Product code x device-problem category, report counts |
| `data/results/table_B_counts.csv` | Product code x patient-problem category, report counts |
| `data/results/ebgm_A.csv`, `ebgm_B.csv` | One line per cell (issue Figures 1 and 2) |
| `data/results/*_without_FDA_requested*`, `*_2019_onward*` | Table A without `FDA Requested` reports, and from 2019 on |
| `data/results/reports_by_year.csv` | Rows received per year from 1994, `FDA Requested` versus other report types (issue Figure 4) |
| `data/results/summary.json` | Descriptive counts, fitted priors and the category maps |

Columns of the `ebgm_*.csv` files: `n` observed reports, `E` expected under independence of device type and category,
`RR` = n / E, `EBGM` posterior geometric mean of the ratio, `EB05` and `EB95` its 5th and 95th percentiles, `Q1`
posterior weight on prior component 1 (the components are unordered, so compare Q1 only within a table), `IC` and
`IC025` the information component and its 2.5th percentile. `summary.json` counts the cells with EB05 of 2 or more.

Counts are of rows, one per report and in-scope product code: 85,160 rows from 85,116 reports, since 40 reports list
two in-scope codes and 2 list three. `summary.json` gives row and report counts side by side for manufacturer
reports and deaths.

## Reproduce
```
conda env create -f code/environment.yml
conda activate spine-maude-signal
python code/ebgm.py
python code/pull_maude.py
python code/analyze.py --out data/results_new
```
The pull takes about 135 requests and 5 minutes and needs no API key. Without `--out`, `analyze.py` overwrites the
shipped `data/results/`. MAUDE grows and FDA revises past records, so a new pull will differ from these results in
recent years.

## Limits
Disproportionality generates hypotheses. Expected counts come from within the spine implant class, so a ratio compares
one spinal device type with the others; there is no count of implants in patients. FDA states that MAUDE data cannot
establish event rates or compare devices:
https://www.fda.gov/medical-devices/mandatory-reporting-requirements-manufacturers-importers-and-device-user-facilities/about-manufacturer-and-user-facility-device-experience-maude-database

10,572 rows carry the report type `FDA Requested`, 9,926 of them received from 2011 to 2016.
Terms that fit no category are left out, so 22,781 rows have no device-problem category and 60,481 have no
patient-problem category. The category maps are one reading of the MAUDE vocabulary. Device types with fewer than 100
rows are left out of a table: PHM, OQB, PLR and PWG throughout, and also JDN, MCV, MRW, NQP and OSH from 2019 on.
In the table A run without `FDA Requested` reports, one prior hyperparameter stops at the fitting bound; refitting with
wider bounds moves no EB05 by more than 0.006 and leaves the same two cells flagged.
Nothing here characterizes a device or a company as unsafe.

## References
- DuMouchel W. Bayesian data mining in large frequency tables, with an application to the FDA Spontaneous Reporting
  System. Am Stat. 1999;53(3):177-190. doi:10.1080/00031305.1999.10474456
- Norén GN, Hopstadius J, Bate A. Shrinkage observed-to-expected ratios for robust and transparent large-scale
  pattern discovery. Stat Methods Med Res. 2013;22(1):57-69. doi:10.1177/0962280211403604

To cite this repository, see `CITATION.cff`.

## License
Code in `code/`: MIT (`LICENSE`). Data in `data/`: CC BY 4.0 (`LICENSE-data`). The source records are US government
data in the public domain.
