import pandas as pd
import os

# Config
INPUT_CSV = "csv/poblacion_distritos_2025.csv"
OUTPUT_CSV = "output/resumen_poblacion_provincias.csv"

# Lista de provincias solicitadas
PROVINCIAS_TARGET = [
    "LIMA", 
    "CALLAO", 
    "HUANCAYO", 
    "PIURA", 
    "TRUJILLO", 
    "HUANUCO", 
    "CAÑETE", 
    "CAJAMARCA", 
    "CHICLAYO", 
    "CUSCO", 
    "SAN ROMAN", 
    "CORONEL PORTILLO", 
    "PUNO", 
    "TACNA", 
    "AREQUIPA"
]

def main():
    if not os.path.exists(INPUT_CSV):
        print(f"Error: No se encuentra {INPUT_CSV}")
        return

    print("Leyendo CSV...")
    # Leer CSV, saltando posibles líneas vacías si es necesario, pero pandas suele manejarlo bien si headers están ok.
    # Vimos que la línea 2 era ",,,,".
    df = pd.read_csv(INPUT_CSV)
    
    # Limpieza básica
    df = df.dropna(subset=["provincia", "poblacion"])
    
    # Convertir a mayúsculas para asegurar coincidencia
    df["provincia_upper"] = df["provincia"].astype(str).str.upper().str.strip()
    
    # Normalizar nombres en la lista target también (por si acaso)
    target_upper = [p.upper() for p in PROVINCIAS_TARGET]
    
    # Filtrar
    # Nota: "HUANUCO" a veces viene con tilde "HUÁNUCO". "SAN ROMAN" -> "SAN ROMÁN".
    # Vamos a intentar hacer match flexible o normalizar tildes.
    # Una forma rápida es reemplazar ÁÉÍÓÚ por AEIOU en ambos lados.
    
    def normalizar(s):
        replacements = (
            ("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U")
        )
        for a, b in replacements:
            s = s.replace(a, b)
        return s

    df["provincia_norm"] = df["provincia_upper"].apply(normalizar)
    target_norm = [normalizar(p) for p in target_upper]
    
    # Filtrar
    df_filtered = df[df["provincia_norm"].isin(target_norm)].copy()
    
    # Asegurar población numérica
    df_filtered["poblacion"] = pd.to_numeric(df_filtered["poblacion"], errors="coerce").fillna(0)
    
    # Agrupar y sumar
    resumen = df_filtered.groupby("provincia_upper")["poblacion"].sum().reset_index()
    
    # Ordenar por población descendente
    resumen = resumen.sort_values("poblacion", ascending=False)
    
    # Formatear
    resumen["poblacion_fmt"] = resumen["poblacion"].apply(lambda x: f"{int(x):,}")
    
    print("\n=== POBLACIÓN TOTAL POR PROVINCIA (2025) ===")
    print(resumen.to_string(index=False))
    
    # Guardar
    if not os.path.exists("output"):
        os.makedirs("output")
    
    resumen.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    print(f"\nArchivo guardado en: {OUTPUT_CSV}")

if __name__ == "__main__":
    main()
