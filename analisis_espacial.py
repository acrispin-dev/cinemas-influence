import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
import os

# =====================
# CONFIG
# =====================
RUTA_SHAPE_DISTRITOS = "shp/Limite Distrital INEI 2025 CPV.shp"
RUTA_POBLACION = "csv/poblacion_distritos_2025.csv"
RUTA_CINES = "csv/cinemas_coords.csv"

CRS_WGS84 = "EPSG:4326"      # lat/lon
CRS_METRICO = "EPSG:32718"   # UTM 18S (costa-centro Perú, Lima incluida)

RADIOS_M = [500, 1000, 3000, 5000, 10000, 15000, 20000]  # 500m, 1km, 3km, 5km, 10km, 15km, 20km


def cargar_distritos_con_poblacion():
    print("Cargando shapefile de distritos...")
    gdf_dist = gpd.read_file(RUTA_SHAPE_DISTRITOS)

    # Normalizar nombre de columna de ubigeo
    # El shapefile tiene 'UBIGEO'
    col_ubigeo_shape = "UBIGEO"
    if col_ubigeo_shape not in gdf_dist.columns:
        # Buscar si existe en minusculas u otra variante
        posibles = [c for c in gdf_dist.columns if "ubigeo" in c.lower()]
        if posibles:
            col_ubigeo_shape = posibles[0]
        else:
            raise ValueError(f"No encontré columna UBIGEO en el shapefile. Columnas: {gdf_dist.columns}")

    gdf_dist[col_ubigeo_shape] = gdf_dist[col_ubigeo_shape].astype(str).str.zfill(6)

    print("Cargando datos de población...")
    # Población
    # El CSV tiene una fila vacía al principio a veces, o headers raros.
    # Leemos y limpiamos.
    df_pob = pd.read_csv(RUTA_POBLACION, dtype={"ubigeo": str})
    
    # Limpiar filas vacías (donde ubigeo sea NaN)
    df_pob = df_pob.dropna(subset=["ubigeo"])
    
    df_pob["ubigeo"] = df_pob["ubigeo"].str.zfill(6)

    print("Uniendo shapefile con población...")
    # Merge
    # shape: UBIGEO, csv: ubigeo
    gdf = gdf_dist.merge(df_pob, left_on=col_ubigeo_shape, right_on="ubigeo", how="inner")

    # Filtrar solo columnas relevantes + geometry
    # Del shapefile: UBIGEO, DEPARTAMEN, PROVINCIA, DISTRITO
    # Del csv: poblacion
    # Preferimos los nombres del CSV si están disponibles para consistencia
    
    cols_to_keep = ["ubigeo", "poblacion", "geometry"]
    
    # Agregar columnas administrativas si existen (del shapefile)
    for col in ["DEPARTAMEN", "PROVINCIA", "DISTRITO"]:
        if col in gdf.columns:
            cols_to_keep.append(col)
    
    gdf = gdf[cols_to_keep].copy()
    
    # Asegurar que poblacion es numérico
    gdf["poblacion"] = pd.to_numeric(gdf["poblacion"], errors="coerce").fillna(0)
    
    print(f"Distritos cargados y unidos: {len(gdf)}")
    return gdf


def cargar_cines():
    print("Cargando cines...")
    df = pd.read_csv(RUTA_CINES)

    # Verificar columnas
    # El CSV tiene 'latitud' y 'longitud'
    lat_col = "latitud"
    lon_col = "longitud"
    
    if lat_col not in df.columns or lon_col not in df.columns:
        # Intentar lat/lon
        if "lat" in df.columns and "lon" in df.columns:
            lat_col = "lat"
            lon_col = "lon"
        else:
            raise ValueError(f"El CSV de cines debe tener columnas de coordenadas. Columnas encontradas: {df.columns}")

    gdf = gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df[lon_col], df[lat_col]),
        crs=CRS_WGS84
    )
    print(f"Cines cargados: {len(gdf)}")
    return gdf


def calcular_poblacion_influencia():
    # 1) Cargar datos
    gdf_dist = cargar_distritos_con_poblacion()
    gdf_cines = cargar_cines()

    # 2) Reproyectar a CRS métrico
    print(f"Reproyectando a {CRS_METRICO}...")
    gdf_dist = gdf_dist.to_crs(CRS_METRICO)
    gdf_cines = gdf_cines.to_crs(CRS_METRICO)

    # --- Obtener ubicación administrativa del cine (punto) ---
    print("Obteniendo ubicación administrativa de los cines...")
    cols_admin = [c for c in ["DEPARTAMEN", "PROVINCIA", "DISTRITO"] if c in gdf_dist.columns]
    
    # Spatial join: cine (punto) -> distrito (polígono)
    cines_ubicacion = gpd.sjoin(
        gdf_cines, 
        gdf_dist[["geometry"] + cols_admin], 
        how="left", 
        predicate="intersects"
    )
    # Guardar para el final
    df_ubicacion = cines_ubicacion[["cadena", "cine"] + cols_admin].copy()
    df_ubicacion = df_ubicacion.drop_duplicates(subset=["cadena", "cine"])
    # ---------------------------------------------------------

    # Pre-calcular área del distrito (constante)

    # Pre-calcular área del distrito (constante)
    gdf_dist["area_distrito"] = gdf_dist.geometry.area

    resultados_todos_radios = []

    for radio in RADIOS_M:
        print(f"Calculando población de influencia para radio = {radio} m")

        # 3) Crear buffers
        gdf_cines_buffer = gdf_cines.copy()
        gdf_cines_buffer["geometry"] = gdf_cines_buffer.geometry.buffer(radio)

        # 4) Intersección espacial con distritos
        # Esto divide los buffers por los límites distritales
        print("  Realizando intersección espacial...")
        # keep_geom_type=False para evitar warnings si salen multipolygon
        inter = gpd.overlay(gdf_cines_buffer, gdf_dist, how="intersection")

        # 5) Área de intersección vs área de distrito
        inter["area_intersect"] = inter.geometry.area

        # Como 'area_distrito' ya estaba en gdf_dist, 'inter' la hereda.
        # Verificamos por si acaso
        if "area_distrito" not in inter.columns:
             # Si hubo colisión de nombres, buscar la columna correcta
             # O volver a hacer merge si es necesario (pero overlay suele conservar)
             print("  Advertencia: 'area_distrito' no encontrado en inter. Buscando variantes...")
             cols = [c for c in inter.columns if "area_distrito" in c]
             if cols:
                 inter["area_distrito"] = inter[cols[0]]
             else:
                 # Fallback: merge manual
                 inter = inter.merge(gdf_dist[["ubigeo", "area_distrito"]], on="ubigeo", how="left")

        # Calcular factor de área (qué % del distrito cae en el buffer)
        inter["factor_area"] = inter["area_intersect"] / inter["area_distrito"]

        # 6) Población aportada al buffer
        # Asumimos distribución uniforme de población en el distrito
        inter["pob_influencia"] = inter["poblacion"] * inter["factor_area"]

        # 7) Agregar por cine
        # Identificadores de cine
        cols_id_cine = ["cadena", "cine"]
        
        grp = (
            inter
            .groupby(cols_id_cine, as_index=False)["pob_influencia"]
            .sum()
            .rename(columns={"pob_influencia": f"pob_{radio}m"})
        )
        
        # Redondear población
        grp[f"pob_{radio}m"] = grp[f"pob_{radio}m"].round(0).astype(int)

        resultados_todos_radios.append(grp)

    # 8) Unir resultados de todos los radios
    print("Uniendo resultados...")
    from functools import reduce
    if resultados_todos_radios:
        df_result = reduce(
            lambda left, right: pd.merge(left, right, on=["cadena", "cine"], how="outer"),
            resultados_todos_radios
        )
    else:
        df_result = pd.DataFrame(columns=["cadena", "cine"])

    # 9) Unir info original de cines (lat/lon, etc.)
    # Recuperamos lat/lon originales (WGS84)
    df_cines_original = gdf_cines.to_crs(CRS_WGS84).drop(columns="geometry")
    
    # Asegurarnos de que tenemos las columnas de lat/lon originales limpias
    # (al convertir a GeoDataFrame, las columnas originales se mantienen, pero geometry es la activa)
    # Si queremos las columnas explícitas latitud/longitud, ya estaban en el df original.
    # Pero al hacer to_crs y drop geometry, recuperamos el df base.
    
    df_final = df_cines_original.merge(df_result, on=["cadena", "cine"], how="left")
    
    # Unir ubicación administrativa
    if "df_ubicacion" in locals():
        df_final = df_final.merge(df_ubicacion, on=["cadena", "cine"], how="left")

    # Llenar NaNs con 0 (para cines que no intersectaron con nada, ej. fuera del mapa o error)
    for radio in RADIOS_M:
        col = f"pob_{radio}m"
        if col in df_final.columns:
            df_final[col] = df_final[col].fillna(0).astype(int)

    return df_final


if __name__ == "__main__":
    if not os.path.exists("output"):
        os.makedirs("output")
        
    try:
        df_influencia = calcular_poblacion_influencia()
        print(df_influencia.head())

        output_path = "output/poblacion_influencia_cines_distritos.csv"
        df_influencia.to_csv(
            output_path,
            index=False,
            encoding="utf-8-sig"
        )
        print(f"Archivo generado: {output_path}")
    except Exception as e:
        print(f"Error fatal: {e}")
        import traceback
        traceback.print_exc()
