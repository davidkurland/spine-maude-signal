"""Pull every MAUDE report for the spinal implant product codes from openFDA into a slim CSV.

One row per (report, in-scope product code). Raw JSON is not stored.
Writes data/raw/maude_spine_YYYYMMDD.csv and data/raw/pull_log_<CSV stem>.json. If that name is taken, a timestamp
is added. The CSV is written as <name>.csv.partial and renamed when the pull finishes.
"""
import csv, json, time, datetime as dt
from pathlib import Path
import requests

BASE = "https://api.fda.gov/device/event.json"
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CODES = {
    # code: (short label, group)
    "NKB": ("Thoracolumbosacral pedicle screw system", "Pedicle screw"),
    "MNI": ("Pedicle fixation orthosis (legacy code)", "Pedicle screw"),
    "MNH": ("Spondylolisthesis fixation orthosis", "Pedicle screw"),
    "OSH": ("Pedicle screw system, adolescent scoliosis", "Pedicle screw"),
    "MCV": ("Pedicle screw fixation system (class III legacy)", "Pedicle screw"),
    "KWP": ("Posterior interlaminal fixation (rods, hooks, plates)", "Posterior fixation"),
    "NQP": ("Posterior metal/polymer fusion system", "Posterior fixation"),
    "JDN": ("Spinal fixation implant (unspecified)", "Posterior fixation"),
    "NQW": ("Laminoplasty plate", "Posterior fixation"),
    "MRW": ("Facet screw system", "Posterior fixation"),
    "KWQ": ("Anterior intervertebral body fixation (plates)", "Anterior plate"),
    "MAX": ("Lumbar interbody fusion cage", "Interbody cage"),
    "ODP": ("Cervical interbody fusion cage", "Interbody cage"),
    "PHM": ("Thoracic interbody fusion cage", "Interbody cage"),
    "OVD": ("Lumbar cage with integrated fixation", "Interbody cage"),
    "OVE": ("Cervical cage with integrated fixation", "Interbody cage"),
    "OQB": ("Interbody graft containment device", "Interbody cage"),
    "MQP": ("Vertebral body replacement", "Vertebral body replacement"),
    "PLR": ("Cervical vertebral body replacement", "Vertebral body replacement"),
    "MJO": ("Intervertebral disc prosthesis", "Disc arthroplasty"),
    "QHP": ("Vertebral body tethering system", "Tether"),
    "PWG": ("Spinal fixation system (new code)", "Posterior fixation"),
}
FIELDS = ["mdr_report_key", "report_number", "product_code", "date_received", "date_of_event",
          "event_type", "report_source_code", "mfr_report_type", "summary_report_flag", "noe_summarized",
          "number_devices_in_event", "number_patients_in_event", "manufacturer_d_name", "manufacturer_name",
          "brand_name", "generic_name", "udi_di", "pma_pmn_number", "implant_date_year",
          "device_evaluated_by_manufacturer", "product_problems", "patient_problems", "outcomes", "n_devices_in_scope"]

S = requests.Session()
def get(params, tries=6):
    for k in range(tries):
        r = S.get(BASE, params=params, timeout=120)
        if r.status_code == 404:
            return {"results": [], "meta": {"results": {"total": 0}}}
        if r.status_code in (403, 429) or r.status_code >= 500:
            print("  retry", r.status_code, flush=True); time.sleep(15 * (k + 1)); continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"failed: {params}")

def total(search):
    return get({"search": search, "limit": 1})["meta"]["results"]["total"]

def year_ranges(search):
    """Split a search into yearly windows (monthly for large years) to stay under the 25,000 skip cap."""
    d = get({"search": search, "count": "date_received"})
    per_year = {}
    for r in d.get("results", []):
        per_year[r["time"][:4]] = per_year.get(r["time"][:4], 0) + r["count"]
    out = []
    for y, n in sorted(per_year.items()):
        if n <= 24000:
            out.append((f"{search} AND date_received:[{y}0101 TO {y}1231]", n))
        else:
            for m in range(1, 13):
                last = (dt.date(int(y) + (m == 12), (m % 12) + 1, 1) - dt.timedelta(days=1)).day
                sm = f"{search} AND date_received:[{y}{m:02d}01 TO {y}{m:02d}{last:02d}]"
                nm = total(sm)
                if nm: out.append((sm, nm))
    return out

def rows_from(rec, code):
    devs = rec.get("device") or []
    inscope = [d for d in devs if d.get("device_report_product_code") in CODES]
    d = next((x for x in inscope if x.get("device_report_product_code") == code), None)
    if d is None: return None
    pats = rec.get("patient") or []
    pp = sorted({p for pt in pats for p in (pt.get("patient_problems") or []) if p})
    outc = sorted({str(o) for pt in pats for o in (pt.get("sequence_number_outcome") or []) if o})
    return {
        "mdr_report_key": rec.get("mdr_report_key"), "report_number": rec.get("report_number"),
        "product_code": code, "date_received": rec.get("date_received"), "date_of_event": rec.get("date_of_event"),
        "event_type": rec.get("event_type"), "report_source_code": rec.get("report_source_code"),
        "mfr_report_type": rec.get("mfr_report_type"), "summary_report_flag": rec.get("summary_report_flag"),
        "noe_summarized": rec.get("noe_summarized"), "number_devices_in_event": rec.get("number_devices_in_event"),
        "number_patients_in_event": rec.get("number_patients_in_event"),
        "manufacturer_d_name": d.get("manufacturer_d_name"), "manufacturer_name": rec.get("manufacturer_name"),
        "brand_name": d.get("brand_name"), "generic_name": d.get("generic_name"), "udi_di": d.get("udi_di"),
        "pma_pmn_number": rec.get("pma_pmn_number"), "implant_date_year": d.get("implant_date_year"),
        "device_evaluated_by_manufacturer": d.get("device_evaluated_by_manufacturer"),
        "product_problems": "|".join(sorted({x for x in (rec.get("product_problems") or []) if x})),
        "patient_problems": "|".join(pp), "outcomes": "|".join(outc),
        "n_devices_in_scope": len({x.get("device_report_product_code") for x in inscope}),
    }

def main():
    stamp = dt.datetime.now().strftime("%Y%m%d")
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / f"maude_spine_{stamp}.csv"
    if out.exists() or out.with_name(out.name + ".partial").exists():
        out = RAW / f"maude_spine_{stamp}_{int(time.time())}.csv"
    partial = out.with_name(out.name + ".partial")
    log = {"pulled": dt.datetime.now().isoformat(), "codes": {}}
    nreq = 0
    with partial.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader()
        for code in CODES:
            base = f"device.device_report_product_code:{code}"
            n = total(base); nreq += 1
            windows = [(base, n)] if n <= 24000 else year_ranges(base)
            got = 0
            for s, nw in windows:
                for skip in range(0, nw, 999):
                    d = get({"search": s, "limit": 999, "skip": skip}); nreq += 1
                    for rec in d.get("results", []):
                        row = rows_from(rec, code)
                        if row: w.writerow(row); got += 1
                    time.sleep(0.45)
            log["codes"][code] = {"api_total": n, "rows": got}
            print(code, n, got, flush=True)
            if got != n:
                print(f"warning: {code} wrote {got} rows, API total {n}", flush=True)
    partial.rename(out)
    log["requests"] = nreq
    (RAW / f"pull_log_{out.stem}.json").write_text(json.dumps(log, indent=2))
    print("wrote", out, "requests", nreq)

if __name__ == "__main__":
    main()
