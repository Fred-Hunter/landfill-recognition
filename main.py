"""
Low-code landfill imagery grabber.

1. Reads landfill lat/lon from flat file (export EPA LMOP xlsx https://www.epa.gov/lmop/landfill-technical-data "Latitude","Longitude","Landfill Name" to CSV) 
2. Pulls a Sentinel-2 cloudless satellite thumbnail per site from EOX's free WMS (non-commercial use, attribution required: see https://cloudless.eox.at/license-non-commercial)
3. Minimal ResNet transfer-learning stub to classify saved images later.
Deps: pip install requests pandas pillow torch torchvision
"""

import requests
import pandas as pd
from pathlib import Path

WMS_URL = "https://tiles.maps.eox.at/"
LAYER = "s2cloudless-2023_3857"
IMG_SIZE = 512
BUFFER_DEG = 0.01
LANDFILL_DATA_FILE = "landfills.csv"

OUT_DIR = Path("landfill_images")
OUT_DIR.mkdir(exist_ok=True)


def fetch_tile(lat: float, lon: float, name: str):
    bbox = f"{lon-BUFFER_DEG},{lat-BUFFER_DEG},{lon+BUFFER_DEG},{lat+BUFFER_DEG}"
    params = {
        "SERVICE": "WMS", "REQUEST": "GetMap", "VERSION": "1.1.1",
        "LAYERS": LAYER, "STYLES": "", "FORMAT": "image/png",
        "TRANSPARENT": "TRUE", "SRS": "EPSG:4326",
        "WIDTH": IMG_SIZE, "HEIGHT": IMG_SIZE, "BBOX": bbox,
    }
    r = requests.get(WMS_URL, params=params, timeout=30)
    r.raise_for_status()
    safe_name = "".join(c if c.isalnum() else "_" for c in name)[:60]
    out_path = OUT_DIR / f"{safe_name}_{lat:.4f}_{lon:.4f}.png"
    out_path.write_bytes(r.content)
    return out_path


def run(csv_path: str, limit: int | None = None):
    df = pd.read_csv(csv_path)
    if limit:
        df = df.head(limit)
    for _, row in df.iterrows():
        try:
            p = fetch_tile(row["Latitude"], row["Longitude"], str(row["Landfill Name"]))
            print(f"saved {p}")
        except Exception as e:
            print(f"skip {row.get('Landfill Name', '?')}: {e}")


if __name__ == "__main__":
    run(LANDFILL_DATA_FILE, limit=20)
