"""
Verify Gens and Substations locations against MCEER-98-MN02 Figure 3.1
Memphis / Shelby County, TN
"""

import os
import json
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
import pymupdf as fitz
from PIL import Image
from shapely.ops import unary_union

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
VECTOR_DIR = os.path.join(BASE_DIR, 'data', 'vector')
REPORTS_DIR = os.path.join(BASE_DIR, 'reports')
DOCS_DIR = os.path.join(BASE_DIR, 'docs')
BUSES_CSV = os.path.join(BASE_DIR, 'uploads', 'shelby_power_buses.csv')

# 1. Load Data
df = pd.read_csv(BUSES_CSV)
gens = df[df['bus_code'].str.startswith('G')].copy()
subs = df[df['bus_code'].str.startswith('S')].copy()

gdf_epsa = gpd.read_file(os.path.join(VECTOR_DIR, 'shelby_epsa.geojson'))
epsa_union = unary_union(gdf_epsa['geometry'])

# 2. Extract Figure 3.1 from PDF
doc = fitz.open(os.path.join(DOCS_DIR, 'MCEER-98-MN02.pdf'))
page = doc[57] # Page 58 (0-indexed 57)

# Bounding box of Figure 3.1
crop_rect = fitz.Rect(58, 390, 415, 582)
dpi = 300
pix = page.get_pixmap(clip=crop_rect, dpi=dpi)
fig31_img_path = '/tmp/fig31_full_crop.png'
pix.save(fig31_img_path)
fig31_img = Image.open(fig31_img_path)

# Map PDF coordinates to WGS84 for overlay
# County bounds in PDF drawing 3:
# x: 106.852 -> -90.312645, x: 336.049 -> -89.637742
# y: 566.608 -> 34.993764,  y: 394.033 -> 35.407913
scale = dpi / 72.0

def wgs_to_pix(lon, lat):
    xp = 106.852 + (lon - (-90.312645)) / (-89.637742 - (-90.312645)) * (336.049 - 106.852)
    yp = 566.608 - (lat - 34.993764) / (35.407913 - 34.993764) * (566.608 - 394.033)
    px = (xp - crop_rect.x0) * scale
    py = (yp - crop_rect.y0) * scale
    return px, py

# 3. Create 2-Panel Comprehensive Verification Figure
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(22, 11), dpi=250)

# Panel A: Overlay on Original Figure 3.1
ax1.imshow(fig31_img)
for _, r in gens.iterrows():
    px, py = wgs_to_pix(r['longitude'], r['latitude'])
    ax1.scatter(px, py, marker='s', s=110, facecolor='#dc2626', edgecolor='black', lw=1.2, zorder=5)
    ax1.text(px + 12, py - 6, r['bus_code'], color='#991b1b', fontsize=8.5, weight='bold',
             bbox=dict(boxstyle='round,pad=0.15', facecolor='white', alpha=0.9, edgecolor='#cbd5e1'))

for _, r in subs.iterrows():
    px, py = wgs_to_pix(r['longitude'], r['latitude'])
    ax1.scatter(px, py, marker='o', s=60, facecolor='#2563eb', edgecolor='black', lw=1.0, zorder=4)
    # custom nudge for northern cluster
    dy = 8
    dx = 8
    if r['bus_code'] in ['S33', 'S34', 'S35']:
        dy = -10
        dx = -22
    elif r['bus_code'] == 'S36':
        dy = -10
        dx = 10
    ax1.text(px + dx, py + dy, r['bus_code'], color='#1e3a8a', fontsize=7, weight='bold',
             bbox=dict(boxstyle='round,pad=0.12', facecolor='white', alpha=0.85, edgecolor='#cbd5e1'))

ax1.set_title("A. Direct Registration Overlay: CSV Nodes on MCEER-98-MN02 Figure 3.1\n(Red Squares: Gens | Blue Circles: Substations)",
              fontsize=12, weight='bold', pad=12)
ax1.axis('off')

# Panel B: GIS Vector EPSA Layer with Nodes
ax2.set_facecolor('#ffffff')
for _, r in gdf_epsa.iterrows():
    poly = r['geometry']
    gx, gy = poly.exterior.xy
    ax2.fill(gx, gy, facecolor='#f8fafc', edgecolor='#94a3b8', linewidth=0.8, zorder=2)

ux, uy = epsa_union.exterior.xy
ax2.plot(ux, uy, color='#0f172a', linewidth=2.2, zorder=3)

# Annotations
ax2.text(-90.22, 35.17, "MISSISSIPPI   RIVER",
         fontsize=9.5, fontweight='bold', fontstyle='italic',
         color='#0284c7', rotation=70, ha='center', va='center', alpha=0.8, zorder=3)
ax2.text(-89.92, 35.418, "TIPTON COUNTY (NORTH)", fontsize=8.5, fontweight='bold',
         color='#64748b', ha='center', va='bottom', zorder=3)
ax2.text(-89.62, 35.20, "FAYETTE COUNTY (EAST)", fontsize=8.5, fontweight='bold',
         color='#64748b', rotation=-90, ha='center', va='center', zorder=3)
ax2.text(-89.95, 34.984, "STATE OF MISSISSIPPI (SOUTH)", fontsize=8.5, fontweight='bold',
         color='#64748b', ha='center', va='top', zorder=3)
ax2.text(-90.28, 35.07, "CRITTENDEN COUNTY, ARKANSAS (WEST)", fontsize=8, fontweight='bold',
         color='#64748b', rotation=72, ha='center', va='center', zorder=3)

# Plot Gens & Substations
ax2.scatter(gens['longitude'], gens['latitude'],
            marker='s', s=115, color='#dc2626', edgecolor='#0f172a', linewidth=1.3,
            label='Gens', zorder=6)
ax2.scatter(subs['longitude'], subs['latitude'],
            marker='o', s=65, color='#2563eb', edgecolor='#0f172a', linewidth=1.1,
            label='Substations', zorder=5)

custom_offsets = {
    'G7': (+0.007, -0.003),
    'S33': (-0.007, -0.007),
    'S34': (-0.017, +0.001),
    'S35': (-0.015, +0.005),
    'S36': (+0.006, +0.005),
    'G3': (-0.015, -0.004),
    'S25': (+0.006, +0.004),
    'S26': (-0.015, -0.003),
    'S27': (+0.005, +0.004),
    'G1': (-0.015, +0.005),
    'G4': (-0.015, +0.005),
}

for _, r in gens.iterrows():
    code = r['bus_code']
    dx, dy = custom_offsets.get(code, (+0.006, +0.004))
    txt = ax2.text(r['longitude'] + dx, r['latitude'] + dy, code,
                   fontsize=8.5, fontweight='bold', color='#7f1d1d', zorder=7)
    txt.set_path_effects([pe.withStroke(linewidth=2.8, foreground='white')])

for _, r in subs.iterrows():
    code = r['bus_code']
    dx, dy = custom_offsets.get(code, (+0.005, -0.004))
    txt = ax2.text(r['longitude'] + dx, r['latitude'] + dy, code,
                   fontsize=7.2, fontweight='bold', color='#1e3a8a', zorder=7)
    txt.set_path_effects([pe.withStroke(linewidth=2.2, foreground='white')])

# Inset Legend: non-obscuring
legend = ax2.legend(loc='upper left', bbox_to_anchor=(0.035, 0.93),
                    frameon=True, framealpha=0.96, facecolor='white',
                    edgecolor='#cbd5e1', fontsize=10.5, title=None,
                    borderpad=0.7, labelspacing=0.6, handletextpad=0.6)
legend.get_frame().set_boxstyle('round,pad=0.5')

# North Arrow & Scale Bar
nx, ny = -90.28, 35.265
ax2.annotate('N', xy=(nx, ny + 0.022), xytext=(nx, ny - 0.015),
             arrowprops=dict(facecolor='#0f172a', edgecolor='black', width=2.5, headwidth=8.5, headlength=10),
             ha='center', va='center', fontsize=11, fontweight='bold', color='#0f172a', zorder=6)

sb_x, sb_y, sb_len = -90.315, 35.210, 0.1099
ax2.plot([sb_x, sb_x + sb_len], [sb_y, sb_y], color='#0f172a', lw=2.5, zorder=6)
ax2.plot([sb_x, sb_x], [sb_y - 0.003, sb_y + 0.003], color='#0f172a', lw=1.5, zorder=6)
ax2.plot([sb_x + sb_len/2, sb_x + sb_len/2], [sb_y - 0.002, sb_y + 0.002], color='#0f172a', lw=1.2, zorder=6)
ax2.plot([sb_x + sb_len, sb_x + sb_len], [sb_y - 0.003, sb_y + 0.003], color='#0f172a', lw=1.5, zorder=6)
ax2.text(sb_x, sb_y + 0.005, "0", ha='center', va='bottom', fontsize=8, fontweight='bold', color='#0f172a', zorder=6)
ax2.text(sb_x + sb_len/2, sb_y + 0.005, "5", ha='center', va='bottom', fontsize=8, fontweight='bold', color='#0f172a', zorder=6)
ax2.text(sb_x + sb_len, sb_y + 0.005, "10 km", ha='center', va='bottom', fontsize=8, fontweight='bold', color='#0f172a', zorder=6)

ax2.set_xlim(-90.34, -89.60)
ax2.set_ylim(34.97, 35.43)
ax2.set_xlabel("Longitude (°W)", fontsize=10.5, labelpad=8)
ax2.set_ylabel("Latitude (°N)", fontsize=10.5, labelpad=8)
ax2.grid(True, linestyle=':', alpha=0.55, color='#94a3b8')
ax2.set_title("B. Georeferenced WGS84 EPSA Layer with Verified Power Grid Nodes\n(Optimized Cartographic Base Layer)",
              fontsize=12, weight='bold', pad=12)

plt.tight_layout()
out_comp = os.path.join(REPORTS_DIR, 'shelby_power_nodes_verification_comparison.png')
plt.savefig(out_comp, dpi=250, bbox_inches='tight')
print(f"Saved verification comparison to: {out_comp}")
