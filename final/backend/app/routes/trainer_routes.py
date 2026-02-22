from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import mongo
from bson import ObjectId

trainer_bp = Blueprint("trainer", __name__)

# ✅ Create or update trainer profile
@trainer_bp.route("/profile", methods=["POST"])
@jwt_required()
def create_or_update_profile():
    user_id = get_jwt_identity()

    full_name = request.form.get("full_name", "")
    bio = request.form.get("bio", "")
    experience = request.form.get("experience", "")

    profile_data = {
        "user_id": ObjectId(user_id),
        "full_name": full_name,
        "bio": bio,
        "experience": experience
    }

    existing = mongo.db.trainer_profiles.find_one({"user_id": ObjectId(user_id)})
    if existing:
        mongo.db.trainer_profiles.update_one(
            {"user_id": ObjectId(user_id)},
            {"$set": profile_data}
        )
        return jsonify({"message": "Profile updated successfully"}), 200
    else:
        mongo.db.trainer_profiles.insert_one(profile_data)
        return jsonify({"message": "Profile created successfully"}), 201

# 🧠 Add a skill to the trainer profile
@trainer_bp.route("/skills", methods=["POST"])
@jwt_required()
def add_skill():
    user_id = get_jwt_identity()

    data = request.get_json()
    skill = data.get("skill")
    level = data.get("level")

    if not skill or not level:
        return jsonify({"error": "Skill and level required"}), 400

    profile = mongo.db.trainer_profiles.find_one({"user_id": ObjectId(user_id)})
    if not profile:
        return jsonify({"error": "Trainer profile not found. Please create a profile first."}), 403

    mongo.db.trainer_profiles.update_one(
        {"user_id": ObjectId(user_id)},
        {"$push": {"skills": {"skill": skill, "level": level}}}
    )
    return jsonify({"message": "Skill added successfully"}), 200

# 📋 Get skills for logged-in trainer
@trainer_bp.route("/skills", methods=["GET"])
@jwt_required()
def get_skills():
    user_id = get_jwt_identity()

    profile = mongo.db.trainer_profiles.find_one({"user_id": ObjectId(user_id)})
    if not profile:
        return jsonify({"error": "Trainer profile not found. Please create a profile first."}), 403

    return jsonify({"skills": profile.get("skills", [])}), 200

# ✅ Check if trainer profile exists
@trainer_bp.route("/check_profile", methods=["GET"])
@jwt_required()
def check_profile():
    user_id = get_jwt_identity()

    profile = mongo.db.trainer_profiles.find_one({"user_id": ObjectId(user_id)})
    return jsonify({"has_profile": bool(profile)}), 200

# 📅 Get bookings for the logged-in trainer
@trainer_bp.route("/bookings", methods=["GET"])
@jwt_required()
def get_trainer_bookings():
    user_id = get_jwt_identity()

    profile = mongo.db.trainer_profiles.find_one({"user_id": ObjectId(user_id)})
    if not profile:
        return jsonify({"error": "Trainer profile not found"}), 403

    trainer_id = profile["_id"]
    bookings = list(mongo.db.bookings.find({"trainer_id": trainer_id}))

    formatted = []
    for b in bookings:
        uid = b.get("user_id")
        if isinstance(uid, str):
            try:
                uid = ObjectId(uid)
            except:
                continue

        learner = mongo.db.users.find_one({"_id": uid}) if uid else None

        formatted.append({
            "name": learner["name"] if learner else "Unknown",
            "email": learner["email"] if learner else "N/A",
            "date": b.get("date", ""),
            "time": b.get("time", ""),
            "user_id": str(uid) if uid else None  # ✅ added
        })

    return jsonify(formatted), 200


# 📝 Get reviews received by the logged-in trainer (✅ fixed)
@trainer_bp.route("/reviews", methods=["GET"])
@jwt_required()
def get_trainer_reviews():
    user_id = get_jwt_identity()

    profile = mongo.db.trainer_profiles.find_one({"user_id": ObjectId(user_id)})
    if not profile:
        return jsonify({"error": "Trainer profile not found"}), 403

    reviews = list(mongo.db.reviews.find({"trainer_id": ObjectId(user_id)}))

    formatted = []
    for review in reviews:
        learner = mongo.db.users.find_one({"_id": review["user_id"]})
        learner_name = learner["name"] if learner else "Unknown"

        formatted.append({
            "learner_name": learner_name,
            "rating": review.get("rating", ""),
            "comment": review.get("comment", "")
        })

    return jsonify(formatted), 200

@trainer_bp.route("/send_link", methods=["POST"])
@jwt_required()
def send_meeting_link():
    trainer_id = get_jwt_identity()
    data = request.get_json()
    user_id = data.get("user_id")
    link = data.get("link")
    date = data.get("date")
    time = data.get("time")

    if not user_id or not link or not date or not time:
        return jsonify({"error": "Missing required fields"}), 400

    try:
        # store in a new collection 'meeting_links'
        mongo.db.meeting_links.insert_one({
            "trainer_id": ObjectId(trainer_id),
            "user_id": ObjectId(user_id),
            "link": link,
            "date": date,
            "time": time
        })
        return jsonify({"msg": "Meeting link sent successfully"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500
@trainer_bp.route("/profile", methods=["GET"])
@jwt_required()
def get_trainer_profile():
    user_id = get_jwt_identity()
    profile = mongo.db.trainer_profiles.find_one({"user_id": ObjectId(user_id)})
    user = mongo.db.users.find_one({"_id": ObjectId(user_id)})

    if not profile:
        return jsonify({"error": "Profile not found"}), 404
    
    return jsonify({
        "full_name": profile.get("full_name"),
        "bio": profile.get("bio"),
        "experience": profile.get("experience"),
        "email": user.get("email", "N/A")
    }), 200

