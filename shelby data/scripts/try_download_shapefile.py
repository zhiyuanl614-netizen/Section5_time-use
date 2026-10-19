"""尝试多种方式获取 block group 几何"""
import urllib.request
import zipfile
import io
from pathlib import Path

DATA_DIR = Path(r"C:\Users\995599\Desktop\shelby_data_extracted\shelby data\data\boundary")
OUT_DIR = DATA_DIR / "tiger_bg"
OUT_DIR.mkdir(exist_ok=True)

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html",
}

# 候选 URL
candidates = [
    ("TIGER2023_BG_state", "https://www2.census.gov/geo/tiger/TIGER2023/BG/tl_2023_47_bg.zip"),
    ("TIGER2020_BG_state", "https://www2.census.gov/geo/tiger/TIGER2020/BG/tl_2020_47_bg.zip"),
    ("TIGER2018_faces_shelby", "https://www2.census.gov/geo/tiger/TIGER2018/FACES/tl_2018_47157_faces.zip"),
    ("TIGER2020_BG_shelby_county", "https://www2.census.gov/geo/tiger/TIGER2020/BG/tl_2020_47157_bg.zip"),
]

for name, url in candidates:
    print(f"\n=== {name} ===")
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        print(f"Downloaded {len(data)/1024/1024:.1f} MB")
        zpath = OUT_DIR / f"{name}.zip"
        zpath.write_bytes(data)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            z.extractall(OUT_DIR / name)
            print(f"Extracted: {z.namelist()[:5]}")
        print("SUCCESS!")
        break
    except Exception as e:
        print(f"Failed: {e}")
