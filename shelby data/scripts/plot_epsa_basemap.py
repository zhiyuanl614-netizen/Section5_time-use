"""
EPSA Vector Base Map Generator for Memphis / Shelby County, TN
Prepared for Subsequent Network Topology Overlay (Substations, Buses, Transmission Lines)
"""

import os
import json
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from shapely.ops import unary_union

# Project directories
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
VECTOR_FILE = os.path.join(BASE_DIR, 'data', 'vector', 'shelby_epsa.geojson')
OUTPUT_PNG = os.path.join(BASE_DIR, 'reports', 'shelby_epsa_base_map.png')
OUTPUT_SVG = os.path.join(BASE_DIR, 'reports', 'shelby_epsa_base_map.svg')

# Optimized EPSA label coordinates
EPSA_LABEL_COORDS = {
    2: (-89.835, 35.195),
    3: (-89.967, 35.138),
    4: (-89.930, 35.120),
    5: (-89.888, 35.108),
    6: (-89.999, 35.096),
    8: (-89.865, 35.340),
    9: (-89.725, 35.260),
    10: (-90.060, 35.210),
    11: (-89.725, 35.150),
    12: (-90.055, 35.160),
    13: (-90.058, 35.132),
    14: (-90.145, 35.105),
    15: (-90.088, 35.112),
    16: (-89.821, 35.050),
    17: (-89.720, 35.050),
    18: (-89.943, 35.015),
    19: (-90.048, 35.010),
    20: (-90.070, 35.280),
    21: (-89.980, 35.292),
    22: (-89.898, 35.223),
    23: (-89.959, 35.224),
    24: (-89.942, 35.180),
    25: (-90.048, 35.176),
    26: (-89.989, 35.168),
    27: (-89.899, 35.150),
    28: (-90.022, 35.138),
    29: (-90.005, 35.126),
    30: (-90.060, 35.085),
    31: (-90.160, 35.035),
    32: (-89.995, 35.059),
    33: (-89.875, 35.024),
    34: (-90.007, 35.028),
    35: (-89.875, 35.082),
    36: (-89.935, 35.084),
    37: (-89.922, 35.045),
    38: (-89.958, 35.067)
}

def draw_epsa_basemap(ax=None, show_labels=False, label_prefix=""):
    """
    Draws the clean EPSA base map on the provided matplotlib Axes.
    Returns (fig, ax).
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(13, 13), dpi=300)
    else:
        fig = ax.get_figure()

    gdf = gpd.read_file(VECTOR_FILE)
    epsa_union = unary_union(gdf['geometry'])

    # 1. Fill canvas
    ax.set_facecolor('#ffffff')

    # 2. Base EPSA Polygons (High-clarity neutral theme for network overlay)
    for _, r in gdf.iterrows():
        poly = r['geometry']
        gx, gy = poly.exterior.xy
        ax.fill(gx, gy, facecolor='#f8fafc', edgecolor='#64748b', linewidth=0.9, zorder=2)

    # 3. Outer Shelby County Perimeter
    ux, uy = epsa_union.exterior.xy
    ax.plot(ux, uy, color='#0f172a', linewidth=2.2, zorder=3)

    # 4. EPSA ID Labels with White Halo
    if show_labels:
        for _, r in gdf.sort_values('epsa_id').iterrows():
            eid = r['epsa_id']
            poly = r['geometry']
            lx, ly = EPSA_LABEL_COORDS.get(eid, (poly.representative_point().x, poly.representative_point().y))
            area = r['area_sqkm']

            # Dynamic typography hierarchy
            if area > 100:
                fsize, fweight, fcolor = 11.5, 'bold', '#0f172a'
            elif area > 25:
                fsize, fweight, fcolor = 9.5, 'bold', '#1e293b'
            elif area > 10:
                fsize, fweight, fcolor = 8.5, 'bold', '#334155'
            else:
                fsize, fweight, fcolor = 7.5, 'bold', '#475569'

            txt = ax.text(lx, ly, f"{label_prefix}{eid}",
                          fontsize=fsize, fontweight=fweight, color=fcolor,
                          ha='center', va='center', zorder=4)
            txt.set_path_effects([
                pe.withStroke(linewidth=2.8, foreground='white')
            ])

    # 5. Cartographic & Geographic Context
    ax.text(-90.22, 35.19, "MISSISSIPPI   RIVER",
            fontsize=9, fontweight='bold', fontstyle='italic',
            color='#0284c7', rotation=70, ha='center', va='center', alpha=0.8, zorder=3)

    ax.text(-89.92, 35.418, "TIPTON COUNTY (NORTH)", fontsize=8.5, fontweight='bold',
            color='#64748b', ha='center', va='bottom', zorder=3)
    ax.text(-89.62, 35.20, "FAYETTE COUNTY (EAST)", fontsize=8.5, fontweight='bold',
            color='#64748b', rotation=-90, ha='center', va='center', zorder=3)
    ax.text(-89.95, 34.984, "STATE OF MISSISSIPPI (SOUTH)", fontsize=8.5, fontweight='bold',
            color='#64748b', ha='center', va='top', zorder=3)
    ax.text(-90.28, 35.07, "CRITTENDEN COUNTY, ARKANSAS (WEST)", fontsize=8, fontweight='bold',
            color='#64748b', rotation=72, ha='center', va='center', zorder=3)

    # 6. Legend removed per user request

    # 7. North Arrow
    nx, ny = -90.28, 35.37
    ax.annotate('N', xy=(nx, ny + 0.022), xytext=(nx, ny - 0.015),
                arrowprops=dict(facecolor='#0f172a', edgecolor='black', width=2.5, headwidth=8.5, headlength=10),
                ha='center', va='center', fontsize=11, fontweight='bold', color='#0f172a', zorder=6)

    # 8. Scale Bar (10 km)
    sb_x, sb_y, sb_len = -90.315, 35.320, 0.1099
    ax.plot([sb_x, sb_x + sb_len], [sb_y, sb_y], color='#0f172a', lw=2.5, zorder=6)
    ax.plot([sb_x, sb_x], [sb_y - 0.003, sb_y + 0.003], color='#0f172a', lw=1.5, zorder=6)
    ax.plot([sb_x + sb_len/2, sb_x + sb_len/2], [sb_y - 0.002, sb_y + 0.002], color='#0f172a', lw=1.2, zorder=6)
    ax.plot([sb_x + sb_len, sb_x + sb_len], [sb_y - 0.003, sb_y + 0.003], color='#0f172a', lw=1.5, zorder=6)
    ax.text(sb_x, sb_y + 0.005, "0", ha='center', va='bottom', fontsize=8, fontweight='bold', color='#0f172a', zorder=6)
    ax.text(sb_x + sb_len/2, sb_y + 0.005, "5", ha='center', va='bottom', fontsize=8, fontweight='bold', color='#0f172a', zorder=6)
    ax.text(sb_x + sb_len, sb_y + 0.005, "10 km", ha='center', va='bottom', fontsize=8, fontweight='bold', color='#0f172a', zorder=6)

    # 9. Axes Coordinates & Grid
    ax.set_xlim(-90.34, -89.60)
    ax.set_ylim(34.97, 35.43)
    ax.set_xlabel("Longitude (°W)", fontsize=10.5, labelpad=8)
    ax.set_ylabel("Latitude (°N)", fontsize=10.5, labelpad=8)
    ax.grid(True, linestyle=':', alpha=0.55, color='#94a3b8')

    return fig, ax

def main():
    fig, ax = draw_epsa_basemap()
    plt.tight_layout()

    # Save PNG (300 DPI)
    fig.savefig(OUTPUT_PNG, dpi=300, bbox_inches='tight')
    print(f"Saved publication base map PNG: {OUTPUT_PNG}")

    # Save SVG (Vector)
    fig.savefig(OUTPUT_SVG, format='svg', bbox_inches='tight')
    print(f"Saved vector base map SVG: {OUTPUT_SVG}")

if __name__ == '__main__':
    main()
