from flask import Blueprint, request, jsonify
from app import mongo
from bson import ObjectId
from datetime import datetime
from flask_jwt_extended import jwt_required, get_jwt_identity

user_bp = Blueprint("user", __name__)

# 🔎 Get all trainers with profiles
@user_bp.route("/trainers", methods=["GET"])
def get_all_trainers():
    profiles = mongo.db.trainer_profiles.find()
    result = []
    for p in profiles:
        user = mongo.db.users.find_one({"_id": p["user_id"]})
        if user:
            result.append({
                "id": str(user["_id"]),
                "name": p.get("full_name", user["name"]),
                "email": user["email"],
                "bio": p.get("bio", ""),
                "experience": p.get("experience", ""),
                "skills": p.get("skills", [])
            })
    return jsonify(result), 200

# 🔍 Search trainers by skill
@user_bp.route("/trainers/search", methods=["GET"])
def search_trainers_by_skill():
    skill = request.args.get("skill")
    matched = mongo.db.trainer_profiles.find({"skills.skill": {"$regex": skill, "$options": "i"}})
    result = []
    for trainer in matched:
        user = mongo.db.users.find_one({"_id": trainer["user_id"]})
        result.append({
            "id": str(user["_id"]),
            "name": trainer.get("full_name", user["name"]),
            "email": user["email"],
            "skills": trainer.get("skills", []),
            "bio": trainer.get("bio", ""),
            "experience": trainer.get("experience", "")
        })
    return jsonify(result), 200

# 📅 Book a trainer (uses JWT)
@user_bp.route("/book", methods=["POST"])
@jwt_required()
def book_trainer():
    data = request.json
    user_id = get_jwt_identity()

    trainer_profile = mongo.db.trainer_profiles.find_one({"full_name": data["trainer_name"]})
    if not trainer_profile:
        return jsonify({"error": "Trainer not found"}), 404

    trainer_id = trainer_profile["_id"]

    try:
        booking = {
            "user_id": ObjectId(user_id),
            "trainer_id": trainer_id,
            "date": data["date"],
            "time": data["time"],
            "created_at": datetime.utcnow()
        }
        mongo.db.bookings.insert_one(booking)
        return jsonify({"msg": "Booking confirmed!"}), 201
    except Exception:
        return jsonify({"error": "Invalid booking data"}), 400

# 📖 View user bookings (JWT-based version)
@user_bp.route("/my_bookings", methods=["GET"])
@jwt_required()
def view_my_bookings():
    user_id = get_jwt_identity()
    bookings = mongo.db.bookings.find({"user_id": ObjectId(user_id)})
    result = []
    for b in bookings:
        trainer_id = b["trainer_id"]
        if isinstance(trainer_id, str):
            try:
                trainer_id = ObjectId(trainer_id)
            except:
                continue
        trainer_profile = mongo.db.trainer_profiles.find_one({"_id": trainer_id})
        result.append({
            "trainer_name": trainer_profile["full_name"] if trainer_profile else "Unknown",
            "date": b["date"],
            "time": b["time"]
        })
    return jsonify(result), 200

# ⭐ Leave a review
@user_bp.route("/review", methods=["POST"])
@jwt_required()
def leave_review():
    data = request.json
    user_id = get_jwt_identity()
    review = {
        "user_id": ObjectId(user_id),
        "trainer_id": ObjectId(data["trainer_id"]),
        "rating": data["rating"],
        "comment": data["comment"],
        "created_at": datetime.utcnow()
    }
    mongo.db.reviews.insert_one(review)
    return jsonify({"msg": "Review submitted"}), 201

# 📆 View schedule
@user_bp.route("/schedule/<user_id>", methods=["GET"])
def get_schedule(user_id):
    bookings = mongo.db.bookings.find({"user_id": ObjectId(user_id)})
    schedule = []
    for b in bookings:
        trainer_id = b["trainer_id"]
        if isinstance(trainer_id, str):
            try:
                trainer_id = ObjectId(trainer_id)
            except:
                continue
        trainer_profile = mongo.db.trainer_profiles.find_one({"_id": trainer_id})
        schedule.append({
            "trainer_name": trainer_profile["full_name"] if trainer_profile else "Unknown",
            "date": b["date"],
            "time": b["time"]
        })
    return jsonify(schedule), 200
# 🧩 Fetch meeting links for this user
@user_bp.route("/meeting_links", methods=["GET"])
@jwt_required()
def get_meeting_links():
    user_id = get_jwt_identity()

    # find all links sent to this user
    links = mongo.db.meeting_links.find({"user_id": ObjectId(user_id)})
    result = []

    for link in links:
        trainer = mongo.db.users.find_one({"_id": ObjectId(link["trainer_id"])})
        trainer_profile = mongo.db.trainer_profiles.find_one({"user_id": ObjectId(link["trainer_id"])})
        result.append({
            "link": link["link"],
            "date": link["date"],
            "time": link["time"],
            "trainer_name": trainer["name"] if trainer else "Unknown",
            "trainer_bio": trainer_profile["bio"] if trainer_profile else "",
        })

    return jsonify(result), 200

