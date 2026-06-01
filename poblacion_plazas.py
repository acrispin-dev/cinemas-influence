import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
import os
from functools import reduce

# =====================
# CONFIG
# =====================
RUTA_SHAPE_DISTRITOS = "shp/Limite Distrital INEI 2025 CPV.shp"
RUTA_POBLACION = "csv/poblacion_distritos_2025.csv"
OUTPUT_PATH = "output/poblacion_plazas_provincias.csv"

CRS_WGS84 = "EPSG:4326"      # lat/lon
CRS_METRICO = "EPSG:32718"   # UTM 18S (costa-centro Perú, Lima incluida)

RADIOS_M = [5000, 10000, 15000, 20000, 50000, 100000]

# Datos de las Plazas de Armas
PLAZAS_DATA = [
    {"provincia": "LIMA", "capital": "Lima", "lat": -12.0459345, "lon": -77.030566},
    {"provincia": "CALLAO", "capital": "Callao", "lat": -12.0597645, "lon": -77.1467292},
    {"provincia": "HUANCAYO", "capital": "Huancayo", "lat": -11.9490305, "lon": -75.2826816},
    {"provincia": "PIURA", "capital": "Piura", "lat": -5.1971233, "lon": -80.6266177},
    {"provincia": "TRUJILLO", "capital": "Trujillo", "lat": -8.0918483, "lon": -78.9610209},
    {"provincia": "HUANUCO", "capital": "Huanuco", "lat": -9.9294557, "lon": -76.2397282},
    {"provincia": "CAÑETE", "capital": "San Vicente de Cañete", "lat": -13.0777811, "lon": -76.3874339},
    {"provincia": "CAJAMARCA", "capital": "Cajamarca", "lat": -7.1570167, "lon": -78.5174337},
    {"provincia": "CHICLAYO", "capital": "Chiclayo", "lat": -6.835807, "lon": -79.9357294},
    {"provincia": "CUSCO", "capital": "Cusco", "lat": -13.5167674, "lon": -71.9787787},
    {"provincia": "SAN ROMAN", "capital": "Juliaca", "lat": -15.4932157, "lon": -70.1355925},
    {"provincia": "CORONEL PORTILLO", "capital": "Pucallpa", "lat": -8.3831994, "lon": -74.5322681},
    {"provincia": "PUNO", "capital": "Puno", "lat": -16.2442805, "lon": -69.0926829},
    {"provincia": "TACNA", "capital": "Tacna", "lat": -17.4746436, "lon": -70.0321323},
    {"provincia": "AREQUIPA", "capital": "Arequipa", "lat": -16.3988333, "lon": -71.5369705}
]

def cargar_distritos_con_poblacion():
    print("Cargando shapefile de distritos...")
    gdf_dist = gpd.read_file(RUTA_SHAPE_DISTRITOS)

    # Normalizar nombre de columna de ubigeo
    col_ubigeo_shape = "UBIGEO"
    if col_ubigeo_shape not in gdf_dist.columns:
        posibles = [c for c in gdf_dist.columns if "ubigeo" in c.lower()]
        if posibles:
            col_ubigeo_shape = posibles[0]
        else:
            raise ValueError(f"No encontré columna UBIGEO en el shapefile. Columnas: {gdf_dist.columns}")

    gdf_dist[col_ubigeo_shape] = gdf_dist[col_ubigeo_shape].astype(str).str.zfill(6)

    print("Cargando datos de población...")
    df_pob = pd.read_csv(RUTA_POBLACION, dtype={"ubigeo": str})
    df_pob = df_pob.dropna(subset=["ubigeo"])
    df_pob["ubigeo"] = df_pob["ubigeo"].str.zfill(6)

    print("Uniendo shapefile con población...")
    gdf = gdf_dist.merge(df_pob, left_on=col_ubigeo_shape, right_on="ubigeo", how="inner")

    cols_to_keep = ["ubigeo", "poblacion", "geometry"]
    for col in ["DEPARTAMEN", "PROVINCIA", "DISTRITO"]:
        if col in gdf.columns:
            cols_to_keep.append(col)
    
    gdf = gdf[cols_to_keep].copy()
    gdf["poblacion"] = pd.to_numeric(gdf["poblacion"], errors="coerce").fillna(0)
    
    print(f"Distritos cargados y unidos: {len(gdf)}")
    return gdf

def cargar_plazas():
    print("Cargando plazas...")
    df = pd.DataFrame(PLAZAS_DATA)
    gdf = gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df.lon, df.lat),
        crs=CRS_WGS84
    )
    print(f"Plazas cargadas: {len(gdf)}")
    return gdf

def calcular_poblacion_plazas():
    # 1) Cargar datos
    gdf_dist = cargar_distritos_con_poblacion()
    gdf_plazas = cargar_plazas()

    # 2) Reproyectar a CRS métrico
    print(f"Reproyectando a {CRS_METRICO}...")
    gdf_dist = gdf_dist.to_crs(CRS_METRICO)
    gdf_plazas = gdf_plazas.to_crs(CRS_METRICO)

    # Pre-calcular área del distrito
    gdf_dist["area_distrito"] = gdf_dist.geometry.area

    resultados_todos_radios = []

    for radio in RADIOS_M:
        print(f"Calculando población de influencia para radio = {radio} m")

        # 3) Crear buffers
        gdf_plazas_buffer = gdf_plazas.copy()
        gdf_plazas_buffer["geometry"] = gdf_plazas_buffer.geometry.buffer(radio)

        # 4) Intersección espacial
        print("  Realizando intersección espacial...")
        inter = gpd.overlay(gdf_plazas_buffer, gdf_dist, how="intersection")

        # 5) Área de intersección vs área de distrito
        inter["area_intersect"] = inter.geometry.area

        if "area_distrito" not in inter.columns:
             cols = [c for c in inter.columns if "area_distrito" in c]
             if cols:
                 inter["area_distrito"] = inter[cols[0]]
             else:
                 inter = inter.merge(gdf_dist[["ubigeo", "area_distrito"]], on="ubigeo", how="left")

        inter["factor_area"] = inter["area_intersect"] / inter["area_distrito"]
        inter["pob_influencia"] = inter["poblacion"] * inter["factor_area"]

        # 7) Agregar por plaza
        cols_id = ["provincia", "capital"]
        
        grp = (
            inter
            .groupby(cols_id, as_index=False)["pob_influencia"]
            .sum()
            .rename(columns={"pob_influencia": f"pob_{radio}m"})
        )
        
        grp[f"pob_{radio}m"] = grp[f"pob_{radio}m"].round(0).astype(int)
        resultados_todos_radios.append(grp)

    # 8) Unir resultados
    print("Uniendo resultados...")
    if resultados_todos_radios:
        df_result = reduce(
            lambda left, right: pd.merge(left, right, on=["provincia", "capital"], how="outer"),
            resultados_todos_radios
        )
    else:
        df_result = pd.DataFrame(columns=["provincia", "capital"])

    # 9) Unir info original
    df_plazas_original = gdf_plazas.to_crs(CRS_WGS84).drop(columns="geometry")
    df_final = df_plazas_original.merge(df_result, on=["provincia", "capital"], how="left")
    
    # Llenar NaNs con 0
    for radio in RADIOS_M:
        col = f"pob_{radio}m"
        if col in df_final.columns:
            df_final[col] = df_final[col].fillna(0).astype(int)

    return df_final

if __name__ == "__main__":
    if not os.path.exists("output"):
        os.makedirs("output")
        
    try:
        df_final = calcular_poblacion_plazas()
        print(df_final.head())

        df_final.to_csv(
            OUTPUT_PATH,
            index=False,
            encoding="utf-8-sig"
        )
        print(f"Archivo generado: {OUTPUT_PATH}")
    except Exception as e:
        print(f"Error fatal: {e}")
        import traceback
        traceback.print_exc()
