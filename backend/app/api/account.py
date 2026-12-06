import requests
import json
from flask import Blueprint, request, jsonify
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from ..config import Config
from ..extensions import db
from ..models import Account

account_bp = Blueprint("account", __name__)

@account_bp.route("/create_account", methods=["GET"])
def create_account():
    username_input = request.args.get("username", type=str)
    password_input = request.args.get("password", type=str)

    if username_input == "" or password_input == "":
        return jsonify({
            "error": "Both username and password are required."
        }), 400

    account = db.session.execute(select(Account).filter_by(username=username_input)).scalar_one_or_none()

    if account is None:
        db.session.execute(insert(Account).values(username=username_input, password=password_input))
        db.session.commit()
        return jsonify({
            "message": "Successfully created account"
        })
    
    return jsonify({
        "error": "Entered username belongs to an existing account."
    }), 400
    
    
@account_bp.route("/authenticate", methods=["GET"])
def authenticate():
    username_input = request.args.get("username", type=str)
    password_input = request.args.get("password", type=str)

    if username_input == "" or password_input == "":
        return jsonify({
            "error": "Both username and password are required"
        }), 400

    account = db.session.execute(select(Account).filter_by(username=username_input)).scalar_one_or_none()

    if account is None or account.password != password_input:
            return jsonify({
                "error": "Username or password is incorrect"
            }), 400
    
    return jsonify({
        "username": account.username
    })
    