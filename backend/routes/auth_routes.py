from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from extensions import db, bcrypt
from models import User, Patient
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from datetime import datetime

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.json

    username = data.get("username")
    password = data.get("password")

    if User.query.filter_by(username=username).first():
        return jsonify({"message": "User already exists"}), 400

    hashed = bcrypt.generate_password_hash(password).decode("utf-8")

    user = User(username=username, password=hashed, role="patient")

    db.session.add(user)
    db.session.commit()

    patient = Patient(
    user_id=user.id,
    full_name=data.get("full_name"),
    gender=data.get("gender"),
    phone=data.get("phone"),
    dob=datetime.strptime(data.get("dob"), "%Y-%m-%d") if data.get("dob") else None
)

    db.session.add(patient)
    db.session.commit()

    return jsonify({"message": "Patient registered successfully"})


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json

    username = data.get("username")
    password = data.get("password")

    user = User.query.filter_by(username=username).first()

    if not user:
        return jsonify({"message": "Invalid username"}), 401

    if not bcrypt.check_password_hash(user.password, password):
        return jsonify({"message": "Invalid password"}), 401
    
    if user.is_blacklisted:
        return jsonify({"message": "You are blocked"}), 403

    token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role}
        )
    return jsonify({
        "access_token": token,
        "role": user.role
    })

@auth_bp.route("/admin/dashboard", methods=["GET"])
@jwt_required()
def admin_dashboard():

    claims = get_jwt()

    if claims.get("role") != "admin":
        return jsonify({"message": "Access denied"}), 403

    return jsonify({"message": "Welcome Admin"})

@auth_bp.route("/doctor/dashboard", methods=["GET"])
@jwt_required()
def doctor_dashboard():

    claims = get_jwt()

    if claims.get("role") != "doctor":
        return jsonify({"message": "Access denied"}), 403

    return jsonify({"message": "Welcome Doctor"})

@auth_bp.route("/patient/dashboard", methods=["GET"])
@jwt_required()
def patient_dashboard():

    claims = get_jwt()

    if claims.get("role") != "patient":
        return jsonify({"message": "Access denied"}), 403

    return jsonify({"message": "Welcome Patient"})