"""
P1-b: S1-S4 切负荷情景表
方法链: DPH = Σ_i [ α_i × D(t) × N_i ] × Δt
  - α_i = L_i / P_i (切负荷比例, 二分: 0 or 1 for 变电站退出)
  - D(t) = 时变中断严重度指数 (来自 ATUS + 实证 w_k)
  - N_i = EPSA 受影响人口 (校准版)
  - Δt = 中断持续时间

设计思路:
  S1: 城市核心区 (impact_zn=1) 故障 — 高人口、高负荷
  S2: 城市核心+近郊 (zn=1+2) 故障 — 城市圈级
  S3: 远郊+农村 (zn=3-6) 故障 — 低人口、大面积
  S4: 全县大停电 (zn=1-6) — 极端情景
  每个情景计算 工作日午间(12:00) vs 凌晨(03:00) 的 DPH 差异
"""
import pandas as pd
import geopandas as gpd
from pathlib import Path
import numpy as np

PROJ = Path(r"C:\Users\995599\Desktop\shelby_data_extracted\shelby data")

# ========== 1. 加载数据 ==========
epsa = gpd.read_file(PROJ / "data" / "vector" / "shelby_epsa_with_pop_calibrated.geojson")
print(f"EPSA loaded: {len(epsa)}")

# 总负荷 1003 MW (37 个带负荷变电站)
TOTAL_LOAD_MW = 1003.0
TOTAL_POP = epsa["N_i"].sum()
print(f"Total pop: {TOTAL_POP:,}")
print(f"Total load: {TOTAL_LOAD_MW:.0f} MW")

# ========== 2. 按 impact_zn 分配负荷 ==========
# 假设: 负荷密度 > 人口密度 (商业/工业密集区)
# zn=1 (城市核心): 65% 负荷 (商业密集)
# zn=2 (近郊): 25% 负荷
# zn=3 (郊区): 8% 负荷
# zn=4-6 (远郊/农村): 2% 负荷
LOAD_SHARE = {1: 0.65, 2: 0.25, 3: 0.08, 4: 0.015, 5: 0.003, 6: 0.002}

zn_summary = epsa.groupby("impact_zn").agg(
    n_epsa=("epsa_id", "count"),
    area_km2=("area_sqkm", "sum"),
    pop=("N_i", "sum"),
).round(1)
zn_summary["pop_pct"] = (zn_summary["pop"] / TOTAL_POP * 100).round(1)
zn_summary["load_share"] = zn_summary.index.map(LOAD_SHARE)
zn_summary["load_mw"] = (zn_summary["load_share"] * TOTAL_LOAD_MW).round(1)

print("\n=== Impact Zone Summary ===")
print(zn_summary.to_string())

# ========== 3. D(t) 时间点取值 ==========
# 从之前的 D(t) 曲线提取关键时间点 (实证权重版)
# 工作日 D(t) 大致值 (基于之前 v2 图):
#   03:00 凌晨: ~0.25 (睡觉为主)
#   08:00 早高峰: ~0.55 (通勤+工作)
#   12:00 午间: ~0.65 (工作+午餐)
#   19:00 晚高峰: ~0.50 (回家+休闲)
#   23:00 夜间: ~0.30 (准备睡觉)
D_WEEKDAY = {
    "03:00": 0.25,
    "08:00": 0.55,
    "12:00": 0.65,
    "19:00": 0.50,
    "23:00": 0.30,
}
D_WEEKEND = {
    "03:00": 0.20,
    "10:00": 0.40,
    "14:00": 0.45,
    "19:00": 0.42,
    "23:00": 0.25,
}

# ========== 4. 定义 S1-S4 情景 ==========
scenarios = {
    "S1": {
        "name": "城市核心区故障",
        "zones": [1],
        "description": "impact_zn=1 的 11 个 EPSA 全部退出, 约 59.5% 人口、65% 负荷受影响",
    },
    "S2": {
        "name": "城市圈级故障",
        "zones": [1, 2],
        "description": "impact_zn=1+2 的 20 个 EPSA 退出, 约 87% 人口、90% 负荷受影响",
    },
    "S3": {
        "name": "远郊农村故障",
        "zones": [3, 4, 5, 6],
        "description": "impact_zn=3-6 的 16 个 EPSA 退出, 约 13% 人口、10% 负荷受影响",
    },
    "S4": {
        "name": "全县大停电",
        "zones": [1, 2, 3, 4, 5, 6],
        "description": "全部 36 个 EPSA 退出, 100% 人口、100% 负荷受影响",
    },
}

# ========== 5. 计算每个情景的 DPH ==========
results = []

for sc_id, sc in scenarios.items():
    sc_epsa = epsa[epsa["impact_zn"].isin(sc["zones"])]
    affected_pop = sc_epsa["N_i"].sum()
    affected_area = sc_epsa["area_sqkm"].sum()
    affected_load = zn_summary.loc[sc["zones"], "load_mw"].sum()
    
    print(f"\n{'='*60}")
    print(f"{sc_id}: {sc['name']}")
    print(f"  {sc['description']}")
    print(f"  Affected EPSAs: {len(sc_epsa)}")
    print(f"  Affected pop: {affected_pop:,} ({affected_pop/TOTAL_POP*100:.1f}%)")
    print(f"  Affected load: {affected_load:.1f} MW ({affected_load/TOTAL_LOAD_MW*100:.1f}%)")
    print(f"  Affected area: {affected_area:.0f} km²")
    
    # 两个时间点对比 (中断持续 24h)
    for time_label, d_val in [("工作日 12:00 (午间高峰)", D_WEEKDAY["12:00"]),
                               ("工作日 03:00 (凌晨)", D_WEEKDAY["03:00"])]:
        duration_h = 24  # 假设故障持续 24 小时
        # DPH = 受影响人口 × D(t) × 持续时间
        # (α_i=1 for 受影响区域, 0 for 未受影响)
        dph = affected_pop * d_val * duration_h
        results.append({
            "scenario": sc_id,
            "scenario_name": sc["name"],
            "time": time_label,
            "D_t": d_val,
            "affected_pop": affected_pop,
            "affected_load_mw": affected_load,
            "duration_h": duration_h,
            "DPH_person_hours": int(dph),
        })
        print(f"  {time_label}: D(t)={d_val:.2f}, DPH = {dph:,.0f} person-hours")

# ========== 6. 时间差异分析 ==========
print(f"\n{'='*60}")
print("=== 时间差异分析 (同等 MWh, 不同时刻 DPH 比) ===")
df = pd.DataFrame(results)
for sc_id in scenarios:
    sc_df = df[df["scenario"] == sc_id]
    noon_dph = sc_df[sc_df["time"].str.contains("12:00")]["DPH_person_hours"].values[0]
    night_dph = sc_df[sc_df["time"].str.contains("03:00")]["DPH_person_hours"].values[0]
    ratio = noon_dph / night_dph
    print(f"  {sc_id}: 午间/凌晨 DPH 比 = {ratio:.2f}x (午间 {noon_dph:,} vs 凌晨 {night_dph:,})")

# ========== 7. 保存 ==========
out_csv = PROJ / "data" / "scenario_DPH_table.csv"
df.to_csv(out_csv, index=False)
print(f"\nSaved: {out_csv}")

# 打印完整表
print(f"\n=== Full Scenario Table ===")
print(df.to_string(index=False))
