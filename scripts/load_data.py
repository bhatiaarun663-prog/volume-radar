import pandas as pd
import glob
import os
from datetime import datetime

print("Loading NSE files...")

# Find all bhavcopy files
files = glob.glob("data/*.csv")

print("Files found:", len(files))

all_data = []

# Read every file
for file in files:

    print("Reading:", file)

    # Read CSV
    df = pd.read_csv(file)

    # Remove hidden spaces
    df.columns = df.columns.str.strip()

    # Get filename
    filename = os.path.basename(file)

    # Extract date from filename
    date_text = filename.replace(
        "sec_bhavdata_full_",
        ""
    ).replace(".csv", "")

    # Convert to proper date
    file_date = datetime.strptime(
        date_text,
        "%d%m%Y"
    )

    # Add date column
    df["date"] = file_date

    all_data.append(df)

# Merge all files
master_df = pd.concat(all_data)

print("\nRows before cleaning:",
      len(master_df))

# Clean SERIES column
master_df["SERIES"] = (
    master_df["SERIES"]
    .astype(str)
    .str.strip()
)

# Keep only EQ stocks
master_df = master_df[
    master_df["SERIES"] == "EQ"
]

print("Rows after EQ filter:",
      len(master_df))

# Rename columns
master_df = master_df.rename(columns={

    "SYMBOL": "symbol",
    "PREV_CLOSE": "prev_close",
    "OPEN_PRICE": "open",
    "HIGH_PRICE": "high",
    "LOW_PRICE": "low",
    "CLOSE_PRICE": "close",
    "TTL_TRD_QNTY": "volume",
    "TURNOVER_LACS": "turnover",
    "NO_OF_TRADES": "trades",
    "DELIV_QTY": "delivery_qty",
    "DELIV_PER": "delivery_pct"

})

# Convert numeric columns
numeric_cols = [
    "prev_close",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "turnover",
    "trades",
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

# Sort data properly
master_df = master_df.sort_values(
    by=["symbol", "date"]
)

# Price Change %
master_df["price_change_pct"] = (
    (
        master_df["close"]
        - master_df["prev_close"]
    )
    /
    master_df["prev_close"]
) * 100

# 10-day average delivery quantity
master_df["avg_10d_delivery"] = (

    master_df
    .groupby("symbol")["delivery_qty"]
    .transform(
        lambda x:
        x.rolling(10).mean()
    )

)

# Delivery Spike
master_df["delivery_spike"] = (
    master_df["delivery_qty"]
    /
    master_df["avg_10d_delivery"]
)

# Get latest trading day
latest_date = (
    master_df["date"].max()
)

today_df = master_df[
    master_df["date"]
    == latest_date
]

# Apply filters
spikes = today_df[

    (
        today_df["delivery_spike"]
        > 2
    )

    &

    (
        today_df["delivery_pct"]
        > 50
    )

    &

    (
        today_df["turnover"]
        > 5
    )

]

# Sort strongest spikes
spikes = spikes.sort_values(
    by="delivery_spike",
    ascending=False
)

print("\nTOP DELIVERY SPIKES TODAY\n")

print(

    spikes[
        [
            "symbol",
            "close",
            "delivery_spike",
            "delivery_pct",
            "turnover",
            "price_change_pct"
        ]
    ]
    .head(30)

)