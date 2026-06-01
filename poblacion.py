import pandas as pd
from pathlib import Path

# === CONFIG ===
RUTA_EXCEL = "D:\\1ALVARO\\YAPE\\Poblacion\\6894980-peru-poblacion-total-proyectada-al-30-de-junio-de-cada-ano-segun-departamento-provincia-y-distrito-2018-2025.xlsx"
ANIO_OBJETIVO = 2025


def cargar_tablas_poblacion(ruta_excel: str, anio: int = 2025):
    """
    Lee el Excel del INEI:
    'Perú: Población total proyectada al 30 de junio de cada año,
    según departamento, provincia y distrito, 2018-2025'

    Devuelve tres DataFrames:
    - distritos: ubigeo, departamento, provincia, distrito, poblacion
    - provincias: departamento, provincia, poblacion
    - departamentos: departamento, poblacion
    """

    ruta = Path(ruta_excel)
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {ruta}")

    # El archivo tiene encabezados en dos filas (fila 4 y 5 de Excel)
    df = pd.read_excel(ruta, sheet_name=0, header=[3, 4])

    # --- Detectar columnas clave dinámicamente ---
    # Columna de ubigeo
    ubigeo_col = [c for c in df.columns if c[0] == "UBIGEO"][0]

    # Columna con 'Departamento, provincia y distrito'
    nombre_col = [
        c for c in df.columns
        if str(c[0]).startswith("Departamento") and "distrito" in str(c[0])
    ][0]

    # Columna del año objetivo (2018–2025)
    year_col_candidates = [
        c for c in df.columns
        if str(c[0]).startswith("Población") and str(c[1]) == str(anio)
    ]
    if not year_col_candidates:
        raise ValueError(f"No encontré una columna de población para el año {anio}.")
    year_col = year_col_candidates[0]

    # --- Limpiar filas vacías de ubigeo ---
    df_clean = df[~df[ubigeo_col].isna()].copy()

    # Normalizar ubigeo (6 dígitos siempre)
    df_clean["ubigeo"] = df_clean[ubigeo_col].astype(str).str.zfill(6)
    df_clean["nombre"] = df_clean[nombre_col].astype(str).str.strip()
    df_clean["poblacion"] = pd.to_numeric(df_clean[year_col], errors="coerce")

    # Clasificar el nivel administrativo según ubigeo
    def clasificar_nivel(ubi: str) -> str:
        if ubi == "000000":
            return "pais"
        if ubi.endswith("0000"):
            return "departamento"
        if ubi.endswith("00"):
            return "provincia"
        return "distrito"

    df_clean["nivel"] = df_clean["ubigeo"].apply(clasificar_nivel)

    # --- DataFrames de referencia para nombres de departamento y provincia ---
    dept_df = df_clean[df_clean["nivel"] == "departamento"][["ubigeo", "nombre"]].copy()
    dept_df = dept_df.rename(columns={"ubigeo": "dept_ubigeo", "nombre": "departamento"})

    prov_df = df_clean[df_clean["nivel"] == "provincia"][["ubigeo", "nombre"]].copy()
    prov_df = prov_df.rename(columns={"ubigeo": "prov_ubigeo", "nombre": "provincia"})

    # --- Añadir códigos de departamento y provincia a todas las filas ---
    df_clean["dept_ubigeo"] = df_clean["ubigeo"].str[:2] + "0000"
    df_clean["prov_ubigeo"] = df_clean["ubigeo"].str[:4] + "00"

    df_clean = df_clean.merge(dept_df, on="dept_ubigeo", how="left")
    df_clean = df_clean.merge(prov_df, on="prov_ubigeo", how="left")

    # =========================
    # 1) Tabla de DISTRITOS
    # =========================
    distritos = (
        df_clean[df_clean["nivel"] == "distrito"]
        .loc[:, ["ubigeo", "departamento", "provincia", "nombre", "poblacion"]]
        .rename(columns={"nombre": "distrito"})
        .reset_index(drop=True)
    )

    # =========================
    # 2) Tabla de PROVINCIAS (ciudades a nivel provincia)
    # =========================
    provincias = (
        distritos
        .groupby(["departamento", "provincia"], as_index=False)["poblacion"]
        .sum()
        .rename(columns={"poblacion": "poblacion_provincia"})
    )

    # =========================
    # 3) Tabla de DEPARTAMENTOS
    # =========================
    departamentos = (
        distritos
        .groupby("departamento", as_index=False)["poblacion"]
        .sum()
        .rename(columns={"poblacion": "poblacion_departamento"})
    )

    return distritos, provincias, departamentos


if __name__ == "__main__":
    distritos_2025, provincias_2025, departamentos_2025 = cargar_tablas_poblacion(
        RUTA_EXCEL,
        anio=ANIO_OBJETIVO
    )

    print("Ejemplo distritos:")
    print(distritos_2025.head())

    print("\nEjemplo provincias:")
    print(provincias_2025.head())

    print("\nEjemplo departamentos:")
    print(departamentos_2025.head())

    # Opcional: guardar a CSV para usarlos en tu proyecto
    distritos_2025.to_csv("poblacion_distritos_2025.csv", index=False, encoding="utf-8-sig")
    provincias_2025.to_csv("poblacion_provincias_2025.csv", index=False, encoding="utf-8-sig")
    departamentos_2025.to_csv("poblacion_departamentos_2025.csv", index=False, encoding="utf-8-sig")
