"""
P1-c first-order: 基于 impact_zn 分层密度的 EPSA 人口 N_i 估计
注意：这是 placeholder，因 Census 网络不通无法拉 ACS block group。
等网络恢复后用真实 ACS 数据替换。
"""
from pathlib import Path
import pandas as pd
import geopandas as gpd

PROJ_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJ_DIR / "data"
VECTOR_DIR = DATA_DIR / "vector"

TOTAL_POP = 929744  # 2020 Census, Shelby County

# impact_zn 分层密度（人/km²）——基于孟菲斯城市形态的经验假设
# impact_zn=1 城市核心 → 高密度；zn=6 远郊门站 → 低密度
DENSITY_BY_ZONE = {
    1: 1200,   # 城市核心
    2: 800,    # 城市近郊
    3: 400,    # 郊区
    4: 150,    # 远郊
    5: 80,     # 农村
    6: 30,     # 门站/工业为主
}

epsa = gpd.read_file(VECTOR_DIR / "shelby_epsa.geojson")

# 初步分配
epsa["density_proxy"] = epsa["impact_zn"].map(DENSITY_BY_ZONE)
epsa["N_i_raw"] = epsa["area_sqkm"] * epsa["density_proxy"]

# 归一化到全县总人口
scale = TOTAL_POP / epsa["N_i_raw"].sum()
epsa["N_i"] = (epsa["N_i_raw"] * scale).round().astype(int)

print(f"Total EPSA area: {epsa['area_sqkm'].sum():.1f} km²")
print(f"Total population (normalized): {epsa['N_i'].sum():,}")
print(f"\n=== N_i by EPSA (sorted) ===")
out = epsa[["epsa_id", "epsa_name", "sub_type", "impact_zn", "restor_day", "area_sqkm", "N_i"]].sort_values("N_i", ascending=False)
print(out.to_string(index=False))

# 输出
out_csv = DATA_DIR / "epsa_population_N_i.csv"
out.to_csv(out_csv, index=False)
print(f"\nSaved: {out_csv}")

out_geojson = VECTOR_DIR / "shelby_epsa_with_pop.geojson"
epsa_out = epsa.drop(columns=["density_proxy", "N_i_raw"])
epsa_out.to_file(out_geojson, driver="GeoJSON")
print(f"Saved: {out_geojson}")

# 按 impact_zn 汇总
print(f"\n=== Population by impact_zn ===")
print(epsa.groupby("impact_zn").agg(
    n_epsa=("epsa_id", "count"),
    area_km2=("area_sqkm", "sum"),
    pop=("N_i", "sum"),
    density=("N_i", lambda x: x.sum() / epsa.loc[x.index, "area_sqkm"].sum())
).round(0).to_string())
