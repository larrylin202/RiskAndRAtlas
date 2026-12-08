import os
import time
import requests
from ..config import Config
from .ingest import upsert_features

OVERPASS_URL = os.getenv("OVERPASS_URL", "https://overpass-api.de/api/interpreter")  # public servers are often busy; point at a mirror if needed
CACHE_SECONDS = 3600  # facilities change over weeks; also keeps us polite to Overpass

# layer name (= hazard_type) -> Overpass tag filters; one query line is emitted per filter
FACILITY_TAGS = {
    "hospital": ['"amenity"="hospital"'],
    "fire_station": ['"amenity"="fire_station"'],
    # OSM has no clean "disaster shelter" tag: amenity=shelter is mostly bus stops, so use social-facility shelters
    "shelter": ['"social_facility"="shelter"', '"amenity"="shelter"]["shelter_type"="disaster_shelter"'],
}

# shortcut: per-process cache, so it resets on restart and isn't shared between gunicorn workers; use Redis if that matters
_fetched = {}


def fetch_facilities(kind, south, west, north, east):
    """Load one facility type for a bounding box from OpenStreetMap into hazard_features."""
    key = (kind, round(south, 2), round(west, 2), round(north, 2), round(east, 2))
    if time.monotonic() - _fetched.get(key, -CACHE_SECONDS) < CACHE_SECONDS:
        return
    bbox = f"({south},{west},{north},{east})"
    query = "[out:json][timeout:25];(" + "".join(
        f"nwr[{t}]{bbox};" for t in FACILITY_TAGS[kind]) + ");out center tags;"
    # Overpass servers shed load with 429/502/504; one short retry covers the common case
    for attempt in range(2):
        resp = requests.post(OVERPASS_URL, data={"data": query}, timeout=30,
                             headers={"User-Agent": Config.NOMINATIM_USER_AGENT})
        if resp.ok or attempt == 1:
            break
        time.sleep(2)
    resp.raise_for_status()

    records = []
    for el in resp.json()["elements"]:
        lon, lat = (el["lon"], el["lat"]) if el["type"] == "node" else (
            el.get("center", {}).get("lon"), el.get("center", {}).get("lat"))
        if lon is None:
            continue
        tags = el.get("tags", {})
        records.append({
            "source_id": f'{el["type"]}/{el["id"]}',
            "title": tags.get("name"),
            "properties": {"title": tags.get("name"), "kind": kind, "tags": tags},
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
        })
    upsert_features("osm", kind, records, prune=False)
    _fetched[key] = time.monotonic()
