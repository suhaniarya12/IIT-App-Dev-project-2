from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date, timedelta
from extensions import db
from models import Doctor, Patient, Appointment, Treatment
from extensions import redis_client
import json

doctor_bp = Blueprint("doctor", __name__)


def doctor_required():
    user = get_jwt_identity()
    if user["role"] != "doctor":
        return False
    return True


@doctor_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def dashboard():

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    user = get_jwt_identity()

    cache_key = f"doctor_dashboard:{user['id']}"

    cached_data = redis_client.get(cache_key)

    if cached_data:
        print("FROM CACHE")
        return jsonify(json.loads(cached_data))

    doctor = Doctor.query.filter_by(user_id=user["id"]).first()

    today = date.today()
    next_week = today + timedelta(days=7)

    appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.date >= today,
        Appointment.date <= next_week
    ).all()

    result = []

    for a in appointments:
        result.append({
            "appointment_id": a.id,
            "patient_id": a.patient_id,
            "date": str(a.date),
            "time": str(a.time),
            "status": a.status
        })

    redis_client.setex(cache_key, 60, json.dumps(result))

    print("FROM DB")

    return jsonify(result)


@doctor_bp.route("/patients", methods=["GET"])
@jwt_required()
def patients():

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    user = get_jwt_identity()

    cache_key = f"doctor_patients:{user['id']}"

    cached_data = redis_client.get(cache_key)

    if cached_data:
        print("FROM CACHE")
        return jsonify(json.loads(cached_data))

    doctor = Doctor.query.filter_by(user_id=user["id"]).first()

    appointments = Appointment.query.filter_by(doctor_id=doctor.id).all()

    patients = []

    for a in appointments:
        patient = Patient.query.get(a.patient_id)
        patients.append({
            "patient_id": patient.id
        })

    redis_client.setex(cache_key, 60, json.dumps(patients))

    print("FROM DB")

    return jsonify(patients)


@doctor_bp.route("/update-appointment/<int:id>", methods=["PUT"])
@jwt_required()
def update_appointment(id):

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    data = request.json

    appointment = Appointment.query.get(id)

    if not appointment:
        return jsonify({"message": "Appointment not found"}), 404

    appointment.status = data.get("status")

    db.session.commit()

    return jsonify({"message": "Appointment updated"})


@doctor_bp.route("/add-treatment/<int:appointment_id>", methods=["POST"])
@jwt_required()
def add_treatment(appointment_id):

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    data = request.json

    treatment = Treatment(
        appointment_id=appointment_id,
        diagnosis=data.get("diagnosis"),
        prescription=data.get("prescription"),
        notes=data.get("notes")
    )

    db.session.add(treatment)
    db.session.commit()

    return jsonify({"message": "Treatment added"})


@doctor_bp.route("/update-availability", methods=["PUT"])
@jwt_required()
def update_availability():

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    user = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user["id"]).first()

    data = request.json

    doctor.availability = data.get("availability")

    db.session.commit()

    return jsonify({"message": "Availability updated"})


@doctor_bp.route("/patient-history/<int:patient_id>", methods=["GET"])
@jwt_required()
def patient_history(patient_id):

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    appointments = Appointment.query.filter_by(patient_id=patient_id).all()

    history = []

    for a in appointments:
        treatment = Treatment.query.filter_by(appointment_id=a.id).first()

        history.append({
            "appointment_id": a.id,
            "date": str(a.date),
            "status": a.status,
            "diagnosis": treatment.diagnosis if treatment else None,
            "prescription": treatment.prescription if treatment else None
        })

    return jsonify(history)