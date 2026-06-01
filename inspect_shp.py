import geopandas as gpd
import sys

try:
    print("Loading shapefile...", flush=True)
    gdf = gpd.read_file("shp/Limite Distrital INEI 2025 CPV.shp")
    print("Shapefile loaded.", flush=True)
    print("Columns:", gdf.columns.tolist(), flush=True)
    print("First 5 rows:", flush=True)
    print(gdf.head(), flush=True)
except Exception as e:
    print(f"Error: {e}", flush=True)
