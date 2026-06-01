import pandas as pd
from geopy.geocoders import Nominatim

def fix_coords():
    df = pd.read_csv("csv/cineplanet_coords_v2.csv")
    
    geolocator = Nominatim(user_agent="cineplanet_locator_peru_fix")
    
    # Manual fixes
    corrections = {
        "CP Huanuco Real Plaza": "Real Plaza Huanuco, Peru",
        "CP Norte": "Royal Plaza, Independencia, Lima, Peru", # Cineplanet Norte is in Royal Plaza
        "CP Centro Civico": "Real Plaza Centro Civico, Lima, Peru", # Just to be sure
        "CP San Miguel": "Plaza San Miguel, Lima, Peru",
        "CP Villa El Salvador": "MegaPlaza Villa El Salvador II, Peru" # Often tricky
    }
    
    for index, row in df.iterrows():
        cine = row["cine"]
        if cine in corrections:
            query = corrections[cine]
            print(f"Fixing {cine} with query: {query}")
            try:
                location = geolocator.geocode(query)
                if location:
                    print(f"  -> Found: {location.latitude}, {location.longitude}")
                    df.at[index, "latitud"] = location.latitude
                    df.at[index, "longitud"] = location.longitude
                else:
                    print("  -> Failed.")
            except Exception as e:
                print(f"  -> Error: {e}")

    # Check for nulls
    missing = df[df["latitud"].isnull()]
    if not missing.empty:
        print("Still missing coordinates for:")
        print(missing["cine"])
        
    df.to_csv("csv/cineplanet_coords_final.csv", index=False, encoding="utf-8-sig")
    print("Saved to csv/cineplanet_coords_final.csv")

if __name__ == "__main__":
    fix_coords()
