# Code

Run from the repository root:
1. `python code/ebgm.py` checks the shrinker on a simulated table with two planted signals and one tiny cell.
2. `python code/pull_maude.py` writes `data/raw/maude_spine_YYYYMMDD.csv` and its pull log.
3. `python code/analyze.py [--input <pull.csv>] [--out <folder>]` writes the tables and results (default `data/results/`).
