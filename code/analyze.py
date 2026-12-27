"""Disproportionality analysis of MAUDE reports for spinal implants, by device type.

Tables (each cell counts reports that mention at least one term in the category):
  A. FDA product code x device-problem category
  B. FDA product code x patient-problem category
Sensitivity runs on A: without reports of type 'FDA Requested', and restricted to reports received 2019 onward.
Also writes reports_by_year.csv, which counts rows (report x product code) received per year from 1994 on,
FDA Requested versus other report types, and summary.json with the descriptive counts.

Usage:
  python code/analyze.py                      # newest data/raw/maude_spine_*.csv
  python code/analyze.py --input <pull.csv>   # a named pull
Outputs go to data/results/, or to the folder given with --out.
"""
import argparse, json
from collections import Counter
from pathlib import Path

import pandas as pd

from categories import DEV, PAT, NONINFORMATIVE_DEV
from ebgm import run
from pull_maude import CODES

ROOT = Path(__file__).resolve().parents[1]
PEDICLE = [c for c, (_, group) in CODES.items() if group == "Pedicle screw"]
MIN_REPORTS = 100          # device types with fewer reports are left out of the tables
SIGNAL = 2.0               # EB05 threshold


def load(path):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df = df.drop_duplicates(["mdr_report_key", "product_code"]).reset_index(drop=True)
    df["year"] = df.date_received.str[:4].astype(int)
    df["code_label"] = df.product_code.map(lambda c: f"{c} · {CODES[c][0]}")
    dev_map = {t: c for c, ts in DEV.items() for t in ts}
    pat_map = {t: c for c, ts in PAT.items() for t in ts}
    df["dev_cats"] = df.product_problems.map(lambda s: sorted({dev_map[t] for t in s.split("|") if t in dev_map}))
    df["pat_cats"] = df.patient_problems.map(lambda s: sorted({pat_map[t] for t in s.split("|") if t in pat_map}))
    unmapped = Counter(t for s in df.product_problems for t in s.split("|")
                       if t and t not in dev_map and t not in NONINFORMATIVE_DEV)
    print("unmapped device terms (mentions):", sum(unmapped.values()), "most common:", unmapped.most_common(8))
    return df


def table(frame, cat_col):
    ex = frame[["code_label", cat_col]].explode(cat_col).dropna().reset_index(drop=True)
    t = pd.crosstab(ex["code_label"].values, ex[cat_col].values)
    t.index.name, t.columns.name = "code_label", cat_col
    keep = frame["code_label"].value_counts()
    return t.loc[[i for i in t.index if keep.get(i, 0) >= MIN_REPORTS]]


def fit(t, label):
    res, prior = run(t)
    res.insert(0, "table", label)
    print(f"[{label}] {t.shape[0]} device types x {t.shape[1]} categories, N={int(t.values.sum())}")
    return res, {k: float(v) for k, v in prior.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="pull CSV written by pull_maude.py (default: newest in data/raw/)")
    ap.add_argument("--out", default=str(ROOT / "data" / "results"))
    a = ap.parse_args()
    src = Path(a.input) if a.input else sorted((ROOT / "data" / "raw").glob("maude_spine_*.csv"))[-1]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    df = load(src)
    print("input", src.name, "rows", len(df), "reports", df.mdr_report_key.nunique())

    tA, tB = table(df, "dev_cats"), table(df, "pat_cats")
    tA_nofda = table(df[df.mfr_report_type != "FDA Requested"], "dev_cats")
    tA_2019 = table(df[df.year >= 2019], "dev_cats")
    runs = {"A": fit(tA, "A_code_x_device_problem"), "B": fit(tB, "B_code_x_patient_problem"),
            "A_without_FDA_requested": fit(tA_nofda, "A_without_FDA_requested"),
            "A_2019_onward": fit(tA_2019, "A_2019_onward")}

    tA.to_csv(out / "table_A_counts.csv"); tB.to_csv(out / "table_B_counts.csv")
    tA_nofda.to_csv(out / "table_A_without_FDA_requested_counts.csv"); tA_2019.to_csv(out / "table_A_2019_onward_counts.csv")
    cols = ["table", "item", "event", "n", "E", "RR", "EBGM", "EB05", "EB95", "Q1", "IC", "IC025"]
    for k, (res, _) in runs.items():
        res[cols].rename(columns={"item": "device_type", "event": "category"}).to_csv(out / f"ebgm_{k}.csv", index=False)

    yr = df.groupby(["year", df.mfr_report_type.eq("FDA Requested").map({True: "fda_requested", False: "other_report_types"})]).size().unstack(fill_value=0)
    yr = yr[yr.index >= 1994]
    yr.to_csv(out / "reports_by_year.csv")

    A, B = runs["A"][0], runs["B"][0]
    sig = pd.concat([A, B]); sig = sig[sig.EB05 >= SIGNAL]
    uniq = df.drop_duplicates("mdr_report_key")
    ps = df[df.product_code.isin(PEDICLE)]
    summary = {
        "input": src.name, "rows_report_x_code": int(len(df)), "reports": int(df.mdr_report_key.nunique()),
        "years_received": [int(df.year.min()), int(df.year.max())], "product_codes": len(CODES),
        "device_types_in_tables": int(tA.shape[0]),
        "device_types_below_min": sorted(c for c in CODES if (df.product_code == c).sum() < MIN_REPORTS),
        "rows_by_code": {c: int((df.product_code == c).sum()) for c in CODES},
        "reports_listing_two_in_scope_codes": int((df.mdr_report_key.value_counts() > 1).sum()),
        "rows_with_more_than_one_in_scope_code": int(df.n_devices_in_scope.astype(int).gt(1).sum()),
        "manufacturer_report_rows": int((df.report_source_code == "Manufacturer report").sum()),
        "manufacturer_reports": int((uniq.report_source_code == "Manufacturer report").sum()),
        "pedicle_screw_rows": int(len(ps)),
        "device_problem_terms": len({t for s in df.product_problems for t in s.split("|") if t}),
        "patient_problem_terms": len({t for s in df.patient_problems for t in s.split("|") if t}),
        "device_problem_mentions_Break": int(df.product_problems.str.split("|").map(lambda l: "Break" in l).sum()),
        "rows_no_informative_device_problem": int(df.dev_cats.map(len).eq(0).sum()),
        "rows_no_informative_patient_problem": int(df.pat_cats.map(len).eq(0).sum()),
        "death_rows": int((df.event_type == "Death").sum()), "death_reports": int((uniq.event_type == "Death").sum()),
        "summary_report_rows": int((df.summary_report_flag == "Y").sum()),
        "fda_requested_rows": int((df.mfr_report_type == "FDA Requested").sum()),
        "fda_requested_rows_2011_2016": int(((df.mfr_report_type == "FDA Requested") & df.year.between(2011, 2016)).sum()),
        "rows_by_year": {int(k): int(v) for k, v in df.year.value_counts().sort_index().items()},
        "cells": {k: {"total": int(len(r)), "eb05_ge_2": int((r.EB05 >= SIGNAL).sum())} for k, (r, _) in runs.items()},
        "signal_cells_with_ic025_above_0": f"{int((sig.IC025 > 0).sum())} of {len(sig)}",
        "priors": {k: p for k, (_, p) in runs.items()},
        "category_map": {"device": DEV, "patient": PAT, "device_terms_left_out": sorted(NONINFORMATIVE_DEV)},
    }
    json.dump(summary, open(out / "summary.json", "w"), indent=1, ensure_ascii=False)

    show = ["item", "event", "n", "E", "RR", "EBGM", "EB05", "IC025"]
    print("\nA, top cells by EB05"); print(A.sort_values("EB05", ascending=False).head(10)[show].round(2).to_string(index=False))
    print("\nB, top cells by EB05"); print(B.sort_values("EB05", ascending=False).head(12)[show].round(2).to_string(index=False))
    print("\ncells with EB05 >= 2:", {k: v["eb05_ge_2"] for k, v in summary["cells"].items()})


if __name__ == "__main__":
    main()
