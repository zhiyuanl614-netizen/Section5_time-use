"""
P2: 敏感性分析 + Tornado 图
三组 w_k (实证/经验/极端) × 四情景 (S1-S4)
核心问题: w_k 的选择对 DPH 结果影响有多大?
"""
from pathlib import Path
import pandas as pd
import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")

PROJ = Path(r"C:\Users\995599\Desktop\shelby_data_extracted\shelby data")
REPORT_DIR = PROJ / "reports"
REPORT_DIR.mkdir(exist_ok=True)
DATA_DIR = PROJ / "data" / "atus_pooled_2021_2025"

# ========== 1. 复用 D(t) 计算逻辑 ==========
df_resp = pd.read_csv(DATA_DIR / "shelby_tn_atusresp_pooled_2021_2025.csv")
df_act = pd.read_csv(DATA_DIR / "shelby_tn_atusact_pooled_2021_2025.csv")

def classify_activity(tier1):
    if tier1 == 1:
        return "Sleep & Personal Care"
    elif tier1 in [2, 3, 4, 11]:
        return "Home, Food Prep & Care"
    elif tier1 == 5:
        return "Work & Commercial Activity"
    elif tier1 in [12, 13, 14, 15, 16]:
        return "Leisure, Media & Socializing"
    elif tier1 == 18:
        return "Travel & Transportation"
    else:
        return "Shopping, Edu & Civic"

df_act["CATEGORY"] = df_act["TUTIER1CODE"].apply(classify_activity)
categories = [
    "Sleep & Personal Care",
    "Home, Food Prep & Care",
    "Work & Commercial Activity",
    "Leisure, Media & Socializing",
    "Travel & Transportation",
    "Shopping, Edu & Civic",
]

df_act = df_act.merge(
    df_resp[["TUCASEID", "TUDIARYDAY"]], on="TUCASEID", how="left"
)
df_act["IS_WEEKDAY"] = df_act["TUDIARYDAY"].isin([2, 3, 4, 5, 6])

def compute_activity_curve(sub_act, sub_cases):
    n = len(sub_cases)
    counts = {cat: np.zeros(1440) for cat in categories}
    for case in sub_cases:
        acts = sub_act[sub_act["TUCASEID"] == case].sort_values("TUACTIVITY_N")
        cur = 0
        for _, row in acts.iterrows():
            dur = int(row["TUACTDUR24"])
            cat = row["CATEGORY"]
            end = cur + dur
            for m in range(cur, min(end, 1440)):
                counts[cat][m] += 1
            cur = end
    return pd.DataFrame(counts) / max(1, n) * 100

cases_weekday = df_resp[df_resp["TUDIARYDAY"].isin([2, 3, 4, 5, 6])]["TUCASEID"].unique()
cases_weekend = df_resp[~df_resp["TUDIARYDAY"].isin([2, 3, 4, 5, 6])]["TUCASEID"].unique()

curve_wd = compute_activity_curve(df_act[df_act["IS_WEEKDAY"]], cases_weekday)
curve_we = compute_activity_curve(df_act[~df_act["IS_WEEKDAY"]], cases_weekend)

# ========== 2. 三组 w_k ==========
w_sets = {
    "Empirical (Leahy-Tol 2011)": {
        "Sleep & Personal Care":       0.20,
        "Home, Food Prep & Care":      0.50,
        "Work & Commercial Activity":  1.00,
        "Leisure, Media & Socializing":0.50,
        "Travel & Transportation":     0.15,
        "Shopping, Edu & Civic":       0.57,
    },
    "Prior (original)": {
        "Sleep & Personal Care":       0.35,
        "Home, Food Prep & Care":      0.80,
        "Work & Commercial Activity":  0.90,
        "Leisure, Media & Socializing":0.70,
        "Travel & Transportation":     0.20,
        "Shopping, Edu & Civic":       0.85,
    },
    "Extreme (work-only)": {
        "Sleep & Personal Care":       0.00,
        "Home, Food Prep & Care":      0.00,
        "Work & Commercial Activity":  1.00,
        "Leisure, Media & Socializing":0.00,
        "Travel & Transportation":     0.00,
        "Shopping, Edu & Civic":       0.00,
    },
}

def calc_D(curve, w):
    D = np.zeros(1440)
    for cat in categories:
        D += curve[cat].values * w[cat]
    return D

# ========== 3. 加载 EPSA 人口 ==========
epsa = gpd.read_file(DATA_DIR.parent / "vector" / "shelby_epsa_with_pop_calibrated.geojson")
TOTAL_POP = epsa["N_i"].sum()

# ========== 4. 情景定义 ==========
scenarios = {
    "S1 (urban core, zn=1)": [1],
    "S2 (urban ring, zn=1+2)": [1, 2],
    "S3 (rural fringe, zn=3-6)": [3, 4, 5, 6],
    "S4 (countwide, all)": [1, 2, 3, 4, 5, 6],
}

# ========== 5. 计算所有组合的 DPH ==========
results = []
duration_h = 24  # 中断持续 24h

for w_name, w_dict in w_sets.items():
    D_wd = calc_D(curve_wd, w_dict)
    D_we = calc_D(curve_we, w_dict)
    
    # 全天平均 D(t)
    D_wd_mean = np.mean(D_wd)
    D_we_mean = np.mean(D_we)
    
    for sc_name, zones in scenarios.items():
        sc_epsa = epsa[epsa["impact_zn"].isin(zones)]
        affected_pop = sc_epsa["N_i"].sum()
        
        # 工作日 DPH (D(t) 是加权百分比, 除以 100 转为比例)
        dph_wd = affected_pop * (D_wd_mean / 100) * duration_h
        # 周末 DPH
        dph_we = affected_pop * (D_we_mean / 100) * duration_h
        
        results.append({
            "weight_set": w_name,
            "scenario": sc_name,
            "day_type": "Weekday",
            "D_t_mean": D_wd_mean,
            "affected_pop": affected_pop,
            "DPH_person_hours": dph_wd,
        })
        results.append({
            "weight_set": w_name,
            "scenario": sc_name,
            "day_type": "Weekend",
            "D_t_mean": D_we_mean,
            "affected_pop": affected_pop,
            "DPH_person_hours": dph_we,
        })

df = pd.DataFrame(results)
print("=== All DPH combinations (person-hours, 24h outage) ===")
print(df.pivot_table(index="scenario", columns=["weight_set", "day_type"], values="DPH_person_hours").round(0).to_string())

# ========== 6. Tornado 图: S4 基准下, 各因素对 DPH 的影响 ==========
# 基准值: S4 + Empirical + Weekday
baseline = df[
    (df["scenario"] == "S4 (countwide, all)") &
    (df["weight_set"] == "Empirical (Leahy-Tol 2011)") &
    (df["day_type"] == "Weekday")
]["DPH_person_hours"].values[0]

print(f"\nBaseline DPH (S4, empirical, weekday): {baseline:,.0f} person-hours")

# 计算各因素的变化范围
tornado_items = []

# 因素1: 权重选择 (S4, Weekday)
s4_wd = df[(df["scenario"] == "S4 (countwide, all)") & (df["day_type"] == "Weekday")]
w_min = s4_wd["DPH_person_hours"].min()
w_max = s4_wd["DPH_person_hours"].max()
tornado_items.append({
    "factor": "Weight set (empirical / prior / extreme)",
    "low_pct": (w_min - baseline) / baseline * 100,
    "high_pct": (w_max - baseline) / baseline * 100,
    "low_val": w_min,
    "high_val": w_max,
})

# 因素2: 空间范围 (Empirical, Weekday)
emp_wd = df[(df["weight_set"] == "Empirical (Leahy-Tol 2011)") & (df["day_type"] == "Weekday")]
s_min = emp_wd["DPH_person_hours"].min()
s_max = emp_wd["DPH_person_hours"].max()
tornado_items.append({
    "factor": "Scenario scope (S1 / S2 / S3 / S4)",
    "low_pct": (s_min - baseline) / baseline * 100,
    "high_pct": (s_max - baseline) / baseline * 100,
    "low_val": s_min,
    "high_val": s_max,
})

# 因素3: 工作日 vs 周末 (S4, Empirical)
s4_emp = df[(df["scenario"] == "S4 (countwide, all)") & (df["weight_set"] == "Empirical (Leahy-Tol 2011)")]
d_min = s4_emp["DPH_person_hours"].min()
d_max = s4_emp["DPH_person_hours"].max()
tornado_items.append({
    "factor": "Day type (weekday / weekend)",
    "low_pct": (d_min - baseline) / baseline * 100,
    "high_pct": (d_max - baseline) / baseline * 100,
    "low_val": d_min,
    "high_val": d_max,
})

# 按影响幅度排序
tornado_df = pd.DataFrame(tornado_items)
tornado_df["range_pct"] = tornado_df["high_pct"] - tornado_df["low_pct"]
tornado_df = tornado_df.sort_values("range_pct", ascending=True).reset_index(drop=True)

print("\n=== Tornado factors (relative to S4+empirical+weekday baseline) ===")
print(tornado_df[["factor", "low_pct", "high_pct", "range_pct"]].round(1).to_string(index=False))

# ========== 7. 画 Tornado 图 ==========
fig, ax = plt.subplots(figsize=(11, 5.5), dpi=300)

y_pos = np.arange(len(tornado_df))
colors = ["#2980b9", "#e67e22", "#27ae60"]

for i, row in tornado_df.iterrows():
    # 从 baseline 向左 (低值) 和向右 (高值) 的条
    left = min(row["low_pct"], 0)
    width = abs(row["high_pct"] - row["low_pct"])
    ax.barh(y_pos[i], width, left=left, height=0.55, 
            color=colors[i % len(colors)], alpha=0.75, edgecolor="white")
    # 标注数值
    ax.text(row["low_pct"] - 2, y_pos[i], f"{row['low_pct']:+.0f}%", 
            va="center", ha="right", fontsize=9, fontweight="bold")
    ax.text(row["high_pct"] + 2, y_pos[i], f"{row['high_pct']:+.0f}%", 
            va="center", ha="left", fontsize=9, fontweight="bold")

# 基准线
ax.axvline(x=0, color="black", linewidth=1.5, linestyle="--")
ax.text(0, len(tornado_df) - 0.3, f"Baseline\n{baseline/1e6:.1f}M person-hours", 
        ha="center", va="bottom", fontsize=9, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#f1c40f", alpha=0.8))

ax.set_yticks(y_pos)
ax.set_yticklabels(tornado_df["factor"], fontsize=10.5)
ax.set_xlabel("Change in DPH relative to baseline (%)", fontsize=11, fontweight="bold")
ax.set_title("Sensitivity Analysis: What Drives DPH Variance? (S4 countwide outage, 24h)",
             fontsize=12, fontweight="bold", pad=12)
ax.grid(axis="x", linestyle="--", alpha=0.5)
ax.set_xlim(-110, 110)

plt.tight_layout()
out_png = REPORT_DIR / "shelby_tornado_sensitivity.png"
out_svg = REPORT_DIR / "shelby_tornado_sensitivity.svg"
fig.savefig(out_png, dpi=300, bbox_inches="tight")
fig.savefig(out_svg, bbox_inches="tight")
print(f"\nSaved: {out_png}")
print(f"Saved: {out_svg}")

# ========== 8. 输出 CSV ==========
out_csv = DATA_DIR.parent / "sensitivity_DPH_table.csv"
df.to_csv(out_csv, index=False)
print(f"Saved: {out_csv}")
