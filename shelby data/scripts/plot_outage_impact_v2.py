"""
Shelby County ATUS 2021-2025 中断严重度指数 D(t) v2 复现脚本
- 相对路径（Windows 可复现）
- 实证版 w_k（基于 Leahy & Tol 2011, Energy Policy 校准）
- 同时画经验版 w_k 作对比
"""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")

# ---------- 路径设置 ----------
SCRIPT_DIR = Path(__file__).resolve().parent
PROJ_DIR = SCRIPT_DIR.parent
DATA_DIR = PROJ_DIR / "data" / "atus_pooled_2021_2025"
REPORT_DIR = PROJ_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

resp_path = DATA_DIR / "shelby_tn_atusresp_pooled_2021_2025.csv"
act_path = DATA_DIR / "shelby_tn_atusact_pooled_2021_2025.csv"

df_resp = pd.read_csv(resp_path)
df_act = pd.read_csv(act_path)

print(f"Loaded respondents: {len(df_resp)}, activity episodes: {len(df_act)}")

# ---------- 活动分类（与原脚本一致） ----------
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
    df_resp[["TUCASEID", "PESEX", "PRTAGE", "TUDIARYDAY"]],
    on="TUCASEID", how="left"
)
df_act["IS_WEEKDAY"] = df_act["TUDIARYDAY"].isin([2, 3, 4, 5, 6])

# ---------- 分钟级活动占比曲线 ----------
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

print(f"Weekday respondents: {len(cases_weekday)}, Weekend respondents: {len(cases_weekend)}")

curve_wd = compute_activity_curve(df_act[df_act["IS_WEEKDAY"]], cases_weekday)
curve_we = compute_activity_curve(df_act[~df_act["IS_WEEKDAY"]], cases_weekend)

# ---------- 两组权重 ----------
# 实证版：基于 Leahy & Tol (2011) production function 方法校准
# 睡觉=0（修正 HVAC/医疗到 0.2）；在家工作=1.0；在家休闲=0.5；商业=14/24.6=0.57
w_empirical = {
    "Sleep & Personal Care":       0.20,
    "Home, Food Prep & Care":      0.50,
    "Work & Commercial Activity":  1.00,
    "Leisure, Media & Socializing":0.50,
    "Travel & Transportation":     0.15,
    "Shopping, Edu & Civic":       0.57,
}

# 经验版（原脚本）
w_prior = {
    "Sleep & Personal Care":       0.35,
    "Home, Food Prep & Care":      0.80,
    "Work & Commercial Activity":  0.90,
    "Leisure, Media & Socializing":0.70,
    "Travel & Transportation":     0.20,
    "Shopping, Edu & Civic":       0.85,
}

def calc_D(curve, w):
    D = np.zeros(1440)
    for cat in categories:
        D += curve[cat].values * w[cat]
    return D

D_wd_emp = calc_D(curve_wd, w_empirical)
D_we_emp = calc_D(curve_we, w_empirical)
D_wd_prior = calc_D(curve_wd, w_prior)
D_we_prior = calc_D(curve_we, w_prior)

# ---------- S3 核心信号：午间 vs 凌晨 DPH 比值 ----------
# 午间 10:00-16:00 = minute 360-720（以 04:00 为起点的时间轴）
# 原脚本时间轴起点是 04:00 AM，所以：
#   真实时刻 04:00 = minute 0
#   真实时刻 10:00 = minute 360
#   真实时刻 16:00 = minute 720
#   真实时刻 02:00 = minute 1320
#   真实时刻 06:00 = minute 1560 ≡ minute 120
noon_idx = slice(360, 720)      # 10:00-16:00
night_idx = slice(1320, 1440)   # 02:00-04:00 (前半夜末尾) + 04:00-06:00

# 更直观：用真实时刻映射
# 原 x 轴：minute 0 = 04:00, minute 1440 = 次日 04:00
# 所以 10:00 = (10-4)*60 = 360; 16:00 = 720; 02:00 = (24+2-4)*60 = 1320; 06:00 = (6-4)*60 = 120
night_idx2 = np.r_[1320:1440, 0:120]  # 02:00-06:00

ratio_emp_wd = np.mean(D_wd_emp[noon_idx]) / np.mean(D_wd_emp[night_idx2])
ratio_prior_wd = np.mean(D_wd_prior[noon_idx]) / np.mean(D_wd_prior[night_idx2])
ratio_emp_we = np.mean(D_we_emp[noon_idx]) / np.mean(D_we_emp[night_idx2])
ratio_prior_we = np.mean(D_we_prior[noon_idx]) / np.mean(D_we_prior[night_idx2])

print(f"\n=== S3 核心信号：午间/凌晨 D(t) 均值比 ===")
print(f"Weekday, empirical w_k : {ratio_emp_wd:.2f}")
print(f"Weekday, prior w_k     : {ratio_prior_wd:.2f}")
print(f"Weekend, empirical w_k : {ratio_emp_we:.2f}")
print(f"Weekend, prior w_k     : {ratio_prior_we:.2f}")

# ---------- 绘图 ----------
colors = {
    "Sleep & Personal Care":       "#34495e",
    "Home, Food Prep & Care":      "#e67e22",
    "Work & Commercial Activity":  "#2980b9",
    "Leisure, Media & Socializing":"#27ae60",
    "Travel & Transportation":     "#e74c3c",
    "Shopping, Edu & Civic":       "#95a5a6",
}

fig, axes = plt.subplots(3, 1, figsize=(13, 13), dpi=300, sharex=True)

# (a) 工作日活动基线
axes[0].stackplot(
    range(1440),
    [curve_wd[c] for c in categories],
    labels=categories,
    colors=[colors[c] for c in categories],
    alpha=0.88,
)
axes[0].set_ylabel("Share of Population (%)", fontsize=10.5, fontweight="bold")
axes[0].set_title(
    f"(a) Shelby County Weekday Activity Baseline (ATUS 2021-2025 pooled, n={len(cases_weekday)})",
    fontsize=11.5, fontweight="bold", pad=8,
)
axes[0].set_ylim(0, 100)
axes[0].legend(loc="upper left", bbox_to_anchor=(0.01, 0.98), fontsize=8.5, ncol=3, framealpha=0.92)
axes[0].grid(axis="x", linestyle="--", alpha=0.5)

# (b) 周末活动基线
axes[1].stackplot(
    range(1440),
    [curve_we[c] for c in categories],
    labels=categories,
    colors=[colors[c] for c in categories],
    alpha=0.88,
)
axes[1].set_ylabel("Share of Population (%)", fontsize=10.5, fontweight="bold")
axes[1].set_title(
    f"(b) Shelby County Weekend Activity Baseline (ATUS 2021-2025 pooled, n={len(cases_weekend)})",
    fontsize=11.5, fontweight="bold", pad=8,
)
axes[1].set_ylim(0, 100)
axes[1].legend(loc="upper left", bbox_to_anchor=(0.01, 0.98), fontsize=8.5, ncol=3, framealpha=0.92)
axes[1].grid(axis="x", linestyle="--", alpha=0.5)

# (c) D(t) 对比：实证版 vs 经验版
axes[2].plot(range(1440), D_wd_emp, color="#c0392b", linewidth=2.5,
             label=f"Weekday D(t) — empirical w_k (noon/night ratio={ratio_emp_wd:.2f})")
axes[2].plot(range(1440), D_we_emp, color="#27ae60", linewidth=2.5, linestyle="--",
             label=f"Weekend D(t) — empirical w_k (ratio={ratio_emp_we:.2f})")
axes[2].plot(range(1440), D_wd_prior, color="#c0392b", linewidth=1.5, alpha=0.35, linestyle=":")
axes[2].plot(range(1440), D_we_prior, color="#27ae60", linewidth=1.5, alpha=0.35, linestyle=":")

# 标注权重组（用一个假线做图例）
axes[2].plot([], [], color="gray", linewidth=2.5, label="Empirical w_k (Leahy-Tol 2011)")
axes[2].plot([], [], color="gray", linewidth=1.5, linestyle=":", label="Prior w_k (original, sensitivity)")

# 时段高亮
axes[2].axvspan(420, 600, color="#e67e22", alpha=0.10)   # 07:00-10:00
axes[2].axvspan(360, 720, color="#2980b9", alpha=0.08)   # 10:00-16:00
axes[2].axvspan(840, 1020, color="#8e44ad", alpha=0.10)   # 18:00-21:00

axes[2].set_ylabel("Disruption Severity Index\n$D(t) = \\sum w_k P_k(t)$", fontsize=10.5, fontweight="bold")
axes[2].set_xlabel("Time of Day (24-hour axis: 04:00 AM → next day 04:00 AM)", fontsize=11, fontweight="bold")
axes[2].set_title("(c) D(t) Under Empirical vs. Prior w_k — Sensitivity to Weight Choice",
                 fontsize=11.5, fontweight="bold", pad=8)
axes[2].legend(loc="upper left", bbox_to_anchor=(0.01, 0.99), fontsize=8, ncol=2, framealpha=0.92)
axes[2].grid(axis="both", linestyle="--", alpha=0.5)

# X 轴刻度
x_ticks = range(0, 1441, 120)
x_labels = [f"{(4 + (i // 60)) % 24:02d}:00" for i in x_ticks]
axes[2].set_xticks(x_ticks)
axes[2].set_xticklabels(x_labels, fontsize=10)
axes[2].set_xlim(0, 1440)

plt.tight_layout()
out_png = REPORT_DIR / "shelby_D_t_v2_empirical_weights.png"
out_svg = REPORT_DIR / "shelby_D_t_v2_empirical_weights.svg"
fig.savefig(out_png, dpi=300)
fig.savefig(out_svg)
print(f"\nSaved: {out_png}")
print(f"Saved: {out_svg}")

# ---------- 输出权重对比 CSV ----------
w_compare = pd.DataFrame({
    "activity_category": categories,
    "w_empirical": [w_empirical[c] for c in categories],
    "w_prior":     [w_prior[c] for c in categories],
})
w_compare["delta"] = w_compare["w_empirical"] - w_compare["w_prior"]
w_csv = DATA_DIR / "weight_comparison_v2.csv"
w_compare.to_csv(w_csv, index=False)
print(f"Saved: {w_csv}")
print("\nWeight comparison:")
print(w_compare.to_string(index=False))
