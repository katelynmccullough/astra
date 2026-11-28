
import requests
import pandas as pd
from pathlib import Path


URL = (
    "https://tigerweb.geo.census.gov/"
    "arcgis/rest/services/Census2020/"
    "tigerWMS_Census2020/MapServer/6/query"
)

PARAMS = {
    "where": "STATE='12' AND COUNTY='105'",
    "outFields": (
        "GEOID,NAME,POP100,"
        "INTPTLAT,INTPTLON,AREALAND"
    ),
    "returnGeometry": "false",
    "orderByFields": "GEOID",
    "f": "json"
}


print("Downloading Polk County Census data...")

response = requests.get(
    URL,
    params=PARAMS,
    timeout=60
)

response.raise_for_status()

payload = response.json()

if "error" in payload:
    raise RuntimeError(payload["error"])

if payload.get("exceededTransferLimit"):
    raise RuntimeError("Incomplete dataset returned.")

records = [
    feature["attributes"]
    for feature in payload["features"]
]

if not records:
    raise RuntimeError("No Census records returned.")

df = pd.DataFrame(records)

df = df.rename(columns={
    "GEOID": "geoid",
    "NAME": "name",
    "POP100": "population",
    "INTPTLAT": "lat",
    "INTPTLON": "lon",
    "AREALAND": "land_area_m2"
})

for column in [
    "population",
    "lat",
    "lon",
    "land_area_m2"
]:

    df[column] = pd.to_numeric(
        df[column],
        errors="raise"
    )

df["population"] = df["population"].astype(int)

df["land_area_km2"] = (
    df["land_area_m2"] / 1_000_000
)

df["population_density"] = (
    df["population"]
    / df["land_area_km2"].replace(0, float("nan"))
)

df["source"] = "US Census Bureau - 2020 Census"

output = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "polk_census_2020.csv"
)

output.parent.mkdir(
    parents=True,
    exist_ok=True
)

df.to_csv(output, index=False)

print("\nDownload successful!")
print("Census tracts:", len(df))
print("Total population:", df["population"].sum())
print("Duplicate GEOIDs:", df["geoid"].duplicated().sum())
print("Saved to:", output)

print("\nSample data:")
print(df.head().to_string(index=False))
