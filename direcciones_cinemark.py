import requests
from bs4 import BeautifulSoup
import re
import pandas as pd
import os

def scrape_cinemark():
    url = "https://www.cinemark-peru.com/cines"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    # Check if we already have the file to avoid unnecessary requests during dev
    if os.path.exists("cinemark_raw.html"):
        with open("cinemark_raw.html", "r", encoding="utf-8") as f:
            html_content = f.read()
    else:
        response = requests.get(url, headers=headers)
        html_content = response.text
        with open("cinemark_raw.html", "w", encoding="utf-8") as f:
            f.write(html_content)

    soup = BeautifulSoup(html_content, "html.parser")
    
    cinemas_data = []
    
    # The structure seems to be Accordion items.
    # Based on grep: id="Cinemark Jockey Plaza" in a div.
    # And h2 with class MuiTypography-h2 contains the name.
    
    # Let's find all accordion summaries or headers
    # Looking at the grep output: <div class="MuiButtonBase-root ... id="Cinemark Jockey Plaza">
    
    # We can iterate over all elements that look like cinema containers.
    # The grep showed: <div class="MuiPaper-root ... MuiAccordion-root ...">
    
    accordions = soup.find_all("div", class_=lambda x: x and "MuiAccordion-root" in x)
    
    for acc in accordions:
        try:
            # Name
            # The id is in the summary div
            summary = acc.find("div", role="button")
            if not summary:
                continue
            
            cinema_name = summary.get("id")
            if not cinema_name:
                # Try finding h2
                h2 = acc.find("h2")
                if h2:
                    cinema_name = h2.get_text(strip=True)
            
            if not cinema_name:
                continue

            # Address
            # It was in an h4 with class mui-1oino8b (this class might be dynamic/hashed)
            # But it seems to be inside the collapse wrapper -> MuiBox-root mui-1eez8xh
            # Let's look for the iframe first, the address is usually near it.
            
            iframe = acc.find("iframe")
            lat, lon = None, None
            
            if iframe:
                src = iframe.get("src", "")
                # Pattern: !2d-76.97810272391128!3d-12.085298742621475
                match = re.search(r"!2d([-\d.]+)!3d([-\d.]+)", src)
                if match:
                    lon = float(match.group(1))
                    lat = float(match.group(2))
            
            # Address extraction
            # It seems to be the first h4 after the map or in the same box
            # <div class="MuiBox-root mui-1eez8xh"><h4 ...>Address</h4>
            # We can try to find all h4s in the details and pick the one that looks like an address
            # or just pick the one in the box next to the map.
            
            address = "Dirección no encontrada"
            
            # Find the details section
            details = acc.find("div", class_=lambda x: x and "MuiCollapse-root" in x)
            if details:
                # The address seems to be in a box with class mui-1eez8xh (might change)
                # But it is definitely an h4.
                # Let's get all h4s in the details
                h4s = details.find_all("h4")
                # Usually the address is one of them. 
                # Based on grep: "Av. Javier Prado..."
                # "Horarios de apertura" is also an h4.
                # "2D | 3D..." is also an h4.
                
                for h4 in h4s:
                    text = h4.get_text(strip=True)
                    # Filter out opening hours and formats
                    if any(x in text for x in ["Horarios", "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo", "2D", "3D", "XD", "DBOX", "Premier", "Sala"]):
                        continue
                    
                    # If it's not one of those, it's likely the address
                    # Addresses usually have numbers or "Av." or "Jr." or "Calle" or "Centro Comercial"
                    if len(text) > 5: 
                        address = text
                        break
            
            if cinema_name == "POLÍTICAS DE LA EMPRESA":
                continue

            cinemas_data.append({
                "cadena": "Cinemark",
                "cine": cinema_name,
                "direccion": address,
                "latitud": lat,
                "longitud": lon
            })
            
        except Exception as e:
            print(f"Error parsing cinema: {e}")

    df = pd.DataFrame(cinemas_data)
    return df

if __name__ == "__main__":
    df = scrape_cinemark()
    print(df)
    
    # Ensure csv directory exists
    os.makedirs("csv", exist_ok=True)
    df.to_csv("csv/cinemark_coords.csv", index=False, encoding="utf-8-sig")
    print("Datos guardados en csv/cinemark_coords.csv")
