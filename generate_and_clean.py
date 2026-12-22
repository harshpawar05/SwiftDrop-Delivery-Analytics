import numpy as np
import pandas as pd

# Reproducible random seed so results stay consistent across runs
rng = np.random.default_rng(42)

N = 5000

zones = ["Mira Road", "Borivali", "Andheri", "Bandra", "Thane"]
zone_probs = [0.22, 0.20, 0.25, 0.15, 0.18]
zone_base_dist = {
    "Mira Road": 3.4,
    "Borivali": 3.8,
    "Andheri": 4.2,
    "Bandra": 3.6,
    "Thane": 4.5,
}
zone_coords = {
    "Mira Road": (19.2813, 72.8562),
    "Borivali": (19.2307, 72.8567),
    "Andheri": (19.1136, 72.8697),
    "Bandra": (19.0596, 72.8295),
    "Thane": (19.2183, 72.9781),
}

time_slots = [
    "Morning (9am-12pm)",
    "Lunch Peak (12pm-2pm)",
    "Afternoon (2pm-6pm)",
    "Dinner Peak (7pm-10pm)",
    "Late Night (10pm-12am)",
]
slot_probs = [0.12, 0.24, 0.16, 0.36, 0.12]

payment_modes = ["UPI", "Card", "COD"]
payment_probs = [0.52, 0.20, 0.28]

order_ids = [f"SD{10000 + i}" for i in range(N)]
selected_zones = rng.choice(zones, size=N, p=zone_probs)
selected_slots = rng.choice(time_slots, size=N, p=slot_probs)
selected_payments = rng.choice(payment_modes, size=N, p=payment_probs)
order_values = np.round(rng.uniform(140.0, 1200.0, size=N), 2)

# Distance (km)
distances = np.array([
    max(0.8, rng.normal(zone_base_dist[z], 1.6)) for z in selected_zones
], dtype=float)
distances = np.round(distances, 2)

# Prep time (mins) - higher during lunch & dinner peaks
prep_times = np.array([
    round(max(6.0, rng.normal(18.0, 6.0)) if "Peak" in slot else max(5.0, rng.normal(12.0, 4.0)), 1)
    for slot in selected_slots
], dtype=float)

# Rider assignment wait time (mins)
rider_wait = []
for slot in selected_slots:
    if "Dinner Peak" in slot:
        val = max(2.0, rng.normal(11.0, 5.0))
    elif "Lunch Peak" in slot:
        val = max(2.0, rng.normal(8.0, 4.0))
    else:
        val = max(1.0, rng.normal(4.5, 2.5))
    rider_wait.append(round(val, 1))
rider_wait = np.array(rider_wait, dtype=float)

# Transit time (mins) based on distance + peak congestion
transit_times = []
for dist, slot in zip(distances, selected_slots):
    speed_factor = 3.2 if "Peak" in slot else 2.4
    val = max(5.0, dist * speed_factor + rng.normal(3.0, 3.0))
    transit_times.append(round(val, 1))
transit_times = np.array(transit_times, dtype=float)

total_delivery_mins = np.round(prep_times + rider_wait + transit_times, 1)

# Cancellation probability rises when rider_wait > 12 or Dinner Peak + COD
statuses = []
cancel_reasons = []

for wait, slot, pay in zip(rider_wait, selected_slots, selected_payments):
    cancel_prob = 0.04
    if wait > 12:
        cancel_prob += 0.16
    if "Dinner Peak" in slot:
        cancel_prob += 0.05
    if pay == "COD":
        cancel_prob += 0.04

    if rng.random() < min(cancel_prob, 0.45):
        statuses.append("Cancelled")
        if wait > 12:
            cancel_reasons.append("Long Rider Assign Wait")
        elif pay == "COD":
            cancel_reasons.append("Customer Unavailable / COD Drop")
        else:
            cancel_reasons.append("High Prep / ETA Delay")
    else:
        statuses.append("Delivered")
        cancel_reasons.append("None")

raw_df = pd.DataFrame({
    "order_id": order_ids,
    "zone": selected_zones,
    "time_slot": selected_slots,
    "payment_mode": selected_payments,
    "order_value_inr": order_values,
    "distance_km": distances,
    "prep_time_min": prep_times,
    "rider_wait_min": rider_wait,
    "transit_time_min": transit_times,
    "total_time_min": total_delivery_mins,
    "order_status": statuses,
    "cancel_reason": cancel_reasons,
})

# Inject realistic "dirty data" issues for cleaning demonstration
dirty_df = raw_df.copy()

# 1. Duplicate rows
dup_rows = dirty_df.iloc[:25].copy()
dirty_df = pd.concat([dirty_df, dup_rows], ignore_index=True)

# 2. Missing values in prep_time_min and distance_km
null_idx_prep = rng.choice(dirty_df.index, size=40, replace=False)
dirty_df.loc[null_idx_prep, "prep_time_min"] = np.nan

null_idx_dist = rng.choice(dirty_df.index, size=30, replace=False)
dirty_df.loc[null_idx_dist, "distance_km"] = np.nan

# 3. Negative / invalid total_time_min and inconsistent status casing
neg_idx = rng.choice(dirty_df.index, size=15, replace=False)
dirty_df.loc[neg_idx, "total_time_min"] = -12.5

case_idx = rng.choice(dirty_df.index, size=50, replace=False)
dirty_df.loc[case_idx, "order_status"] = dirty_df.loc[case_idx, "order_status"].astype(str).str.lower()

# Save Raw CSV
dirty_df.to_csv("swiftdrop_raw_orders.csv", index=False)

# --- DATA CLEANING PIPELINE ---
clean_df = dirty_df.drop_duplicates(subset=["order_id"], keep="first").copy()

# Standardize text
clean_df["order_status"] = clean_df["order_status"].astype(str).str.strip().str.title()
clean_df["zone"] = clean_df["zone"].astype(str).str.strip()
clean_df["time_slot"] = clean_df["time_slot"].astype(str).str.strip()
clean_df["payment_mode"] = clean_df["payment_mode"].astype(str).str.strip()
clean_df["cancel_reason"] = clean_df["cancel_reason"].astype(str).str.strip()

# Map Mumbai zone coordinates (Latitude & Longitude for Power BI Map visual)
clean_df["latitude"] = clean_df["zone"].map(lambda z: zone_coords.get(z, (19.0760, 72.8777))[0]).astype(float)
clean_df["longitude"] = clean_df["zone"].map(lambda z: zone_coords.get(z, (19.0760, 72.8777))[1]).astype(float)

# Fill missing numeric values safely using medians
for col in ["prep_time_min", "rider_wait_min", "transit_time_min", "distance_km", "order_value_inr"]:
    med_val = float(clean_df[col].median())
    clean_df[col] = pd.to_numeric(clean_df[col], errors="coerce").fillna(med_val)

clean_df["total_time_min"] = pd.to_numeric(clean_df["total_time_min"], errors="coerce")

# Fix invalid negative or NaN total_time_min
invalid_time_mask = clean_df["total_time_min"].isna() | (clean_df["total_time_min"] <= 0)
clean_df.loc[invalid_time_mask, "total_time_min"] = np.round(
    clean_df.loc[invalid_time_mask, "prep_time_min"]
    + clean_df.loc[invalid_time_mask, "rider_wait_min"]
    + clean_df.loc[invalid_time_mask, "transit_time_min"],
    1,
)
clean_df["total_time_min"] = np.round(clean_df["total_time_min"], 1)
clean_df["prep_time_min"] = np.round(clean_df["prep_time_min"], 1)
clean_df["rider_wait_min"] = np.round(clean_df["rider_wait_min"], 1)
clean_df["transit_time_min"] = np.round(clean_df["transit_time_min"], 1)
clean_df["distance_km"] = np.round(clean_df["distance_km"], 2)
clean_df["order_value_inr"] = np.round(clean_df["order_value_inr"], 2)

# SLA & Delay flags (SLA target = 35 mins for delivered orders)
SLA_TARGET_MIN = 35.0
clean_df["is_delayed"] = np.where(
    (clean_df["order_status"] == "Delivered") & (clean_df["total_time_min"] > SLA_TARGET_MIN),
    1,
    0,
).astype(int)

clean_df["delay_mins"] = np.where(
    clean_df["is_delayed"] == 1,
    np.round(clean_df["total_time_min"] - SLA_TARGET_MIN, 1),
    0.0,
).astype(float)

# Identify primary bottleneck source
def bottleneck_source(row):
    if row["order_status"] == "Cancelled":
        return "Cancelled"
    max_part = max(row["prep_time_min"], row["rider_wait_min"], row["transit_time_min"])
    if max_part == row["prep_time_min"]:
        return "Merchant Prep"
    elif max_part == row["rider_wait_min"]:
        return "Rider Assignment"
    return "Transit / Traffic"

clean_df["primary_bottleneck"] = clean_df.apply(bottleneck_source, axis=1)

# Save Clean CSV
clean_df.to_csv("swiftdrop_clean_orders.csv", index=False)

# Zone Summary for Excel & Power BI Map / Hub view
zone_rows = []
for z in zones:
    sub = clean_df[clean_df["zone"] == z]
    total_cnt = len(sub)
    deliv_sub = sub[sub["order_status"] == "Delivered"]
    canc_sub = sub[sub["order_status"] == "Cancelled"]
    deliv_cnt = len(deliv_sub)
    canc_cnt = len(canc_sub)

    canc_rate = round((canc_cnt / total_cnt) * 100, 2) if total_cnt > 0 else 0.0
    delay_rate = round((deliv_sub["is_delayed"].mean()) * 100, 2) if deliv_cnt > 0 else 0.0
    avg_tot = round(float(deliv_sub["total_time_min"].mean()), 1) if deliv_cnt > 0 else 0.0
    avg_del = round(float(deliv_sub["delay_mins"].mean()), 1) if deliv_cnt > 0 else 0.0
    lost_gmv = round(float(canc_sub["order_value_inr"].sum()), 2) if canc_cnt > 0 else 0.0
    tot_gmv = round(float(sub["order_value_inr"].sum()), 2) if total_cnt > 0 else 0.0

    zone_rows.append({
        "zone": z,
        "latitude": zone_coords[z][0],
        "longitude": zone_coords[z][1],
        "total_orders": total_cnt,
        "delivered_orders": deliv_cnt,
        "cancelled_orders": canc_cnt,
        "cancellation_rate_pct": canc_rate,
        "delivered_delay_rate_pct": delay_rate,
        "avg_delivered_min": avg_tot,
        "avg_delay_min": avg_del,
        "lost_gmv_inr": lost_gmv,
        "total_gmv_inr": tot_gmv,
    })

zone_summary = pd.DataFrame(zone_rows)

# Export multi-sheet Excel file
try:
    with pd.ExcelWriter("swiftdrop_delivery_data.xlsx", engine="openpyxl") as writer:
        dirty_df.to_excel(writer, sheet_name="Raw_Orders", index=False)
        clean_df.to_excel(writer, sheet_name="Clean_Orders", index=False)
        zone_summary.to_excel(writer, sheet_name="Zone_Summary", index=False)
    excel_status = "swiftdrop_delivery_data.xlsx created (3 sheets: Raw_Orders, Clean_Orders, Zone_Summary)"
except Exception as e:
    excel_status = f"Excel export skipped ({e}). CSV files are ready!"

total_orders = len(clean_df)
cancelled_orders = int((clean_df["order_status"] == "Cancelled").sum())
delivered_orders = int((clean_df["order_status"] == "Delivered").sum())
delayed_orders = int(((clean_df["order_status"] == "Delivered") & (clean_df["is_delayed"] == 1)).sum())

print("Raw rows:", len(dirty_df))
print("Clean rows:", total_orders)
print("Overall Cancellation Rate (%):", round((cancelled_orders / total_orders) * 100, 2) if total_orders else 0.0)
print("Delivered Delay Rate (%):", round((delayed_orders / delivered_orders) * 100, 2) if delivered_orders else 0.0)
print(excel_status)