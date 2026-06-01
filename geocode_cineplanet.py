import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
import time

def geocode_cineplanet():
    df = pd.read_csv("csv/cineplanet_addresses.csv")
    
    geolocator = Nominatim(user_agent="cineplanet_locator_peru_v1")
    geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1.5)
    
    lats = []
    lons = []
    
    print(f"Geocoding {len(df)} addresses...")
    
    for index, row in df.iterrows():
        address = row["direccion"]
        cine = row["cine"]
        
        # Clean/Enhance address
        search_query = f"{address}, Peru"
        
        # Heuristics to improve accuracy
        if "Arequipa" in cine and "Arequipa" not in address:
            search_query = f"{address}, Arequipa, Peru"
        elif "Chiclayo" in cine and "Chiclayo" not in address:
            search_query = f"{address}, Chiclayo, Peru"
        elif "Piura" in cine and "Piura" not in address:
            search_query = f"{address}, Piura, Peru"
        elif "Trujillo" in cine and "Trujillo" not in address:
            search_query = f"{address}, Trujillo, Peru"
        elif "Cusco" in cine and "Cusco" not in address:
            search_query = f"{address}, Cusco, Peru"
        elif "Huancayo" in cine and "Huancayo" not in address:
            search_query = f"{address}, Huancayo, Peru"
        elif "Tacna" in cine and "Tacna" not in address:
            search_query = f"{address}, Tacna, Peru"
        elif "Puno" in cine and "Puno" not in address:
            search_query = f"{address}, Puno, Peru"
        elif "Juliaca" in cine and "Juliaca" not in address:
            search_query = f"{address}, Juliaca, Peru"
        elif "Pucallpa" in cine and "Pucallpa" not in address:
            search_query = f"{address}, Pucallpa, Peru"
        elif "Huanuco" in cine and "Huanuco" not in address:
            search_query = f"{address}, Huanuco, Peru"
        elif "Cajamarca" in cine and "Cajamarca" not in address:
            search_query = f"{address}, Cajamarca, Peru"
        else:
            # Default to Lima if no other city is mentioned and it's not explicit
            # But be careful. "CP Alcazar" is in Lima.
            # Let's try adding "Lima" if the query fails initially?
            # Or just append "Peru" first.
            pass

        print(f"Geocoding: {search_query}")
        location = geocode(search_query)
        
        if location:
            lats.append(location.latitude)
            lons.append(location.longitude)
            print(f"  -> Found: {location.latitude}, {location.longitude}")
        else:
            # Retry with Lima if it failed and didn't have a city
            if "Lima" not in search_query and "Arequipa" not in search_query: # etc
                 print("  -> Not found. Retrying with Lima...")
                 search_query_lima = f"{address}, Lima, Peru"
                 location = geocode(search_query_lima)
                 if location:
                     lats.append(location.latitude)
                     lons.append(location.longitude)
                     print(f"  -> Found in Lima: {location.latitude}, {location.longitude}")
                 else:
                     print("  -> Failed.")
                     lats.append(None)
                     lons.append(None)
            else:
                print("  -> Failed.")
                lats.append(None)
                lons.append(None)
                
    df["latitud"] = lats
    df["longitud"] = lons
    
    # Save
    df.to_csv("csv/cineplanet_coords.csv", index=False, encoding="utf-8-sig")
    print("Saved to csv/cineplanet_coords.csv")

if __name__ == "__main__":
    geocode_cineplanet()
