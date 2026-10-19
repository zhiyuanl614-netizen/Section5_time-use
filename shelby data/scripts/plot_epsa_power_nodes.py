"""
Overlay Electric Power Network Nodes (Gens and Substations) on EPSA Layer
Memphis / Shelby County, TN
"""

import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from shapely.geometry import Point
from shapely.ops import unary_union

# Directories
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
VECTOR_DIR = os.path.join(BASE_DIR, 'data', 'vector')
REPORTS_DIR = os.path.join(BASE_DIR, 'reports')
EPSA_FILE = os.path.join(VECTOR_DIR, 'shelby_epsa.geojson')
BUSES_CSV = os.path.join(BASE_DIR, 'uploads', 'shelby_power_buses.csv')

OUTPUT_PNG = os.path.join(REPORTS_DIR, 'shelby_epsa_power_nodes.png')
OUTPUT_SVG = os.path.join(REPORTS_DIR, 'shelby_epsa_power_nodes.svg')

# 1. Load Data
df = pd.read_csv(BUSES_CSV)
gdf_epsa = gpd.read_file(EPSA_FILE)
epsa_union = unary_union(gdf_epsa['geometry'])

gens = df[df['bus_code'].str.startswith('G')].copy()
subs = df[df['bus_code'].str.startswith('S')].copy()

# Perform Spatial Join to attach EPSA attributes to nodes
gdf_gens = gpd.GeoDataFrame(gens, geometry=[Point(xy) for xy in zip(gens.longitude, gens.latitude)], crs='EPSG:4326')
gdf_subs = gpd.GeoDataFrame(subs, geometry=[Point(xy) for xy in zip(subs.longitude, subs.latitude)], crs='EPSG:4326')

join_gens = gpd.sjoin(gdf_gens, gdf_epsa[['epsa_id', 'epsa_name', 'sub_type', 'geometry']], how='left', predicate='within')
join_subs = gpd.sjoin(gdf_subs, gdf_epsa[['epsa_id', 'epsa_name', 'sub_type', 'geometry']], how='left', predicate='within')

# Save GIS GeoJSON outputs
join_gens.drop(columns=['index_right'], errors='ignore').to_file(os.path.join(VECTOR_DIR, 'shelby_power_gens.geojson'), driver='GeoJSON')
join_subs.drop(columns=['index_right'], errors='ignore').to_file(os.path.join(VECTOR_DIR, 'shelby_power_substations.geojson'), driver='GeoJSON')
operational_nodes = pd.concat([join_gens, join_subs])
operational_nodes.drop(columns=['index_right'], errors='ignore').to_file(os.path.join(VECTOR_DIR, 'shelby_power_buses_active.geojson'), driver='GeoJSON')

# 2. Plot Map
fig, ax = plt.subplots(figsize=(14, 14), dpi=300)
ax.set_facecolor('#ffffff')

# Background EPSA Polygons
for _, r in gdf_epsa.iterrows():
    poly = r['geometry']
    gx, gy = poly.exterior.xy
    ax.fill(gx, gy, facecolor='#f8fafc', edgecolor='#94a3b8', linewidth=0.8, zorder=2)

# Outer Shelby County Perimeter
ux, uy = epsa_union.exterior.xy
ax.plot(ux, uy, color='#0f172a', linewidth=2.2, zorder=3)

# Cartographic Geographic Context
ax.text(-90.22, 35.18, "MISSISSIPPI   RIVER",
        fontsize=9.5, fontweight='bold', fontstyle='italic',
        color='#0284c7', rotation=70, ha='center', va='center', alpha=0.8, zorder=3)
ax.text(-89.92, 35.418, "TIPTON COUNTY (NORTH)", fontsize=8.5, fontweight='bold',
        color='#64748b', ha='center', va='bottom', zorder=3)
ax.text(-89.62, 35.20, "FAYETTE COUNTY (EAST)", fontsize=8.5, fontweight='bold',
        color='#64748b', rotation=-90, ha='center', va='center', zorder=3)
ax.text(-89.95, 34.984, "STATE OF MISSISSIPPI (SOUTH)", fontsize=8.5, fontweight='bold',
        color='#64748b', ha='center', va='top', zorder=3)
ax.text(-90.28, 35.07, "CRITTENDEN COUNTY, ARKANSAS (WEST)", fontsize=8, fontweight='bold',
        color='#64748b', rotation=72, ha='center', va='center', zorder=3)

# 3. Plot Gens (Solid Squares, ■) & Substations (Solid Circles, ●)
sc_gens = ax.scatter(gens['longitude'], gens['latitude'],
                     marker='s', s=115, color='#dc2626', edgecolor='#0f172a', linewidth=1.3,
                     label='Gens', zorder=6)

sc_subs = ax.scatter(subs['longitude'], subs['latitude'],
                     marker='o', s=65, color='#2563eb', edgecolor='#0f172a', linewidth=1.1,
                     label='Substations', zorder=5)

# 4. Fine-tuned Node Label Offsets (repel overlap in tight clusters)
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
    txt = ax.text(r['longitude'] + dx, r['latitude'] + dy, code,
                  fontsize=8.5, fontweight='bold', color='#7f1d1d', zorder=7)
    txt.set_path_effects([pe.withStroke(linewidth=2.8, foreground='white')])

for _, r in subs.iterrows():
    code = r['bus_code']
    dx, dy = custom_offsets.get(code, (+0.005, -0.004))
    txt = ax.text(r['longitude'] + dx, r['latitude'] + dy, code,
                  fontsize=7.2, fontweight='bold', color='#1e3a8a', zorder=7)
    txt.set_path_effects([pe.withStroke(linewidth=2.2, foreground='white')])

# 5. Legend: Upper Left, No Title, No Count, Gens / Substations
legend = ax.legend(loc='upper left', bbox_to_anchor=(0.035, 0.93), frameon=True, framealpha=0.95, facecolor='white',
                   edgecolor='#cbd5e1', fontsize=10.5, title=None,
                   borderpad=0.7, labelspacing=0.6, handletextpad=0.6)
legend.get_frame().set_boxstyle('round,pad=0.5')

# 6. North Arrow (Shifted Down below Legend)
nx, ny = -90.28, 35.265
ax.annotate('N', xy=(nx, ny + 0.022), xytext=(nx, ny - 0.015),
            arrowprops=dict(facecolor='#0f172a', edgecolor='black', width=2.5, headwidth=8.5, headlength=10),
            ha='center', va='center', fontsize=11, fontweight='bold', color='#0f172a', zorder=6)

# 7. Scale Bar (Shifted Down below North Arrow)
sb_x, sb_y, sb_len = -90.315, 35.210, 0.1099
ax.plot([sb_x, sb_x + sb_len], [sb_y, sb_y], color='#0f172a', lw=2.5, zorder=6)
ax.plot([sb_x, sb_x], [sb_y - 0.003, sb_y + 0.003], color='#0f172a', lw=1.5, zorder=6)
ax.plot([sb_x + sb_len/2, sb_x + sb_len/2], [sb_y - 0.002, sb_y + 0.002], color='#0f172a', lw=1.2, zorder=6)
ax.plot([sb_x + sb_len, sb_x + sb_len], [sb_y - 0.003, sb_y + 0.003], color='#0f172a', lw=1.5, zorder=6)
ax.text(sb_x, sb_y + 0.005, "0", ha='center', va='bottom', fontsize=8, fontweight='bold', color='#0f172a', zorder=6)
ax.text(sb_x + sb_len/2, sb_y + 0.005, "5", ha='center', va='bottom', fontsize=8, fontweight='bold', color='#0f172a', zorder=6)
ax.text(sb_x + sb_len, sb_y + 0.005, "10 km", ha='center', va='bottom', fontsize=8, fontweight='bold', color='#0f172a', zorder=6)

# 8. No Figure Title per request
ax.set_title("")

# 9. Axes coordinates and grid
ax.set_xlim(-90.34, -89.60)
ax.set_ylim(34.97, 35.43)
ax.set_xlabel("Longitude (°W)", fontsize=10.5, labelpad=8)
ax.set_ylabel("Latitude (°N)", fontsize=10.5, labelpad=8)
ax.grid(True, linestyle=':', alpha=0.55, color='#94a3b8')

plt.tight_layout()
fig.savefig(OUTPUT_PNG, dpi=300, bbox_inches='tight')
fig.savefig(OUTPUT_SVG, format='svg', bbox_inches='tight')
print(f"Updated PNG: {OUTPUT_PNG}")
print(f"Updated SVG: {OUTPUT_SVG}")
