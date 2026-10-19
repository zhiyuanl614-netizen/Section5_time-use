"""尝试多种方式下载 ACS block group 数据"""
import urllib.request
import json
import sys

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
}

# 测试 1: Census API
print("=== Test 1: Census API ===")
try:
    url = "https://api.census.gov/data/2023/acs/acs5?get=B01003_001E&for=block%20group:*&in=state:47%20county:157"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode())
    print(f"OK! Rows: {len(data)}")
    print(f"Header: {data[0]}")
    print(f"First row: {data[1]}")
except Exception as e:
    print(f"Failed: {e}")

# 测试 2: TIGER shapefile host
print("\n=== Test 2: TIGER shapefile host ===")
try:
    url2 = "https://www2.census.gov/geo/tiger/TIGER2023/BG/tl_2023_47_bg.zip"
    req2 = urllib.request.Request(url2, headers=headers, method="HEAD")
    with urllib.request.urlopen(req2, timeout=20) as resp2:
        print(f"OK! Status: {resp2.status}, Size: {resp2.headers.get('Content-Length', '?')} bytes")
except Exception as e:
    print(f"Failed: {e}")

# 测试 3: 备选数据源 - census.gov 主站
print("\n=== Test 3: census.gov main site ===")
try:
    url3 = "https://www.census.gov/programs-surveys/acs"
    req3 = urllib.request.Request(url3, headers=headers)
    with urllib.request.urlopen(req3, timeout=20) as resp3:
        print(f"OK! Status: {resp3.status}")
except Exception as e:
    print(f"Failed: {e}")
