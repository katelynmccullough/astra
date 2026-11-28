
import requests
import pandas as pd

from pathlib import Path
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[1]

URL = (
    "https://services.arcgis.com/"
    "XG15cJAlne2vxtgt/arcgis/rest/services/"
    "National_Risk_Index_Census_Tracts/"
    "FeatureServer/0/query"
)

FIELDS = {
    "TRACTFIPS": "geoid",
    "RISK_SCORE": "overall_risk",
    "HRCN_EALS": "hurricane_loss_score",
    "IFLD_EALS": "flood_loss_score",
    "HRCN_RISKS": "hurricane_risk",
    "IFLD_RISKS": "flood_risk",
    "SOVI_SCORE": "social_vulnerability",
    "RESL_SCORE": "community_resilience",
    "NRI_VER": "nri_version"
}

PARAMS = {
    "where": "STCOFIPS='12105'",
    "outFields": ",".join(FIELDS),
    "returnGeometry": "false",
    "orderByFields": "TRACTFIPS",
    "f": "json"
}


# --------------------------------
# DOWNLOAD FEMA DATA
# --------------------------------

print("Downloading FEMA National Risk Index...")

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
    raise RuntimeError("Incomplete FEMA dataset.")

records = [
    feature["attributes"]
    for feature in payload.get("features", [])
]

if not records:
    raise RuntimeError("No FEMA records returned.")

fema = pd.DataFrame(records)

fema = fema.rename(columns=FIELDS)


# --------------------------------
# VALIDATE FEMA DATA
# --------------------------------

fema["geoid"] = (
    fema["geoid"]
    .astype(str)
    .str.strip()
)

if not fema["geoid"].str.fullmatch(
    r"12105\d{6}"
).all():
    raise ValueError("Invalid tract identifiers.")

if fema["geoid"].duplicated().any():
    raise ValueError("Duplicate FEMA GEOIDs.")

numeric_columns = [
    "overall_risk",
    "hurricane_loss_score",
    "flood_loss_score",
    "hurricane_risk",
    "flood_risk",
    "social_vulnerability",
    "community_resilience"
]

for column in numeric_columns:

    fema[column] = pd.to_numeric(
        fema[column],
        errors="coerce"
    )

    fema[column] = fema[column].where(
        fema[column].between(0, 100)
    )

fema["fema_source"] = (
    "FEMA National Risk Index"
)

fema["retrieved_at_utc"] = (
    datetime.now(timezone.utc).isoformat()
)


# --------------------------------
# SAVE FEMA DATA
# --------------------------------

output = ROOT / "data" / "polk_fema_nri.csv"

fema.to_csv(
    output,
    index=False
)

print("\nFEMA download successful!")
print("FEMA tracts:", len(fema))

print(
    "Dataset versions:",
    fema["nri_version"].unique()
)

print(
    "Duplicate GEOIDs:",
    fema["geoid"].duplicated().sum()
)

print("\nMissing FEMA scores:")

print(
    fema[numeric_columns]
    .isna()
    .sum()
)


# --------------------------------
# MERGE CENSUS AND FEMA DATA
# --------------------------------

census = pd.read_csv(
    ROOT / "data" / "polk_census_2020.csv",
    dtype={"geoid": str}
)

merged = census.merge(
    fema,
    on="geoid",
    how="left",
    validate="one_to_one",
    indicator=True
)

matched = (
    merged["_merge"] == "both"
).sum()

unmatched = (
    merged["_merge"] != "both"
).sum()

print("\nCensus and FEMA merge:")

print("Census records:", len(census))
print("Matched records:", matched)
print("Unmatched records:", unmatched)

if merged["population"].sum() != census["population"].sum():
    raise RuntimeError("Population changed during merge.")

print(
    "Population preserved:",
    merged["population"].sum()
)

merged = merged.rename(
    columns={"_merge": "fema_match_status"}
)

merged_output = (
    ROOT / "data" / "polk_integrated.csv"
)

merged.to_csv(
    merged_output,
    index=False
)

print("\nIntegrated dataset saved to:")
print(merged_output)

print("\nSample integrated data:")

print(
    merged[
        [
            "geoid",
            "population",
            "hurricane_loss_score",
            "flood_loss_score",
            "social_vulnerability"
        ]
    ].head().to_string(index=False)
)
