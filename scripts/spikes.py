import numpy as np
import pandas as pd
import glob
import os
from datetime import datetime
print("Building Spike Engine...")
# ---------------------------------
# LOAD ONLY BHAVCOPY FILES
# ---------------------------------
files = glob.glob(
    "data/sec_bhavdata_full_*.csv"
)
print("Files found:", len(files))
all_data = []
for file in files:
    print("Reading:", file)
    # Read CSV
    df = pd.read_csv(file)
    # Clean column names
    df.columns = (
        df.columns
        .str.strip()
        .str.replace(" ", "_")
    )
    # Extract date from filename
    filename = os.path.basename(file)
    date_text = (
        filename
        .replace("sec_bhavdata_full_", "")
        .replace(".csv", "")
    )
    file_date = datetime.strptime(
        date_text,
        "%d%m%Y"
    )
    # Add date column
    df["date"] = file_date
    all_data.append(df)
# Merge all files
master_df = pd.concat(
    all_data,
    ignore_index=True
)
# ---------------------------------
# LOAD MCAP FILE
# ---------------------------------
# AUTO DETECT LATEST MCAP FILE

mcap_files = glob.glob("data/mcap*.csv")

latest_mcap = max(
    mcap_files,
    key=os.path.getctime
)

print(f"Using MCAP file: {latest_mcap}")

mcap_df = pd.read_csv(latest_mcap)
# Clean columns
mcap_df.columns = (
    mcap_df.columns
    .str.strip()
    .str.replace(" ", "_")
)
# Rename columns
mcap_df = mcap_df.rename(columns={
    "Symbol": "symbol",
    "Market_Cap(Rs.)": "market_cap"
})
# Keep only required cols
mcap_df = mcap_df[[
    "symbol",
    "market_cap"
]]
# Clean symbols
mcap_df["symbol"] = (
    mcap_df["symbol"]
    .astype(str)
    .str.strip()
)
# Rename SYMBOL first
master_df = master_df.rename(columns={
    "SYMBOL": "symbol"
})
# Merge MCAP
master_df = master_df.merge(
    mcap_df,
    on="symbol",
    how="left"
)
# Convert MCAP to Cr
master_df["market_cap_cr"] = (
    pd.to_numeric(
        master_df["market_cap"],
        errors="coerce"
    )
    / 10000000
)
# ---------------------------------
# CLEAN DATA
# ---------------------------------
# Clean SERIES
master_df["SERIES"] = (
    master_df["SERIES"]
    .astype(str)
    .str.strip()
)
# Keep EQ only
master_df = master_df[
    master_df["SERIES"] == "EQ"
].copy()
print(
    "\nRows after EQ filter:",
    len(master_df)
)
# ---------------------------------
# RENAME COLUMNS
# ---------------------------------
master_df = master_df.rename(columns={
    "CLOSE_PRICE": "close",
    "AVG_PRICE": "avg_price",
    "TURNOVER_LACS": "turnover",
    "DELIV_QTY": "delivery_qty",
    "DELIV_PER": "delivery_pct",
    "Market Cap(Rs.)": "market_cap"
})
# ---------------------------------
# NUMERIC CONVERSION
# ---------------------------------
numeric_cols = [
    "close",
    "avg_price",
    "turnover",
    "delivery_qty",
    "delivery_pct"
]
for col in numeric_cols:
    master_df[col] = pd.to_numeric(
        master_df[col],
        errors="coerce"
    )
# Convert turnover from lakhs to crore
master_df["turnover"] = (
    master_df["turnover"] / 100
)
# Remove bad rows
master_df = master_df.dropna(
    subset=[
        "symbol",
        "delivery_qty",
        "delivery_pct"
    ]
)
# Sort properly
master_df = master_df.sort_values(
    by=["symbol", "date"]
)
# ---------------------------------
# LOAD MCAP FILE
# ---------------------------------
mcap_df = pd.read_csv(
    "data/mcap.csv"
)
# Clean columns
mcap_df.columns = (
    mcap_df.columns
    .str.strip()
    .str.replace(" ", "_")
)
print(mcap_df.columns.tolist())
# Rename symbol column
mcap_df = mcap_df.rename(columns={
    "Symbol": "symbol",
    "Market_Cap(Rs.)": "market_cap"
})
mcap_df = mcap_df[[
    "symbol",
    "market_cap"
]]
# Clean symbols
mcap_df["symbol"] = (
    mcap_df["symbol"]
    .astype(str)
    .str.strip()
)
# Valid stock universe
valid_symbols = set(
    mcap_df["symbol"]
)
# Keep only valid stocks
master_df = master_df[
    master_df["symbol"]
    .isin(valid_symbols)
].copy()
print(
    "\nRows after MCAP filter:",
    len(master_df)
)
# ---------------------------------
# DELIVERY SPIKE
# ---------------------------------
# Previous 10-session avg delivery
master_df["avg_prev_10d_delivery"] = (
    master_df
    .groupby("symbol")["delivery_qty"]
    .transform(
        lambda x:
        x.shift(1)
        .rolling(
            10,
            min_periods=10
        )
        .mean()
    )
)
# Delivery spike
master_df["delivery_spike"] = (
    master_df["delivery_qty"]
    /
    master_df["avg_prev_10d_delivery"]
)
# Spike qualification
master_df["is_spike"] = (
    (
        master_df["delivery_spike"]
        > 1.5
    )
    &
    (
        master_df["delivery_pct"]
        >= 35
    )
)
# ---------------------------------
# PERSISTENCE COUNT
# ---------------------------------
master_df["persistence_count"] = (
    master_df
    .groupby("symbol")["is_spike"]
    .transform(
        lambda x:
        x.rolling(
            10,
            min_periods=10
        )
        .sum()
        .fillna(0)
    )
)
# ---------------------------------
# FRESH / REPEAT
# ---------------------------------
master_df["spike_type"] = None
# FRESH
master_df.loc[
    master_df["is_spike"]
    &
    (
        master_df["persistence_count"]
        == 1
    ),
    "spike_type"
] = "FRESH"
# REPEAT
master_df.loc[
    master_df["is_spike"]
    &
    (
        master_df["persistence_count"]
        >= 2
    ),
    "spike_type"
] = "REPEAT"
# ---------------------------------
# DELIVERY VALUE (₹ CR)
# ---------------------------------
master_df["delivery_value_cr"] = (
    (
        master_df["avg_price"]
        *
        master_df["delivery_qty"]
    )
    /
    10000000
)
master_df["delivery_value_cr"] = (
    master_df["delivery_value_cr"]
    .round(2)
)
# ---------------------------------
# PRICE CHANGE %
# ---------------------------------

master_df["prev_close"] = (
    master_df
    .groupby("symbol")["close"]
    .shift(1)
)

master_df["chg_pct"] = (
    (
        master_df["close"]
        -
        master_df["prev_close"]
    )
    /
    master_df["prev_close"]
) * 100

master_df["chg_pct"] = (
    master_df["chg_pct"]
    .round(1)
)
# ---------------------------------
# PRICE CHANGE %
# ---------------------------------

master_df["prev_close"] = (
    master_df
    .groupby("symbol")["close"]
    .shift(1)
)

master_df["chg_pct"] = (
    (
        master_df["close"]
        -
        master_df["prev_close"]
    )
    /
    master_df["prev_close"]
) * 100

master_df["chg_pct"] = (
    master_df["chg_pct"]
    .round(1)
)
# ---------------------------------
# DOD TURNOVER MULTIPLE
# ---------------------------------
master_df["prev_turnover"] = (
    master_df
    .groupby("symbol")["turnover"]
    .shift(1)
)
master_df["dod_turnover"] = (
    master_df["turnover"]
    /
    master_df["prev_turnover"]
)
master_df["dod_turnover"] = (
    master_df["dod_turnover"]
    .round(1)
)
# ---------------------------------
# LOAD PD FILE (52W DATA)
# ---------------------------------
# AUTO DETECT LATEST PD FILE

pd_files = glob.glob("data/pd*.csv")

latest_pd = max(
    pd_files,
    key=os.path.getctime
)

print(f"Using PD file: {latest_pd}")

pd_df = pd.read_csv(latest_pd)
# Clean columns
pd_df.columns = (
    pd_df.columns
    .str.strip()
    .str.replace(" ", "_")
)
# EQ only
pd_df = pd_df[
    pd_df["SERIES"]
    .astype(str)
    .str.strip()
    == "EQ"
].copy()
# Keep required cols
pd_df = pd_df[
    [
        "SYMBOL",
        "HI_52_WK",
        "LO_52_WK"
    ]
]
# Rename
pd_df = pd_df.rename(columns={
    "SYMBOL": "symbol",
    "HI_52_WK": "high_52w",
    "LO_52_WK": "low_52w"
})
# Numeric conversion
pd_df["high_52w"] = pd.to_numeric(
    pd_df["high_52w"],
    errors="coerce"
)
pd_df["low_52w"] = pd.to_numeric(
    pd_df["low_52w"],
    errors="coerce"
)
# Merge
master_df = master_df.merge(
    pd_df,
    on="symbol",
    how="left"
)
master_df["market_cap_cr"] = (
    pd.to_numeric(
        master_df["market_cap"],
        errors="coerce"
    )
    / 10000000
)
# Remove invalid rows
master_df = master_df[
    (
        master_df["high_52w"]
        >
        master_df["low_52w"]
    )
].copy()
# ---------------------------------
# 52W POSITION
# ---------------------------------
master_df["position_52w"] = (
    (
        master_df["close"]
        -
        master_df["low_52w"]
    )
    /
    (
        master_df["high_52w"]
        -
        master_df["low_52w"]
    )
) * 100
master_df["position_52w"] = (
    master_df["position_52w"]
    .round(0)
)
# ---------------------------------
# 52W ZONES
# ---------------------------------
master_df["zone_52w"] = "MID RANGE"
master_df.loc[
    master_df["position_52w"] >= 90,
    "zone_52w"
] = "NEAR HIGH"
master_df.loc[
    (
        master_df["position_52w"] >= 75
    )
    &
    (
        master_df["position_52w"] < 90
    ),
    "zone_52w"
] = "STRONG"
master_df.loc[
    (
        master_df["position_52w"] >= 20
    )
    &
    (
        master_df["position_52w"] < 40
    ),
    "zone_52w"
] = "WEAK"
master_df.loc[
    master_df["position_52w"] < 20,
    "zone_52w"
] = "NEAR LOW"
# ---------------------------------
# TODAY ONLY
# ---------------------------------
latest_date = (
    master_df["date"].max()
)
today_df = master_df[
    master_df["date"]
    == latest_date
].copy()
# Only spikes
spikes = today_df[
    today_df["is_spike"]
].copy()
# ---------------------------------
# SCORE
# ---------------------------------
spikes["score"] = (
    (
        spikes["delivery_spike"]
        * 0.70
    )
    +
    (
        spikes["delivery_pct"]
        * 0.30
    )
)
# Sort
spikes = spikes.sort_values(
    by="score",
    ascending=False
)
# Top 50
spikes = spikes.head(50)
# Roundings
spikes["delivery_spike"] = (
    spikes["delivery_spike"]
    .round(2)
)
spikes["delivery_pct"] = (
    spikes["delivery_pct"]
    .round(2)
)
spikes["score"] = (
    spikes["score"]
    .round(2)
)
spikes["persistence_count"] = (
    spikes["persistence_count"]
    .astype(int)
)
# ---------------------------------
# OUTPUT COLUMNS
# ---------------------------------
columns_to_show = [
    "symbol",
    "close",
    "delivery_value_cr",
    "dod_turnover",
    "delivery_spike",
    "delivery_pct",
    "persistence_count",
    "position_52w",
    "zone_52w",
    "score"
]
# ---------------------------------
# FRESH
# ---------------------------------
fresh_spikes = spikes[
    spikes["spike_type"] == "FRESH"
]
print("\n")
print("=" * 60)
print("FRESH SPIKES")
print("=" * 60)
print(
    fresh_spikes[
        columns_to_show
    ]
)
# ---------------------------------
# REPEAT
# ---------------------------------
repeat_spikes = spikes[
    spikes["spike_type"] == "REPEAT"
]
print("\n")
print("=" * 60)
print("REPEAT SPIKES")
print("=" * 60)
print(
    repeat_spikes[
        columns_to_show
    ]
)
# ---------------------------------
# EXPORT CSV
# ---------------------------------
spikes.to_csv(
    "output/final_spikes.csv",
    index=False
)
print("\nCSV exported successfully.")
# ---------------------------------
# EXPORT FULL HISTORY
# ---------------------------------
master_df.to_csv(
    "output/full_history.csv",
    index=False
)
print(
    "\nFull history exported successfully."
)
# ---------------------------------
from pathlib import Path
# ---------------------------------
# BASE DIRECTORY
# ---------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
# ---------------------------------
# RADAR UI PUBLIC FOLDER
# ---------------------------------
PUBLIC_DIR = BASE_DIR / "radar-ui" / "public"
# Create folder if missing
PUBLIC_DIR.mkdir(
    parents=True,
    exist_ok=True
)
# ---------------------------------
# EXPORT SIGNALS JSON
# ---------------------------------
# # FINAL FILTER

spikes = spikes[
    spikes["market_cap_cr"] >= 1000
]

# EXPORT
# =========================
# JSON EXPORT
# =========================
import os
import json
output_dir = "radar-ui/public"
os.makedirs(output_dir, exist_ok=True)
# Clean NaN / inf values
signals_export = spikes.replace([np.inf, -np.inf], np.nan).fillna("")
history_export = master_df.replace([np.inf, -np.inf], np.nan).fillna("")
# Export signals
signals_export.to_json(
    f"{output_dir}/signals.json",
    orient="records",
    indent=2,
    date_format="iso"
)
# Export history
history_export.to_json(
    f"{output_dir}/history.json",
    orient="records",
    indent=2,
    date_format="iso"
)
print("JSON export completed successfully.")
# ==========================================
# JSON EXPORT FOR REACT UI
# ==========================================
import os
import json
import numpy as np
output_dir = "../radar-ui/public"
os.makedirs(output_dir, exist_ok=True)
# ------------------------------------------
# CLEAN SPIKES DATA
# ------------------------------------------
signals_clean = spikes.copy()
signals_clean = signals_clean.replace(
    [np.inf, -np.inf],
    np.nan
)
signals_clean = signals_clean.fillna("")
signals_clean = signals_clean.astype(str)
# ------------------------------------------
# CLEAN HISTORY DATA
# ------------------------------------------
history_clean = master_df.copy()
history_clean = history_clean.replace(
    [np.inf, -np.inf],
    np.nan
)
history_clean = history_clean.fillna("")
history_clean = history_clean.astype(str)
# ------------------------------------------
# EXPORT SIGNALS.JSON
# ------------------------------------------
with open(
    f"{output_dir}/signals.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        signals_clean.to_dict(orient="records"),
        f,
        ensure_ascii=False
    )
print("signals.json exported")
# ------------------------------------------
# EXPORT HISTORY.JSON
# ------------------------------------------
with open(
    f"{output_dir}/history.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        history_clean.to_dict(orient="records"),
        f,
        ensure_ascii=False
    )
print("history.json exported")
print("JSON export completed successfully.")