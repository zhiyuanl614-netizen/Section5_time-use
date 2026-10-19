"""
P1-c: ACS block group 人口 ∩ EPSA 空间连接 → N_i
Shelby County, TN (FIPS 47157)
ACS 5-year 2019-2023, B01003 Total Population
"""
from pathlib import Path
import json
import urllib.request
import zipfile
import io
import pandas as pd
import geopandas as gpd

PROJ_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJ_DIR / "data"
VECTOR_DIR = DATA_DIR / "vector"
BOUNDARY_DIR = DATA_DIR / "boundary"
BOUNDARY_DIR.mkdir(exist_ok=True)

# ---------- 1. 下载 TIGER/Line block group shapefile (TN state FIPS 47) ----------
bg_zip_url = "https://www2.census.gov/geo/tiger/TIGER2023/BG/tl_2023_47_bg.zip"
bg_shp_dir = BOUNDARY_DIR / "tl_2023_47_bg"
shp_path = bg_shp_dir / "tl_2023_47_bg.shp"

if not shp_path.exists():
    print(f"Downloading {bg_zip_url} ...")
    try:
        req = urllib.request.Request(bg_zip_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        print(f"  Downloaded {len(data)/1024/1024:.1f} MB")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            z.extractall(bg_shp_dir)
        print(f"  Extracted to {bg_shp_dir}")
    except Exception as e:
        print(f"  Download failed: {e}")
        raise
else:
    print(f"Block group shapefile already exists: {shp_path}")

# ---------- 2. 加载 block group, 筛选 Shelby County (COUNTYFP == '157') ----------
bg = gpd.read_file(shp_path)
print(f"\nTotal TN block groups: {len(bg)}")
shelby_bg = bg[bg["COUNTYFP"] == "157"].copy()
print(f"Shelby County block groups: {len(shelby_bg)}")
print(f"Columns: {list(shelby_bg.columns)}")

# ---------- 3. 下载 ACS 5-year B01003 总人口 ----------
# 使用 Census API (无 key, 有限额但够一个 county)
acs_url = (
    "https://api.census.gov/data/2023/acs/acs5?"
    "get=B01003_001E,GEO_ID,NAME&"
    "for=block%20group:*&"
    "in=state:47%20county:157"
)
print(f"\nFetching ACS data from: {acs_url[:80]}...")
try:
    req = urllib.request.Request(acs_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        acs_raw = json.loads(resp.read().decode())
    acs_df = pd.DataFrame(acs_raw[1:], columns=acs_raw[0])
    acs_df["B01003_001E"] = pd.to_numeric(acs_df["B01003_001E"], errors="coerce")
    print(f"ACS rows: {len(acs_df)}")
    print(acs_df.head(3))
except Exception as e:
    print(f"ACS API failed: {e}")
    print("Falling back: use equal-area weighting placeholder (will mark as TODO)")
    acs_df = None

# ---------- 4. 合并人口到 block group 几何 ----------
if acs_df is not None:
    # GEO_ID 格式: 15000US47157... ，需要匹配
    shelby_bg["GEO_ID"] = shelby_bg["GEOID"].apply(lambda x: f"15000US{x}")
    shelby_bg = shelby_bg.merge(
        acs_df[["GEO_ID", "B01003_001E"]], on="GEO_ID", how="left"
    )
    shelby_bg = shelby_bg.rename(columns={"B01003_001E": "pop"})
    print(f"\nTotal Shelby population (sum): {shelby_bg['pop'].sum():,.0f}")

# ---------- 5. 加载 EPSA 并空间连接 ----------
epsa = gpd.read_file(VECTOR_DIR / "shelby_epsa.geojson")
print(f"\nEPSA count: {len(epsa)}")
print(f"EPSA CRS: {epsa.crs}")
print(f"BG CRS: {shelby_bg.crs}")

# 统一 CRS
if epsa.crs != shelby_bg.crs:
    shelby_bg = shelby_bg.to_crs(epsa.crs)

# 空间连接: block group 人口按面积比例分配到 EPSA
# 用 intersection 计算重叠面积
print("\nComputing spatial intersection (BG ∩ EPSA)...")
# 先做一个 in 检查加速
shelby_bg = shelby_bg[shelby_bg.geometry.notna()]
epsa = epsa[epsa.geometry.notna()]

# overlay intersection
intersection = gpd.overlay(shelby_bg, epsa, how="intersection")
intersection["overlap_area"] = intersection.geometry.area

# 每个 block group 在各 EPSA 里的面积占比
intersection["bg_total_area"] = intersection.groupby("GEOID")["overlap_area"].transform("sum")
intersection["area_frac"] = intersection["overlap_area"] / intersection["bg_total_area"]

# 按面积比例分配人口
if "pop" in intersection.columns:
    intersection["pop_alloc"] = intersection["pop"] * intersection["area_frac"]
    epsa_pop = intersection.groupby("epsa_id")["pop_alloc"].sum().reset_index()
    epsa_pop = epsa_pop.rename(columns={"pop_alloc": "N_i"})
else:
    epsa_pop = None

# ---------- 6. 合并回 EPSA ----------
if epsa_pop is not None:
    epsa_out = epsa.merge(epsa_pop, on="epsa_id", how="left")
    total_pop = epsa_out["N_i"].sum()
    print(f"\n=== EPSA Population Summary ===")
    print(f"Total population allocated to 36 EPSAs: {total_pop:,.0f}")
    print(epsa_out[["epsa_id", "epsa_name", "N_i", "area_sqkm"]].sort_values("N_i", ascending=False).head(10))

    # 输出 CSV
    out_csv = DATA_DIR / "epsa_population_N_i.csv"
    epsa_out[["epsa_id", "epsa_name", "utility", "sub_type", "restor_day", "impact_zn", "area_sqkm", "N_i"]].to_csv(out_csv, index=False)
    print(f"\nSaved: {out_csv}")

    # 输出 GeoJSON (带 N_i)
    out_geojson = VECTOR_DIR / "shelby_epsa_with_pop.geojson"
    epsa_out.to_file(out_geojson, driver="GeoJSON")
    print(f"Saved: {out_geojson}")
else:
    print("No population data available — check ACS API.")
