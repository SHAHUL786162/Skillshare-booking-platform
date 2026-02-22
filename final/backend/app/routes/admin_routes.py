from flask import Blueprint, request, jsonify
from app import mongo, bcrypt
from bson import ObjectId
from datetime import datetime
from flask_jwt_extended import jwt_required

admin_bp = Blueprint("admin", __name__)

# 👥 View all learners with search
@admin_bp.route("/users", methods=["GET"])
def get_all_users():
    search = request.args.get("search", "").strip()
    query = {"role": "user"}
    if search:
        query["name"] = {"$regex": search, "$options": "i"}
    users = mongo.db.users.find(query)
    return jsonify([
        {"id": str(u["_id"]), "name": u["name"], "email": u["email"]}
        for u in users
    ]), 200

# ❌ Delete learner and their bookings
@admin_bp.route("/users/<user_id>", methods=["DELETE"])
def delete_user(user_id):
    try:
        user_oid = ObjectId(user_id)
        mongo.db.users.delete_one({"_id": user_oid})
        mongo.db.bookings.delete_many({"user_id": user_oid})
        return jsonify({"msg": "User and their bookings deleted"}), 200
    except:
        return jsonify({"msg": "Invalid user ID"}), 400

# 👨‍🏫 View all trainers
@admin_bp.route("/trainers", methods=["GET"])
def get_all_trainers():
    search = request.args.get("search", "").strip().lower()
    trainer_profiles = mongo.db.trainer_profiles.find()
    trainers = []
    for profile in trainer_profiles:
        user = mongo.db.users.find_one({"_id": profile["user_id"]})
        if user:
            if search and search not in user["name"].lower():
                continue
            trainers.append({
                "id": str(user["_id"]),
                "name": user["name"],
                "email": user["email"],
                "bio": profile.get("bio", ""),
                "experience": profile.get("experience", ""),
                "skills": profile.get("skills", [])
            })
    return jsonify(trainers), 200

# ❌ Delete trainer
@admin_bp.route("/trainers/<trainer_id>", methods=["DELETE"])
def delete_trainer(trainer_id):
    try:
        trainer_oid = ObjectId(trainer_id)
        mongo.db.users.delete_one({"_id": trainer_oid})
        mongo.db.trainer_profiles.delete_one({"user_id": trainer_oid})
        return jsonify({"msg": "Trainer and their profile deleted"}), 200
    except:
        return jsonify({"msg": "Invalid trainer ID"}), 400

# 💬 View reviews
@admin_bp.route("/reviews", methods=["GET"])
def get_all_reviews():
    search = request.args.get("search", "").strip().lower()
    reviews = mongo.db.reviews.find()
    result = []
    for review in reviews:
        user = mongo.db.users.find_one({"_id": review["user_id"]})
        user_name = user["name"] if user else "Unknown"

        trainer_user = mongo.db.users.find_one({"_id": review["trainer_id"]})
        trainer_profile = mongo.db.trainer_profiles.find_one({"user_id": review["trainer_id"]})
        trainer_name = trainer_profile["full_name"] if trainer_profile else (
            trainer_user["name"] if trainer_user else "Unknown"
        )

        if search and search not in user_name.lower() and search not in trainer_name.lower():
            continue

        result.append({
            "id": str(review["_id"]),
            "user_name": user_name,
            "trainer_name": trainer_name,
            "rating": review.get("rating", ""),
            "comment": review.get("comment", "")
        })
    return jsonify(result), 200

# ❌ Delete review
@admin_bp.route("/reviews/<review_id>", methods=["DELETE"])
def delete_review(review_id):
    try:
        mongo.db.reviews.delete_one({"_id": ObjectId(review_id)})
        return jsonify({"msg": "Review deleted"}), 200
    except:
        return jsonify({"msg": "Invalid review ID"}), 400

# 📅 View bookings
@admin_bp.route("/bookings", methods=["GET"])
def get_all_bookings():
    search = request.args.get("search", "").strip().lower()
    bookings = mongo.db.bookings.find()
    result = []
    for b in bookings:
        learner = mongo.db.users.find_one({"_id": b.get("user_id")})
        trainer_profile = mongo.db.trainer_profiles.find_one({"_id": b.get("trainer_id")})

        learner_name = learner["name"] if learner else "Unknown"
        trainer_name = trainer_profile["full_name"] if trainer_profile else "Unknown"

        if search and search not in learner_name.lower() and search not in trainer_name.lower():
            continue

        result.append({
            "id": str(b["_id"]),
            "learner": learner_name,
            "trainer": trainer_name,
            "date": b.get("date", ""),
            "time": b.get("time", "")
        })
    return jsonify(result), 200

# ❌ Delete booking
@admin_bp.route("/bookings/<booking_id>", methods=["DELETE"])
def delete_booking(booking_id):
    try:
        mongo.db.bookings.delete_one({"_id": ObjectId(booking_id)})
        return jsonify({"msg": "Booking deleted"}), 200
    except:
        return jsonify({"msg": "Invalid booking ID"}), 400

# ➕ Add a new user
@admin_bp.route("/users", methods=["POST"])
def add_user():
    data = request.get_json()
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify({"error": "Missing required fields"}), 400

    existing = mongo.db.users.find_one({"email": email})
    if existing:
        return jsonify({"error": "Email already exists"}), 409

    try:
        hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
    except Exception as e:
        return jsonify({"error": f"Could not hash password: {str(e)}"}), 500

    new_user = {
        "name": name,
        "email": email,
        "password": hashed_pw,
        "role": "user",
        "created_at": datetime.utcnow()
    }

    mongo.db.users.insert_one(new_user)
    return jsonify({"message": "User added successfully"}), 201

# ➕ Add a new trainer
@admin_bp.route("/trainers", methods=["POST"])
def add_trainer():
    data = request.get_json()
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    bio = data.get("bio")
    experience = data.get("experience")
    skills_raw = data.get("skills", "")

    if not name or not email or not password or not bio or not experience:
        return jsonify({"error": "Missing required fields"}), 400

    # handle skills
    skills = []
    if isinstance(skills_raw, str):
        # comma separated, no levels
        skills = [{"skill": s.strip(), "level": "Beginner"} for s in skills_raw.split(",") if s.strip()]
    elif isinstance(skills_raw, list):
        for s in skills_raw:
            if isinstance(s, dict) and "skill" in s and "level" in s:
                skills.append({"skill": s["skill"], "level": s["level"]})
            elif isinstance(s, str):
                skills.append({"skill": s.strip(), "level": "Beginner"})

    existing = mongo.db.users.find_one({"email": email})
    if existing:
        return jsonify({"error": "Email already exists"}), 409

    try:
        hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
    except Exception as e:
        return jsonify({"error": f"Could not hash password: {str(e)}"}), 500

    user_doc = {
        "name": name,
        "email": email,
        "password": hashed_pw,
        "role": "user",
        "created_at": datetime.utcnow()
    }
    result = mongo.db.users.insert_one(user_doc)

    trainer_doc = {
        "user_id": result.inserted_id,
        "full_name": name,
        "bio": bio,
        "experience": experience,
        "skills": skills
    }
    mongo.db.trainer_profiles.insert_one(trainer_doc)

    return jsonify({"message": "Trainer added successfully"}), 201

# 🔄 Update trainer
@admin_bp.route("/trainers/<trainer_id>", methods=["PATCH"])
def update_trainer(trainer_id):
    data = request.get_json()
    bio = data.get("bio")
    experience = data.get("experience", "")
    skills_raw = data.get("skills", "")

    if not bio:
        return jsonify({"error": "Bio is required"}), 400

    skills = []
    if isinstance(skills_raw, str):
        skills = [{"skill": s.strip(), "level": "Beginner"} for s in skills_raw.split(",") if s.strip()]
    elif isinstance(skills_raw, list):
        for s in skills_raw:
            if isinstance(s, dict) and "skill" in s and "level" in s:
                skills.append({"skill": s["skill"], "level": s["level"]})
            elif isinstance(s, str):
                skills.append({"skill": s.strip(), "level": "Beginner"})

    trainer_oid = ObjectId(trainer_id)
    mongo.db.trainer_profiles.update_one(
        {"user_id": trainer_oid},
        {"$set": {
            "bio": bio,
            "experience": experience,
            "skills": skills
        }}
    )
    return jsonify({"message": "Trainer updated successfully"}), 200

# 🔄 Update user
@admin_bp.route("/users/<user_id>", methods=["PATCH"])
@jwt_required()
def update_user(user_id):
    try:
        user = mongo.db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            return jsonify({"error": "User not found"}), 404

        data = request.get_json()
        update_data = {}

        if "name" in data and data["name"]:
            update_data["name"] = data["name"]
        if "email" in data and data["email"]:
            update_data["email"] = data["email"]

        if update_data:
            mongo.db.users.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": update_data}
            )
            return jsonify({"message": "User updated successfully"})
        else:
            return jsonify({"message": "No fields to update"}), 400

    except Exception as e:
        print(e)
        return jsonify({"error": "Something went wrong"}), 500
