import os
import pandas as pd
import numpy as np

raw_dir = "/home/user/data/atus_pooled_2021_2025/raw"
out_dir = "/home/user/data/atus_pooled_2021_2025"
os.makedirs(out_dir, exist_ok=True)

years = [2021, 2022, 2023, 2024, 2025]

all_resp_list = []
all_act_list = []

for y in years:
    print(f"Processing Year {y}...")
    cps_path = os.path.join(raw_dir, f"atuscps_{y}.dat")
    resp_path = os.path.join(raw_dir, f"atusresp_{y}.dat")
    act_path = os.path.join(raw_dir, f"atusact_{y}.dat")
    
    # Read CPS demographics & geo
    cps_cols = ['TUCASEID', 'TULINENO', 'GESTFIPS', 'GTCO', 'GTCBSA', 'GTMETSTA', 'PRTAGE', 'PESEX', 'PEMARITL']
    # Check available cols
    cps_header = pd.read_csv(cps_path, nrows=5).columns.tolist()
    avail_cps = [c for c in cps_cols if c in cps_header]
    df_cps = pd.read_csv(cps_path, usecols=avail_cps)
    df_cps_resp = df_cps[df_cps['TULINENO'] == 1].drop_duplicates(subset=['TUCASEID'])
    
    # Read Resp
    df_resp = pd.read_csv(resp_path)
    merged_resp = pd.merge(df_resp, df_cps_resp, on='TUCASEID', how='inner')
    merged_resp['YEAR'] = y
    
    # Filter for Memphis MSA (GTCBSA == 32820)
    memphis_resp = merged_resp[merged_resp['GTCBSA'] == 32820].copy()
    memphis_tn_resp = memphis_resp[memphis_resp['GESTFIPS'] == 47].copy()
    print(f"  Year {y}: Total Memphis MSA = {len(memphis_resp)}, TN portion = {len(memphis_tn_resp)}")
    
    # Read Act
    df_act = pd.read_csv(act_path)
    memphis_act = df_act[df_act['TUCASEID'].isin(memphis_resp['TUCASEID'])].copy()
    memphis_act['YEAR'] = y
    
    all_resp_list.append(memphis_resp)
    all_act_list.append(memphis_act)

df_pooled_resp = pd.concat(all_resp_list, ignore_index=True)
df_pooled_act = pd.concat(all_act_list, ignore_index=True)

# Save full Memphis MSA pooled
df_pooled_resp.to_csv(os.path.join(out_dir, "memphis_msa_atusresp_pooled_2021_2025.csv"), index=False)
df_pooled_act.to_csv(os.path.join(out_dir, "memphis_msa_atusact_pooled_2021_2025.csv"), index=False)

# Save TN-specific (Shelby proxy) pooled
df_shelby_resp = df_pooled_resp[df_pooled_resp['GESTFIPS'] == 47].copy()
df_shelby_act = df_pooled_act[df_pooled_act['TUCASEID'].isin(df_shelby_resp['TUCASEID'])].copy()

df_shelby_resp.to_csv(os.path.join(out_dir, "shelby_tn_atusresp_pooled_2021_2025.csv"), index=False)
df_shelby_act.to_csv(os.path.join(out_dir, "shelby_tn_atusact_pooled_2021_2025.csv"), index=False)

print("\n=== POOLED 2021-2025 DATASET SUMMARY ===")
print(f"Total Memphis MSA Respondents: {len(df_pooled_resp)}")
print(f"Tennessee / Shelby County Proxy Respondents: {len(df_shelby_resp)}")
print(f"Tennessee / Shelby County Activity Episodes: {len(df_shelby_act)}")
print(f"Distribution of Diary Days in Shelby TN Sample:")
day_map = {1: 'Sun', 2: 'Mon', 3: 'Tue', 4: 'Wed', 5: 'Thu', 6: 'Fri', 7: 'Sat'}
print(df_shelby_resp['TUDIARYDAY'].map(day_map).value_counts().sort_index())
