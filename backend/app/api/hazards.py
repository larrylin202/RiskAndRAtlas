import requests
from datetime import datetime, timedelta, timezone
from flask import Blueprint, Response, current_app, request, jsonify
from sqlalchemy import JSON, Text, cast, func, literal_column, select
from ..config import Config
from ..extensions import db
from ..models import HazardFeature

hazards_bp = Blueprint("hazards", __name__)

# hazard_features keeps a month of earthquakes (for scoring); the map shows the last day by default
EARTHQUAKE_DEFAULT_DAYS = 1
EARTHQUAKE_MAX_DAYS = 30


def _feature_collection(hazard_type, *criteria):
    """Return the stored features of one hazard type as a GeoJSON FeatureCollection response.

    The JSON is built in Postgres and passed through as text, so large wildfire
    polygons aren't parsed and re-serialized in Python. Feeds are refreshed in the
    background (services/refresh.py), so this never calls upstream.
    """
    feature = func.json_build_object(
        "type", "Feature",
        "id", HazardFeature.source_id,
        "properties", HazardFeature.properties,
        "geometry", cast(func.ST_AsGeoJSON(HazardFeature.geom), JSON),
    )
    collection = func.json_build_object(
        "type", "FeatureCollection",
        "features", func.coalesce(func.json_agg(feature), literal_column("'[]'::json")),
    )
    body = db.session.execute(
        select(cast(collection, Text))
        .where(HazardFeature.hazard_type == hazard_type, *criteria)
    ).scalar_one()
    return Response(body, mimetype="application/json")


@hazards_bp.route("/earthquakes", methods=["GET"])
def get_earthquakes():
    days = request.args.get("days", EARTHQUAKE_DEFAULT_DAYS, type=float)
    if not 0 < days <= EARTHQUAKE_MAX_DAYS:
        return jsonify({"error": f"days must be between 0 and {EARTHQUAKE_MAX_DAYS}"}), 400
    since = datetime.now(timezone.utc) - timedelta(days=days)
    return _feature_collection("earthquake", HazardFeature.observed_at >= since)

@hazards_bp.route("/wildfires", methods=["GET"])
def get_wildfires():
    return _feature_collection("wildfire")

FACILITY_MAX_SPAN_DEG = 0.5  # keeps the Overpass query small


@hazards_bp.route("/facilities", methods=["GET"])
def get_facilities():
    """Hospitals, fire stations or shelters inside a bounding box, loaded from OpenStreetMap on demand."""
    from ..services.osm import FACILITY_TAGS, fetch_facilities
    kind = request.args.get("type")
    box = [request.args.get(k, type=float) for k in ("south", "west", "north", "east")]
    if kind not in FACILITY_TAGS or None in box:
        return jsonify({"error": f"type ({', '.join(FACILITY_TAGS)}) and south, west, north, east are required"}), 400
    south, west, north, east = box
    if not (-90 <= south < north <= 90 and -180 <= west < east <= 180
            and north - south <= FACILITY_MAX_SPAN_DEG and east - west <= FACILITY_MAX_SPAN_DEG):
        return jsonify({"error": f"invalid bounding box (max {FACILITY_MAX_SPAN_DEG} degrees per side)"}), 400
    try:
        fetch_facilities(kind, south, west, north, east)
    except requests.RequestException as e:
        current_app.logger.warning("Overpass request failed: %s", type(e).__name__)
        return jsonify({"error": "Failed to fetch OpenStreetMap data"}), 502
    return _feature_collection(kind, func.ST_Intersects(
        HazardFeature.geom, func.ST_MakeEnvelope(west, south, east, north, 4326)))


@hazards_bp.route("/floods", methods=["GET"])
def get_floods():
    return _feature_collection("flood")

@hazards_bp.route("/flood-alerts", methods=["GET"])
def get_flood_alerts():
    return _feature_collection("flood_alert")


@hazards_bp.route("/air_quality", methods=["GET"])
def get_air_quality():
    zipcode = request.args.get("zip")
    latitude = request.args.get("lat", type=float)
    longitude = request.args.get("lon", type=float)
    api_key = Config.AIRNOW_API_KEY

    if not api_key:
        return jsonify({"error": "AirNow API key is not configured"}), 500

    if latitude is not None and longitude is not None:
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            return jsonify({"error": "Invalid latitude or longitude"}), 400

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "format": "application/json",
            "API_KEY": api_key,
        }

    elif zipcode:
        params = {
            "zipCode": zipcode,
            "format": "application/json",
            "API_KEY": api_key,
        }

    else:
        return jsonify({
            "error": "Either zip is required or both lat and lon are required"
        }), 400

    url = "https://www.airnowapi.org/aq/observation/current/ziplatlong/"

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        return jsonify(response.json())

    except requests.RequestException as e:
        # str(e) embeds the request URL, which contains the API key; don't return it
        current_app.logger.warning("AirNow request failed: %s", type(e).__name__)
        return jsonify({"error": "Failed to fetch AirNow data"}), 502

    except ValueError:
        return jsonify({
            "error": "AirNow returned an invalid JSON response"
        }), 502
