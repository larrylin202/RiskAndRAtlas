import re
import time
from flask import Blueprint, current_app, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from ..extensions import db
from ..models import Account

account_bp = Blueprint("account", __name__)

USERNAME_MIN, USERNAME_MAX = 3, 64
PASSWORD_MIN, PASSWORD_MAX = 8, 128
TOKEN_MAX_AGE_SECONDS = 30 * 24 * 3600
EMAIL_MAX = 254
# deliberately loose: the only real check is a confirmation email, which doesn't exist yet
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_SAVED_LOCATIONS = 50
MAX_LOCATION_NAME = 100
SIGNIN_MAX_FAILURES = 5
SIGNIN_WINDOW_SECONDS = 15 * 60
# shortcut: counters live in this process only (each gunicorn worker counts separately) and are lost on
# restart, and behind a proxy without ProxyFix the IP is the proxy's; move to Redis if that matters
_signin_failures = {}  # (ip, identifier) -> monotonic times of recent failed attempts


def _recent_failures(key):
    now = time.monotonic()
    if len(_signin_failures) > 10_000:  # forget stale keys so random usernames can't grow this forever
        for k in [k for k, v in _signin_failures.items() if not v or now - v[-1] > SIGNIN_WINDOW_SECONDS]:
            del _signin_failures[k]
    recent = [t for t in _signin_failures.get(key, []) if now - t < SIGNIN_WINDOW_SECONDS]
    _signin_failures[key] = recent
    return recent


# checked when the username is unknown so signin takes the same time either way
DUMMY_HASH = generate_password_hash("not-a-real-password")


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="account-token")


def _credentials():
    """Return (username, password) from the JSON body, or None when malformed."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return None
    username, password = body.get("username"), body.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return None
    return username.strip().lower(), password


def _session_response(username, status=200):
    # tokens signed with the built-in dev key could be forged by anyone who reads the repo
    if current_app.config["SECRET_KEY"] == "fallback-dev-key" and not current_app.debug:
        current_app.logger.error("SECRET_KEY is not set; refusing to issue account tokens")
        return jsonify({"error": "Accounts are not configured on this server"}), 500
    return jsonify({"username": username, "token": _serializer().dumps(username)}), status


def current_account():
    """The Account for the request's bearer token, or None."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        username = _serializer().loads(header[7:], max_age=TOKEN_MAX_AGE_SECONDS)
    except (BadSignature, SignatureExpired):
        return None
    return db.session.get(Account, username)


@account_bp.route("/signup", methods=["POST"])
def signup():
    creds = _credentials()
    body = request.get_json(silent=True)
    email = body.get("email") if isinstance(body, dict) else None
    if creds is None or not isinstance(email, str):
        return jsonify({"error": "username, email and password are required"}), 400
    username, password = creds
    email = email.strip().lower()
    if len(email) > EMAIL_MAX or not EMAIL_PATTERN.match(email):
        return jsonify({"error": "Enter a valid email address"}), 400
    if not USERNAME_MIN <= len(username) <= USERNAME_MAX:
        return jsonify({"error": f"Username must be {USERNAME_MIN}-{USERNAME_MAX} characters"}), 400
    if "@" in username:  # signin treats anything with "@" as an email, so a username must never look like one
        return jsonify({"error": "Username can't contain @"}), 400
    if not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        return jsonify({"error": f"Password must be {PASSWORD_MIN}-{PASSWORD_MAX} characters"}), 400

    def taken():
        if db.session.get(Account, username):
            return "That username is taken"
        if Account.query.filter_by(email=email).first():
            return "An account with that email already exists"
        return None

    # the unique constraints are the real guard; this check just gives a clear message
    if (message := taken()):
        return jsonify({"error": message}), 409
    db.session.add(Account(username=username, email=email, password=generate_password_hash(password), saved_locations={}))
    try:
        db.session.commit()
    except IntegrityError:  # someone signed up with the same name/email between the check and the insert
        db.session.rollback()
        return jsonify({"error": taken() or "That username or email is already registered"}), 409
    return _session_response(username, 201)


@account_bp.route("/signin", methods=["POST"])
def signin():
    creds = _credentials()
    if creds is None:
        return jsonify({"error": "username and password are required"}), 400
    identifier, password = creds  # the "username" field accepts either a username or an email
    key = (request.remote_addr, identifier[:EMAIL_MAX])
    recent = _recent_failures(key)
    if len(recent) >= SIGNIN_MAX_FAILURES:
        wait = int(SIGNIN_WINDOW_SECONDS - (time.monotonic() - recent[0])) + 1
        res = jsonify({"error": "Too many failed sign-in attempts. Try again later."})
        res.status_code, res.headers["Retry-After"] = 429, str(wait)
        return res
    account = (Account.query.filter_by(email=identifier).first() if "@" in identifier
               else db.session.get(Account, identifier))
    # one message for unknown user and wrong password, so usernames can't be probed
    if not check_password_hash(account.password if account else DUMMY_HASH, password) or account is None:
        recent.append(time.monotonic())
        return jsonify({"error": "Incorrect username or password"}), 401
    _signin_failures.pop(key, None)
    return _session_response(account.username)


@account_bp.route("/me", methods=["GET"])
def me():
    account = current_account()
    if account is None:
        return jsonify({"error": "Not signed in"}), 401
    return jsonify({"username": account.username})


@account_bp.route("/locations", methods=["GET"])
def list_locations():
    account = current_account()
    if account is None:
        return jsonify({"error": "Not signed in"}), 401
    return jsonify(account.saved_locations or {})


@account_bp.route("/locations/<name>", methods=["PUT"])
def save_location(name):
    account = current_account()
    if account is None:
        return jsonify({"error": "Not signed in"}), 401
    body = request.get_json(silent=True)
    lat, lon = (body.get("lat"), body.get("lon")) if isinstance(body, dict) else (None, None)
    is_number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if not (is_number(lat) and is_number(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        return jsonify({"error": "lat and lon are required and must be valid coordinates"}), 400
    name = name.strip()
    if not 1 <= len(name) <= MAX_LOCATION_NAME:
        return jsonify({"error": f"Name must be 1-{MAX_LOCATION_NAME} characters"}), 400

    # assign a new dict: SQLAlchemy doesn't see in-place changes to JSONB
    locations = dict(account.saved_locations or {})
    if name not in locations and len(locations) >= MAX_SAVED_LOCATIONS:
        return jsonify({"error": f"You can save up to {MAX_SAVED_LOCATIONS} locations"}), 400
    locations[name] = {"lat": lat, "lon": lon}
    account.saved_locations = locations
    db.session.commit()
    return jsonify(locations)


@account_bp.route("/locations/<name>", methods=["DELETE"])
def delete_location(name):
    account = current_account()
    if account is None:
        return jsonify({"error": "Not signed in"}), 401
    locations = dict(account.saved_locations or {})
    if locations.pop(name.strip(), None) is None:
        return jsonify({"error": "No such saved location"}), 404
    account.saved_locations = locations
    db.session.commit()
    return jsonify(locations)
