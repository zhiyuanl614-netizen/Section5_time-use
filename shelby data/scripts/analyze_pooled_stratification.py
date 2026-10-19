import os
import pandas as pd
import numpy as np

out_dir = "/home/user/data/atus_pooled_2021_2025"
df_resp = pd.read_csv(os.path.join(out_dir, "shelby_tn_atusresp_pooled_2021_2025.csv"))
df_act = pd.read_csv(os.path.join(out_dir, "shelby_tn_atusact_pooled_2021_2025.csv"))

# 1. Stratification Features
# Sex
df_resp['SEX_LABEL'] = df_resp['PESEX'].map({1: 'Male', 2: 'Female'})

# Age Group
def assign_age_group(age):
    if age < 25:
        return 'Youth (15-24)'
    elif age < 65:
        return 'Working-Age (25-64)'
    else:
        return 'Senior (65+)'

df_resp['AGE_GROUP'] = df_resp['PRTAGE'].apply(assign_age_group)

# Day Type
def assign_day_type(day):
    if day in [2, 3, 4, 5, 6]:
        return 'Weekday'
    else:
        return 'Weekend'

df_resp['DAY_TYPE'] = df_resp['TUDIARYDAY'].apply(assign_day_type)

print("=== RESPONDENT DISTRIBUTION BY STRATIFICATION CELLS ===")
cell_counts = df_resp.groupby(['DAY_TYPE', 'SEX_LABEL', 'AGE_GROUP']).size().unstack(fill_value=0)
print(cell_counts)

# 2. Activity Categorization
def classify_activity(tier1):
    if tier1 == 1:
        return 'Sleep & Personal Care'
    elif tier1 in [2, 3, 4, 11]:
        return 'Home, Food Prep & Care'
    elif tier1 == 5:
        return 'Work & Commercial Activity'
    elif tier1 == 6:
        return 'Education & Training'
    elif tier1 in [7, 8, 9, 10]:
        return 'Shopping & Civic Services'
    elif tier1 in [12, 13, 14, 15, 16]:
        return 'Leisure, Media & Socializing'
    elif tier1 == 18:
        return 'Travel & Transportation'
    else:
        return 'Other'

df_act['CATEGORY'] = df_act['TUTIER1CODE'].apply(classify_activity)

# Merge respondent metadata into activity
df_act = df_act.merge(df_resp[['TUCASEID', 'SEX_LABEL', 'AGE_GROUP', 'DAY_TYPE', 'TUFINLWGT']], on='TUCASEID', how='left')

# Calculate total minutes per respondent per category
pvt = df_act.groupby(['TUCASEID', 'CATEGORY'])['TUACTDUR24'].sum().unstack(fill_value=0)
# Ensure all respondents are included
for c in df_resp['TUCASEID']:
    if c not in pvt.index:
        pvt.loc[c] = 0

pvt_meta = pvt.merge(df_resp.set_index('TUCASEID')[['SEX_LABEL', 'AGE_GROUP', 'DAY_TYPE']], left_index=True, right_index=True)

# 3. Stratified Averages (Hours/Day)
print("\n=== STRATIFIED MEAN TIME USE (HOURS PER DAY) ===")
# By Day Type
mean_by_day = (pvt_meta.groupby('DAY_TYPE').mean(numeric_only=True) / 60.0).round(2)
print("\n1. By Day Type (Weekday vs Weekend):")
print(mean_by_day.T)

# By Sex
mean_by_sex = (pvt_meta.groupby('SEX_LABEL').mean(numeric_only=True) / 60.0).round(2)
print("\n2. By Sex (Male vs Female):")
print(mean_by_sex.T)

# By Age Group
mean_by_age = (pvt_meta.groupby('AGE_GROUP').mean(numeric_only=True) / 60.0).round(2)
print("\n3. By Age Group:")
print(mean_by_age.T)

# Natural Week Composite (5/7 Weekday + 2/7 Weekend)
composite_overall = (mean_by_day.loc['Weekday'] * 5.0 + mean_by_day.loc['Weekend'] * 2.0) / 7.0
print("\n4. Natural Week Composite Daily Average (Hours/Day):")
for cat, val in composite_overall.items():
    print(f"  {cat:<30}: {val:>5.2f} hrs ({val*60:>5.1f} min)")

# Save the stratified summary table
mean_cells = (pvt_meta.groupby(['DAY_TYPE', 'SEX_LABEL', 'AGE_GROUP']).mean(numeric_only=True) / 60.0).round(2)
mean_cells.to_csv(os.path.join(out_dir, "shelby_pooled_stratified_means_hours.csv"))
print(f"\nSaved detailed cell means to {out_dir}/shelby_pooled_stratified_means_hours.csv")
