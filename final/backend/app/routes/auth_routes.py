from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from app import mongo, bcrypt
import jwt
import datetime
import os

auth_bp = Blueprint("auth", __name__)

# 📝 User Registration
@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify({"error": "Missing required fields"}), 400

    existing_user = mongo.db.users.find_one({"email": email})
    if existing_user:
        return jsonify({"error": "Email already exists"}), 409

    try:
        hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
    except Exception:
        return jsonify({"error": "Password hashing failed"}), 500

    user_data = {
        "name": name,
        "email": email,
        "password": hashed_pw,
        "role": "user",  # default role
        "created_at": datetime.datetime.utcnow()
    }

    mongo.db.users.insert_one(user_data)

    return jsonify({"message": "User registered successfully"}), 201

# 🔐 User Login with JWT Token
@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Missing email or password"}), 400

    user = mongo.db.users.find_one({"email": email})
    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    try:
        if not bcrypt.check_password_hash(user["password"], password):
            return jsonify({"error": "Invalid credentials"}), 401
    except ValueError:
        return jsonify({"error": "Invalid stored password format"}), 500

    try:
        # Use flask_jwt_extended to create token with required claims
        access_token = create_access_token(
            identity=str(user["_id"]),
            additional_claims={"role": user["role"]}
        )
    except Exception as e:
        return jsonify({"error": "Token generation failed"}), 500

    return jsonify({
        "token": access_token,
        "userType": user["role"]
    }), 200