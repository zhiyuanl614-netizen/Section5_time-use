"""
用 TNSDC 2020 PL94-171 block group 真实人口数据校准 N_i
（无几何，无法做精确空间交集；用真实 block group 密度分布校准 impact_zn 分层参数）
"""
from pathlib import Path
import pandas as pd
import geopandas as gpd
import numpy as np

PROJ_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJ_DIR / "data"
VECTOR_DIR = DATA_DIR / "vector"
BOUNDARY_DIR = DATA_DIR / "boundary"

# 1. 加载 block group 人口 CSV
bg = pd.read_csv(BOUNDARY_DIR / "tnsdc_2020" / "blockgroup_pop.csv", dtype={"COUNTY": str, "TRACT": str, "BLKGRP": str})
print(f"Total TN block groups: {len(bg)}")

# 2. 筛选 Shelby County (COUNTY=157)
shelby_bg = bg[bg["COUNTY"] == "157"].copy()
print(f"Shelby County block groups: {len(shelby_bg)}")
print(f"Shelby total pop (sum): {shelby_bg['P0010001'].sum():,}")

# 3. 计算 block group 密度 (人/km²)
shelby_bg["area_km2"] = shelby_bg["AREALAND"] / 1e6
shelby_bg["density"] = shelby_bg["P0010001"] / shelby_bg["area_km2"]
shelby_bg = shelby_bg[shelby_bg["area_km2"] > 0]

print(f"\n=== Shelby block group density stats ===")
print(shelby_bg["density"].describe().round(0))

# 分位数
print(f"\nDensity quantiles:")
for q in [0.1, 0.25, 0.5, 0.75, 0.9]:
    print(f"  {int(q*100)}th percentile: {shelby_bg['density'].quantile(q):.0f} people/km²")

# 4. 加载 EPSA
epsa = gpd.read_file(VECTOR_DIR / "shelby_epsa.geojson")

# 5. 用真实 block group 密度分位数校准 impact_zn 分层密度
# impact_zn=1 城市核心 → 取密度 P75+
# impact_zn=2 城市近郊 → P50-P75
# impact_zn=3 郊区 → P25-P50
# impact_zn=4 远郊 → P10-P25
# impact_zn=5,6 农村 → <P10
q75 = shelby_bg["density"].quantile(0.75)
q50 = shelby_bg["density"].quantile(0.50)
q25 = shelby_bg["density"].quantile(0.25)
q10 = shelby_bg["density"].quantile(0.10)

print(f"\n=== Calibrated density by impact_zn (from real block group data) ===")
DENSITY_CALIBRATED = {
    1: q75,       # 城市核心 = P75
    2: q50,       # 近郊 = P50
    3: q25,       # 郊区 = P25
    4: q10,       # 远郊 = P10
    5: q10 * 0.5, # 农村
    6: q10 * 0.2, # 门站/工业
}
for zn, d in DENSITY_CALIBRATED.items():
    n = (epsa["impact_zn"] == zn).sum()
    print(f"  impact_zn={zn}: {d:.0f} people/km² ({n} EPSAs)")

# 6. 重新分配 N_i
epsa["N_i_raw"] = epsa["area_sqkm"] * epsa["impact_zn"].map(DENSITY_CALIBRATED)
scale = shelby_bg["P0010001"].sum() / epsa["N_i_raw"].sum()
epsa["N_i"] = (epsa["N_i_raw"] * scale).round().astype(int)

print(f"\n=== Calibrated N_i Summary ===")
print(f"Total pop: {epsa['N_i'].sum():,}")
out = epsa[["epsa_id", "epsa_name", "sub_type", "impact_zn", "restor_day", "area_sqkm", "N_i"]].sort_values("N_i", ascending=False)
print(out.to_string(index=False))

# 7. 保存
out_csv = DATA_DIR / "epsa_population_N_i_calibrated.csv"
out.to_csv(out_csv, index=False)
print(f"\nSaved: {out_csv}")

out_geojson = VECTOR_DIR / "shelby_epsa_with_pop_calibrated.geojson"
epsa_out = epsa.drop(columns=["N_i_raw"])
epsa_out.to_file(out_geojson, driver="GeoJSON")
print(f"Saved: {out_geojson}")

# 8. 按 impact_zn 汇总
print(f"\n=== Population by impact_zn (calibrated) ===")
summary = epsa.groupby("impact_zn").agg(
    n_epsa=("epsa_id", "count"),
    area_km2=("area_sqkm", "sum"),
    pop=("N_i", "sum"),
).round(0)
summary["density"] = (summary["pop"] / summary["area_km2"]).round(0)
summary["pct"] = (summary["pop"] / summary["pop"].sum() * 100).round(1)
print(summary.to_string())
