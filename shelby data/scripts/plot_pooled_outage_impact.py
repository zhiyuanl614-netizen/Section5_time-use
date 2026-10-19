import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

out_dir = "/home/user/data/atus_pooled_2021_2025"
df_resp = pd.read_csv(os.path.join(out_dir, "shelby_tn_atusresp_pooled_2021_2025.csv"))
df_act = pd.read_csv(os.path.join(out_dir, "shelby_tn_atusact_pooled_2021_2025.csv"))

# Activity classification
def classify_activity(tier1):
    if tier1 == 1:
        return 'Sleep & Personal Care'
    elif tier1 in [2, 3, 4, 11]:
        return 'Home, Food Prep & Care'
    elif tier1 == 5:
        return 'Work & Commercial Activity'
    elif tier1 in [12, 13, 14, 15, 16]:
        return 'Leisure, Media & Socializing'
    elif tier1 == 18:
        return 'Travel & Transportation'
    else:
        return 'Shopping, Edu & Civic'

df_act['CATEGORY'] = df_act['TUTIER1CODE'].apply(classify_activity)
categories = [
    'Sleep & Personal Care',
    'Home, Food Prep & Care',
    'Work & Commercial Activity',
    'Leisure, Media & Socializing',
    'Travel & Transportation',
    'Shopping, Edu & Civic'
]

df_act = df_act.merge(df_resp[['TUCASEID', 'PESEX', 'PRTAGE', 'TUDIARYDAY']], on='TUCASEID', how='left')
df_act['IS_WEEKDAY'] = df_act['TUDIARYDAY'].isin([2, 3, 4, 5, 6])

def compute_activity_curve(sub_act, sub_cases):
    n = len(sub_cases)
    counts = {cat: np.zeros(1440) for cat in categories}
    for case in sub_cases:
        acts = sub_act[sub_act['TUCASEID'] == case].sort_values('TUACTIVITY_N')
        cur = 0
        for _, row in acts.iterrows():
            dur = int(row['TUACTDUR24'])
            cat = row['CATEGORY']
            end = cur + dur
            for m in range(cur, min(end, 1440)):
                counts[cat][m] += 1
            cur = end
    df_res = pd.DataFrame(counts) / max(1, n) * 100
    return df_res

cases_weekday = df_resp[df_resp['TUDIARYDAY'].isin([2, 3, 4, 5, 6])]['TUCASEID'].unique()
cases_weekend = df_resp[~df_resp['TUDIARYDAY'].isin([2, 3, 4, 5, 6])]['TUCASEID'].unique()

curve_weekday = compute_activity_curve(df_act[df_act['IS_WEEKDAY']], cases_weekday)
curve_weekend = compute_activity_curve(df_act[~df_act['IS_WEEKDAY']], cases_weekend)

# Electricity dependency weights (w_k)
elec_weights = {
    'Sleep & Personal Care': 0.35,      # HVAC, hot water, medical devices
    'Home, Food Prep & Care': 0.80,     # Electric stoves, microwave, fridge, laundry
    'Work & Commercial Activity': 0.90, # IT, machinery, lighting, HVAC
    'Leisure, Media & Socializing': 0.70,# TV, console, computer, Wi-Fi
    'Travel & Transportation': 0.20,    # EV chargers, traffic signals
    'Shopping, Edu & Civic': 0.85       # Store POS, registers, school IT
}

# Calculate 24-hour Disruption Severity Index D(t)
disruption_weekday = np.zeros(1440)
disruption_weekend = np.zeros(1440)
for cat in categories:
    w = elec_weights[cat]
    disruption_weekday += (curve_weekday[cat] * w)
    disruption_weekend += (curve_weekend[cat] * w)

# Clean 3-Panel Layout (removing hypothetical subplot c)
fig, axes = plt.subplots(3, 1, figsize=(13, 12), dpi=300, sharex=True)

colors = {
    'Sleep & Personal Care': '#34495e',
    'Home, Food Prep & Care': '#e67e22',
    'Work & Commercial Activity': '#2980b9',
    'Leisure, Media & Socializing': '#27ae60',
    'Travel & Transportation': '#e74c3c',
    'Shopping, Edu & Civic': '#95a5a6'
}

# Panel 1: Weekday Activity Baseline
axes[0].stackplot(
    range(1440),
    [curve_weekday[c] for c in categories],
    labels=categories,
    colors=[colors[c] for c in categories],
    alpha=0.88
)
axes[0].set_ylabel("Share of Population (%)", fontsize=10.5, fontweight="bold")
axes[0].set_title("(a) Shelby County Weekday 24-Hour Activity Baseline (2021–2025 ATUS Pooled, n=67 Weekday Respondents)", fontsize=11.5, fontweight="bold", pad=8)
axes[0].set_ylim(0, 100)
axes[0].legend(loc="upper left", bbox_to_anchor=(0.01, 0.98), fontsize=9, ncol=3, framealpha=0.92)
axes[0].grid(axis='x', linestyle='--', alpha=0.5)

# Panel 2: Weekend Activity Baseline
axes[1].stackplot(
    range(1440),
    [curve_weekend[c] for c in categories],
    labels=categories,
    colors=[colors[c] for c in categories],
    alpha=0.88
)
axes[1].set_ylabel("Share of Population (%)", fontsize=10.5, fontweight="bold")
axes[1].set_title("(b) Shelby County Weekend 24-Hour Activity Baseline (2021–2025 ATUS Pooled, n=72 Weekend Respondents)", fontsize=11.5, fontweight="bold", pad=8)
axes[1].set_ylim(0, 100)
axes[1].legend(loc="upper left", bbox_to_anchor=(0.01, 0.98), fontsize=9, ncol=3, framealpha=0.92)
axes[1].grid(axis='x', linestyle='--', alpha=0.5)

# Panel 3: Disruption Impact Severity
axes[2].plot(range(1440), disruption_weekday, color='#c0392b', linewidth=2.5, label='Weekday Outage Disruption Index $D_{weekday}(t)$')
axes[2].plot(range(1440), disruption_weekend, color='#27ae60', linewidth=2.5, linestyle='--', label='Weekend Outage Disruption Index $D_{weekend}(t)$')
axes[2].fill_between(range(1440), 0, disruption_weekday, color='#c0392b', alpha=0.15)

# Highlight critical temporal zones
axes[2].axvspan(420, 600, color='#e67e22', alpha=0.12, label='Morning Peak Transition (07:00–10:00)')
axes[2].axvspan(600, 960, color='#2980b9', alpha=0.10, label='Mid-day Workplace Disruption (10:00–16:00)')
axes[2].axvspan(1080, 1260, color='#8e44ad', alpha=0.12, label='Evening Living & Care Disruption (18:00–21:00)')

axes[2].set_ylabel("Disruption Severity Index\n$D(t) = \sum w_k P_k(t)$", fontsize=10.5, fontweight="bold")
axes[2].set_xlabel("Time of Day (24-Hour Continuous Timeline: 04:00 AM to 04:00 AM Next Day)", fontsize=11, fontweight="bold")
axes[2].set_title("(c) Quantitative Human Activity Disruption Severity Index if Outage Occurs at Given Hour (Scale: 0–100)", fontsize=11.5, fontweight="bold", pad=8)
axes[2].set_ylim(0, 85)
axes[2].legend(loc="upper left", bbox_to_anchor=(0.01, 0.98), fontsize=9, ncol=2, framealpha=0.92)
axes[2].grid(axis='both', linestyle='--', alpha=0.5)

# Format X axis ticks
x_ticks = range(0, 1441, 120)
x_labels = [f"{(4 + (i // 60)) % 24:02d}:00" for i in x_ticks]
axes[2].set_xticks(x_ticks)
axes[2].set_xticklabels(x_labels, fontsize=10)
axes[2].set_xlim(0, 1440)

plt.tight_layout()
out_png = "/home/user/reports/shelby_pooled_outage_impact_evaluation.png"
fig.savefig(out_png, dpi=300)
fig.savefig("/home/user/reports/shelby_pooled_outage_impact_evaluation.svg")
print(f"Saved revised 3-panel figure to {out_png}")
