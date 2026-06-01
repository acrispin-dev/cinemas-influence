import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
import time
import re

def clean_address(address):
    # Remove floor info, S/N, Mz, Lt
    address = re.sub(r'\s(Piso|2do|3er)\s?\d*', '', address, flags=re.IGNORECASE)
    address = re.sub(r'\sS/N', '', address, flags=re.IGNORECASE)
    address = re.sub(r'\sMz\.?\s?[A-Z0-9]+', '', address, flags=re.IGNORECASE)
    address = re.sub(r'\sLt\.?\s?[A-Z0-9]+', '', address, flags=re.IGNORECASE)
    address = re.sub(r'\s-\s?Int\s?\d*', '', address, flags=re.IGNORECASE)
    return address.strip()

def geocode_cineplanet():
    df = pd.read_csv("csv/cineplanet_addresses.csv")
    
    geolocator = Nominatim(user_agent="cineplanet_locator_peru_v2")
    geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1.5)
    
    lats = []
    lons = []
    
    print(f"Geocoding {len(df)} addresses...")
    
    for index, row in df.iterrows():
        cine_name = row["cine"]
        raw_address = row["direccion"]
        
        # Strategy 1: Search by POI Name (e.g., "Cineplanet Alcazar")
        clean_name = cine_name.replace("CP ", "Cineplanet ")
        
        search_queries = []
        
        # 1. POI Name
        search_queries.append(f"{clean_name}, Peru")
        
        # 2. Address with City inference
        city = "Lima" # Default
        if "Arequipa" in cine_name: city = "Arequipa"
        elif "Chiclayo" in cine_name: city = "Chiclayo"
        elif "Piura" in cine_name: city = "Piura"
        elif "Trujillo" in cine_name: city = "Trujillo"
        elif "Cusco" in cine_name: city = "Cusco"
        elif "Huancayo" in cine_name: city = "Huancayo"
        elif "Tacna" in cine_name: city = "Tacna"
        elif "Puno" in cine_name: city = "Puno"
        elif "Juliaca" in cine_name: city = "Juliaca"
        elif "Pucallpa" in cine_name: city = "Pucallpa"
        elif "Huanuco" in cine_name: city = "Huanuco"
        elif "Cajamarca" in cine_name: city = "Cajamarca"
        
        cleaned_addr = clean_address(raw_address)
        search_queries.append(f"{cleaned_addr}, {city}, Peru")
        
        # 3. Just the Mall/Location name if it looks like one
        location_part = cine_name.replace("CP ", "")
        search_queries.append(f"{location_part}, {city}, Peru")

        found = False
        for query in search_queries:
            print(f"  Trying: {query}")
            try:
                location = geocode(query)
                if location:
                    lats.append(location.latitude)
                    lons.append(location.longitude)
                    print(f"  -> Found: {location.latitude}, {location.longitude}")
                    found = True
                    break
            except Exception as e:
                print(f"    Error: {e}")
        
        if not found:
            print("  -> Failed all attempts.")
            lats.append(None)
            lons.append(None)
                
    df["latitud"] = lats
    df["longitud"] = lons
    
    # Save
    df.to_csv("csv/cineplanet_coords_v2.csv", index=False, encoding="utf-8-sig")
    print("Saved to csv/cineplanet_coords_v2.csv")

if __name__ == "__main__":
    geocode_cineplanet()
