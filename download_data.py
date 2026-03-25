"""
CAISO LMP Data Downloader
Downloads DAM (hourly) and RTPD (15-min, aggregated to hourly) LMP data for Summer 2025.

Nodes:
  DAM  → TH trading hubs:  TH_NP15_GEN-APND, TH_SP15_GEN-APND, TH_ZP26_GEN-APND
  RTPD → DLAP load zones:  DLAP_NP15-APND,   DLAP_SP15-APND,   DLAP_ZP26-APND

CAISO OASIS limits queries to 1 operating day at a time, so we loop day by day.
"""

import requests
import zipfile
import io
import os
import time
from datetime import date, timedelta
import pandas as pd

# --- Config ---
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
BASE_URL   = "https://oasis.caiso.com/oasisapi/SingleZip"

START_DATE = date(2025, 6, 1)
END_DATE   = date(2025, 8, 31)

SLEEP_BETWEEN_REQUESTS = 3  # seconds — be polite to OASIS

DAM_NODES  = ['TH_NP15_GEN-APND', 'TH_SP15_GEN-APND', 'TH_ZP26_GEN-APND']
RTPD_NODES = ['TH_NP15_GEN-APND', 'TH_SP15_GEN-APND', 'TH_ZP26_GEN-APND']

# Map zone names for consistent column values across both datasets
NODE_LABEL = {
    'TH_NP15_GEN-APND': 'NP15',
    'TH_SP15_GEN-APND': 'SP15',
    'TH_ZP26_GEN-APND': 'ZP26',
    'DLAP_NP15-APND':   'NP15',
    'DLAP_SP15-APND':   'SP15',
    'DLAP_ZP26-APND':   'ZP26',
}


def opr_day_to_utc(d):
    """CAISO operating day (PDT = UTC-7): midnight-to-midnight PDT = 07:00-07:00 UTC."""
    start = f"{d.strftime('%Y%m%d')}T07:00-0000"
    end   = f"{(d + timedelta(days=1)).strftime('%Y%m%d')}T07:00-0000"
    return start, end


def fetch_dam_day(opr_date, retries=2):
    start_dt, end_dt = opr_day_to_utc(opr_date)
    params = {
        "queryname":     "PRC_LMP",
        "market_run_id": "DAM",
        "startdatetime": start_dt,
        "enddatetime":   end_dt,
        "version":       "1",
        "resultformat":  "6",
    }
    for attempt in range(retries + 1):
        try:
            resp = requests.get(BASE_URL, params=params, timeout=60)
            resp.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
                csv_files = [n for n in z.namelist() if n.lower().endswith(".csv")]
                if not csv_files:
                    raise ValueError(f"No CSV in ZIP: {z.namelist()}")
                with z.open(csv_files[0]) as f:
                    df = pd.read_csv(f)
            df = df[df["NODE"].isin(DAM_NODES) & (df["LMP_TYPE"] == "LMP")].copy()
            df = df[["OPR_DT", "OPR_HR", "NODE", "MW"]].rename(columns={"MW": "LMP"})
            df["ZONE"] = df["NODE"].map(NODE_LABEL)
            return df
        except Exception as e:
            if attempt < retries:
                time.sleep(5)
            else:
                raise


def fetch_rtpd_day(opr_date, retries=2):
    start_dt, end_dt = opr_day_to_utc(opr_date)
    params = {
        "queryname":     "PRC_RTPD_LMP",
        "market_run_id": "RTPD",
        "startdatetime": start_dt,
        "enddatetime":   end_dt,
        "version":       "1",
        "resultformat":  "6",
    }
    for attempt in range(retries + 1):
        try:
            resp = requests.get(BASE_URL, params=params, timeout=60)
            resp.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
                csv_files = [n for n in z.namelist() if n.lower().endswith(".csv")]
                if not csv_files:
                    raise ValueError(f"No CSV in ZIP: {z.namelist()}")
                with z.open(csv_files[0]) as f:
                    df = pd.read_csv(f)
            # RTPD price column is PRC (not MW); filter to DLAP nodes + LMP only
            df = df[df["NODE"].isin(RTPD_NODES) & (df["LMP_TYPE"] == "LMP")].copy()
            # Aggregate 15-min intervals to hourly mean
            df = df.groupby(["OPR_DT", "OPR_HR", "NODE"])["PRC"].mean().reset_index()
            df = df.rename(columns={"PRC": "LMP"})
            df["ZONE"] = df["NODE"].map(NODE_LABEL)
            return df
        except Exception as e:
            if attempt < retries:
                time.sleep(5)
            else:
                raise


def download_all(fetch_fn, label):
    frames = []
    current   = START_DATE
    total_days = (END_DATE - START_DATE).days + 1
    day_num   = 0

    print(f"\n--- {label} ---")
    while current <= END_DATE:
        day_num += 1
        try:
            df = fetch_fn(current)
            frames.append(df)
            print(f"  [{day_num}/{total_days}] {current}  {len(df)} rows")
        except Exception as e:
            print(f"  [{day_num}/{total_days}] {current}  ERROR: {e}")
        current += timedelta(days=1)
        time.sleep(SLEEP_BETWEEN_REQUESTS)

    if not frames:
        print(f"  No data collected.")
        return None

    combined = pd.concat(frames, ignore_index=True)
    combined["OPR_DT"] = pd.to_datetime(combined["OPR_DT"])
    return combined.sort_values(["OPR_DT", "OPR_HR", "ZONE"]).reset_index(drop=True)


os.makedirs(OUTPUT_DIR, exist_ok=True)

# DAM — skip if already downloaded
dam_path = os.path.join(OUTPUT_DIR, "DAM_LMP_Summer2025.csv")
if os.path.exists(dam_path):
    print(f"\nDAM already exists, skipping: {dam_path}")
else:
    dam = download_all(fetch_dam_day, "Day-Ahead Market (DAM)")
    if dam is not None:
        dam.to_csv(dam_path, index=False)
        print(f"\nSaved: {dam_path}  ({len(dam)} rows)")

# RTPD — real-time 15-min aggregated to hourly
rtpd_path = os.path.join(OUTPUT_DIR, "RTPD_LMP_Summer2025.csv")
if os.path.exists(rtpd_path):
    print(f"RTPD already exists, skipping: {rtpd_path}")
else:
    rtpd = download_all(fetch_rtpd_day, "Real-Time Pre-Dispatch (RTPD)")
    if rtpd is not None:
        rtpd.to_csv(rtpd_path, index=False)
        print(f"Saved: {rtpd_path}  ({len(rtpd)} rows)")

print("\nDone.")
