from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from extensions import db, bcrypt
from models import User, Patient
from flask_jwt_extended import jwt_required, get_jwt_identity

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

    patient = Patient(user_id=user.id)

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

    token = create_access_token(identity={"id": user.id, "role": user.role})

    return jsonify({
        "token": token,
        "role": user.role
    })

@auth_bp.route("/admin/dashboard", methods=["GET"])
@jwt_required()
def admin_dashboard():

    user = get_jwt_identity()

    if user["role"] != "admin":
        return jsonify({"message": "Access denied"}), 403

    return jsonify({"message": "Welcome Admin"})

@auth_bp.route("/doctor/dashboard", methods=["GET"])
@jwt_required()
def doctor_dashboard():

    user = get_jwt_identity()

    if user["role"] != "doctor":
        return jsonify({"message": "Access denied"}), 403

    return jsonify({"message": "Welcome Doctor"})

@auth_bp.route("/patient/dashboard", methods=["GET"])
@jwt_required()
def patient_dashboard():

    user = get_jwt_identity()

    if user["role"] != "patient":
        return jsonify({"message": "Access denied"}), 403

    return jsonify({"message": "Welcome Patient"})