"""探查变电站母线数据"""
import pandas as pd
from pathlib import Path

PROJ = Path(r"C:\Users\995599\Desktop\shelby_data_extracted\shelby data")

buses = pd.read_csv(PROJ / "uploads" / "shelby_power_buses.csv")
print("=== Power Buses ===")
print(f"Shape: {buses.shape}")
print(f"Columns: {list(buses.columns)}")
print()
print(buses.head(10).to_string())
print()

subs = buses[buses["role"].str.contains("PQ_SUBSTATION", na=False)].copy()
print(f"\n=== PQ Substations: {len(subs)} ===")
print(f"Total load: {subs['pd_mw'].sum():.1f} MW")
print()
print("By raw_type:")
print(subs.groupby("raw_type")["pd_mw"].agg(["count", "sum"]).round(1))
print()
print("Substation list (sorted by load):")
print(subs[["bus_code", "raw_type", "base_kv", "pd_mw", "latitude", "longitude"]].sort_values("pd_mw", ascending=False).to_string(index=False))
