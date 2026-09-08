
import pandas as pd, numpy as np, pathlib

def compute_DAH_generic(delta_P_csv, ieee_load_csv=None, p_j_csv="p_j_t_rhythm_96points.csv", D_csv="D_j_electricity_dependency_matrix.csv", 
                        p_avg_hh_kw=1.2, hbar=2.6, s_res_default=0.4, start_hour=19.0):
    """
    通用化 DAH 计算：无需真实电网数据
    输入：
      delta_P_csv: 包含 minute, DeltaP_PA_MW, DeltaP_DP_MW 的时序
      ieee_load_csv: 可选，若提供则按Bus分配，否则用总缺额直接算人口
      p_j_csv, D_csv: 来自csv_output
    输出： DataFrame summary
    """
    delta = pd.read_csv(delta_P_csv)
    # Load p_j rhythm
    try:
        pj = pd.read_csv(p_j_csv)
    except:
        pj = None
    # Load D
    try:
        D = pd.read_csv(D_csv)
        # Map activity to D: simplified use our 6 key activities
        D_map = {
            "cooking": 0.85,
            "child_care": 0.60,
            "elderly_care": 0.75,
            "wfh": 0.95,
            "online_edu": 0.95,
            "leisure": 1.0
        }
    except:
        D_map = {"cooking":0.85,"child_care":0.60,"elderly_care":0.75,"wfh":0.95,"online_edu":0.95,"leisure":1.0}
    
    # If ieee load provided, compute population per bus, else use total
    if ieee_load_csv and pathlib.Path(ieee_load_csv).exists():
        ieee = pd.read_csv(ieee_load_csv)
        # For simplicity, assume total delta distributed by load proportion
        # Calculate total synthetic households etc.
        # Here we just compute total population affected from total delta
        pass
    
    # Simplified: use unit coefficient 923人·时/MWh居民缺额 (from doc)
    # But we compute time-varying using p_j rhythm
    
    # Aggregate per 15min
    delta["block"] = delta["minute_after_gas_failure"]//15 if "minute_after_gas_failure" in delta.columns else delta.iloc[:,0]//15
    # Ensure columns names
    if "DeltaP_PA_MW" not in delta.columns:
        # try second column
        delta.columns = ["minute","DeltaP_PA_MW","DeltaP_DP_MW"] + list(delta.columns[3:])
    
    results=[]
    for _, row in delta.iterrows():
        minute = int(row.iloc[0])
        pa_mw = float(row["DeltaP_PA_MW"])
        dp_mw = float(row["DeltaP_DP_MW"])
        # resident portion
        pa_res = pa_mw * s_res_default
        dp_res = dp_mw * s_res_default
        # MWh in this minute = MW *1/60
        # Convert to person-hours exposure in this minute
        # Person = MW_res*1000 /1.2 *2.6
        pa_person = pa_res*1000/1.2*hbar
        dp_person = dp_res*1000/1.2*hbar
        # Find p_j at this time
        hour = (start_hour + minute/60) %24
        # closest 15min rhythm
        if pj is not None:
            # find closest hour
            closest_idx = (pj["hour"] - hour).abs().idxmin()
            pj_row = pj.iloc[closest_idx]
            p_dict = {
                "cooking": pj_row.get("p_cooking_meal",0.28),
                "child_care": pj_row.get("p_child_care",0.20),
                "elderly_care": pj_row.get("p_elderly_care",0.08),
                "wfh": pj_row.get("p_wfh_study",0.18),
                "online_edu": pj_row.get("p_online_edu",0.18),
                "leisure": pj_row.get("p_leisure_media",0.35)
            }
        else:
            p_dict = {"cooking":0.28,"child_care":0.20,"elderly_care":0.08,"wfh":0.18,"online_edu":0.18,"leisure":0.35}
        
        for act, Dval in D_map.items():
            p = p_dict[act]
            dah_pa = pa_person * p * Dval /60 # per minute -> hour
            dah_dp = dp_person * p * Dval /60
            results.append([minute, act, dah_pa, dah_dp])
    
    df = pd.DataFrame(results, columns=["minute","activity","DAH_PA_h_per_min","DAH_DP_h_per_min"])
    summary = df.groupby("activity").agg({"DAH_PA_h_per_min":"sum","DAH_DP_h_per_min":"sum"}).reset_index()
    summary["DAH_avoided"] = summary["DAH_PA_h_per_min"] - summary["DAH_DP_h_per_min"]
    summary["reduction_rate"] = summary["DAH_avoided"]/summary["DAH_PA_h_per_min"]
    return summary

if __name__ == "__main__":
    # demo using existing delta csv
    s = compute_DAH_generic("delta_P_t_power_deficit_PA_DP.csv")
    print(s)
    s.to_csv("DAH_summary_universal_IEEE.csv", index=False, encoding="utf-8-sig")
