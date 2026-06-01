import json
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
import time

def geocode_plazas():
    locations = [
        {"provincia": "LIMA", "capital": "Lima"},
        {"provincia": "CALLAO", "capital": "Callao"},
        {"provincia": "HUANCAYO", "capital": "Huancayo"},
        {"provincia": "PIURA", "capital": "Piura"},
        {"provincia": "TRUJILLO", "capital": "Trujillo"},
        {"provincia": "HUANUCO", "capital": "Huanuco"},
        {"provincia": "CAÑETE", "capital": "San Vicente de Cañete"},
        {"provincia": "CAJAMARCA", "capital": "Cajamarca"},
        {"provincia": "CHICLAYO", "capital": "Chiclayo"},
        {"provincia": "CUSCO", "capital": "Cusco"},
        {"provincia": "SAN ROMAN", "capital": "Juliaca"},
        {"provincia": "CORONEL PORTILLO", "capital": "Pucallpa"},
        {"provincia": "PUNO", "capital": "Puno"},
        {"provincia": "TACNA", "capital": "Tacna"},
        {"provincia": "AREQUIPA", "capital": "Arequipa"}
    ]

    geolocator = Nominatim(user_agent="peru_plazas_locator_v1", timeout=10)
    geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1.5)
    
    results = []
    
    print("Geocoding locations...")
    
    for loc in locations:
        query = f"Plaza de Armas de {loc['capital']}, Peru"
        # Special case for Callao, maybe "Plaza Grau Callao" or just "Callao" if Plaza de Armas is ambiguous or doesn't exist as such.
        # But let's try "Plaza de Armas" first or "Plaza Matriz" for Callao.
        if loc['capital'] == "Callao":
             query = "Plaza Matriz, Callao, Peru" # Plaza Matriz is the main square in Callao
        
        location = geocode(query)
        
        if location:
            results.append({
                "provincia": loc["provincia"],
                "capital": loc["capital"],
                "lat": location.latitude,
                "lon": location.longitude
            })
            print(f"Found: {loc['capital']} -> {location.latitude}, {location.longitude}")
        else:
            # Fallback query
            query = f"{loc['capital']}, Peru"
            location = geocode(query)
            if location:
                results.append({
                    "provincia": loc["provincia"],
                    "capital": loc["capital"],
                    "lat": location.latitude,
                    "lon": location.longitude
                })
                print(f"Found (fallback): {loc['capital']} -> {location.latitude}, {location.longitude}")
            else:
                print(f"Not found: {loc['capital']}")
                results.append({
                    "provincia": loc["provincia"],
                    "capital": loc["capital"],
                    "lat": None,
                    "lon": None
                })

    print(json.dumps(results, indent=4))
    
    with open("plazas_coords.json", "w") as f:
        json.dump(results, f, indent=4)

if __name__ == "__main__":
    geocode_plazas()
