from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from datetime import date, timedelta
from extensions import db
from models import User,Doctor, Patient, Appointment, Treatment
from extensions import redis_client
import json
from datetime import datetime, timedelta

doctor_bp = Blueprint("doctor", __name__)

def generate_realtime_availability(doctor, offset=0):

    start_date = datetime.now().date() + timedelta(days=offset * 7)

    time_slots = ["08:00-12:00", "16:00-21:00"]

    saved = json.loads(doctor.availability or "[]")
    availability_map = {entry["date"]: entry["slots"] for entry in saved}

    result = []

    for i in range(7):
        date_obj = start_date + timedelta(days=i)
        date_str = date_obj.strftime("%Y-%m-%d")

        result.append({
            "date": date_str,
            "slot1": time_slots[0],
            "slot1_available": time_slots[0] in availability_map.get(date_str, []),
            "slot2": time_slots[1],
            "slot2_available": time_slots[1] in availability_map.get(date_str, []),
        })

    return result


def doctor_required():
    claims = get_jwt()
    user = User.query.get(claims["sub"])

    if user.is_blacklisted:
        return False

    return claims.get("role") == "doctor"

@doctor_bp.route("/availability", methods=["GET"])
@jwt_required()
def get_availability():

    doctor_id = request.args.get("doctor_id")

    if doctor_id:
            doctor = Doctor.query.get(int(doctor_id))
    else:
            claims = get_jwt()
            user_id = int(claims["sub"])
            doctor = Doctor.query.filter_by(user_id=user_id).first()

    if not doctor:
            return jsonify({"message": "Doctor not found"}), 404

    week = int(request.args.get("week", 0))

    data = generate_realtime_availability(doctor, week)

    return jsonify(data)

@doctor_bp.route("/test-monthly")
def test_monthly():
    from tasks import monthly_reports
    monthly_reports.delay()
    return {"message": "Triggered"}
 


@doctor_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def dashboard():

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    claims = get_jwt()
    user_id = int(claims["sub"])

    cache_key = f"doctor_dashboard:{user_id}"


    cached_data = redis_client.get(cache_key)

    if cached_data:
        print("FROM CACHE")
        return jsonify(json.loads(cached_data))

    doctor = Doctor.query.filter_by(user_id=user_id).first()

    today = date.today()
    next_week = today + timedelta(days=7)

    appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.date >= today,
        Appointment.date <= next_week
    ).all()

    result = []

    for a in appointments:

        treatment = Treatment.query.filter_by(appointment_id=a.id)\
            .order_by(Treatment.id.desc())\
            .first()

        result.append({
            "appointment_id": a.id,
            "patient_name": a.patient.full_name if a.patient else "Unknown",
            "date": str(a.date),
            "time": str(a.time),
            "status": a.status,
            "diagnosis": treatment.diagnosis if treatment else "",
            "prescription": treatment.prescription if treatment else "",
            "notes": treatment.notes if treatment else ""
        })
    

    redis_client.setex(cache_key, 60, json.dumps(result))

    print("FROM DB")

    return jsonify(result)

@doctor_bp.route("/patients", methods=["GET"])
@jwt_required()
def patients():

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    claims = get_jwt()
    user_id = int(claims["sub"])

    cache_key = f"doctor_patients:{user_id}"
    doctor = Doctor.query.filter_by(user_id=user_id).first()

    cached_data = redis_client.get(cache_key)
    if cached_data:
        print("FROM CACHE")
        return jsonify(json.loads(cached_data))

    appointments = Appointment.query.filter_by(doctor_id=doctor.id).all()

    unique_patients = {}

    for a in appointments:
        patient = a.patient

        if patient and patient.id not in unique_patients:
            unique_patients[patient.id] = {
                "patient_id": patient.id,
                "name": patient.full_name 
            }

    patients = list(unique_patients.values())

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

    user_id = get_jwt_identity()
    redis_client.delete(f"doctor_dashboard:{user_id}")

    return jsonify({"message": "Appointment updated"})

@doctor_bp.route("/add-treatment/<int:appointment_id>", methods=["POST"])
@jwt_required()
def add_treatment(appointment_id):

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    data = request.json

    treatment = Treatment.query.filter_by(appointment_id=appointment_id).first()

    if treatment:
        treatment.diagnosis = data.get("diagnosis")
        treatment.prescription = data.get("prescription")
        treatment.notes = data.get("notes")
    else:
        treatment = Treatment(
            appointment_id=appointment_id,
            diagnosis=data.get("diagnosis"),
            prescription=data.get("prescription"),
            notes=data.get("notes")
        )
        db.session.add(treatment)

    db.session.commit()

    user_id = get_jwt_identity()
    redis_client.delete(f"doctor_dashboard:{user_id}")

    return jsonify({"message": "Treatment saved"})




@doctor_bp.route("/update-availability", methods=["POST"])
@jwt_required()
def update_availability():

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    claims = get_jwt()
    user_id = int(claims["sub"])

    doctor = Doctor.query.filter_by(user_id=user_id).first()

    data = request.json

    selected_date = data.get("date")
    selected_slot = data.get("slot")
    action = data.get("action")

    saved = json.loads(doctor.availability or "[]")
    availability_map = {entry["date"]: entry["slots"] for entry in saved}

    if selected_date not in availability_map:
        availability_map[selected_date] = []

    if action == "add":
        if selected_slot not in availability_map[selected_date]:
            availability_map[selected_date].append(selected_slot)

    elif action == "remove":
        if selected_slot in availability_map[selected_date]:
            availability_map[selected_date].remove(selected_slot)

    doctor.availability = json.dumps([
        {"date": d, "slots": s} for d, s in availability_map.items()
    ])

    db.session.commit()

    return jsonify({"message": "Availability updated"})

@doctor_bp.route("/patient-history/<int:patient_id>", methods=["GET"])
@jwt_required()
def patient_history(patient_id):

    if not doctor_required():
        return jsonify({"message": "Access denied"}), 403

    user_id = int(get_jwt_identity())
    doctor = Doctor.query.filter_by(user_id=user_id).first()

    if not doctor:
        return jsonify({"message": "Doctor not found"}), 404

    appointments = Appointment.query.filter_by(
        patient_id=patient_id,
        doctor_id=doctor.id
    ).all()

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

@doctor_bp.route("/booked-slots", methods=["GET"])
@jwt_required()
def get_booked_slots():

    doctor_id = request.args.get("doctor_id")
    date = request.args.get("date")

    appointments = Appointment.query.filter_by(
        doctor_id=doctor_id,
        date=date
    ).filter(
        Appointment.status != "Cancelled"
    ).all()

    return jsonify([
        str(a.time) for a in appointments
    ])