from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from datetime import date, datetime
from extensions import db, redis_client
from models import User, Doctor, Patient, Appointment, Treatment, Department
import json
from tasks import daily_reminders
from flask import send_file


patient_bp = Blueprint("patient", __name__)


def patient_required():
    claims = get_jwt()
    user = User.query.get(claims["sub"])

    if user.is_blacklisted:
        return False

    return claims.get("role") == "patient"


def get_current_patient():
    claims = get_jwt()
    user_id = int(claims["sub"])
    return Patient.query.filter_by(user_id=user_id).first()

@patient_bp.route("/export-history", methods=["POST"])
@jwt_required()
def export_history():

    from tasks import export_patient_history

    user_id = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user_id).first()

    if not patient:
        return {"error": "Patient not found"}, 404

    export_patient_history.delay(patient.id)

    return {"message": "Export started. You will be notified when ready."}

@patient_bp.route("/test-reminder")
def test_reminder():
    print("ROUTE HIT")
    daily_reminders.delay()
    return {"message": "Triggered"}


@patient_bp.route("/departments", methods=["GET"])
@jwt_required()
def get_departments():

    cache_key = "departments"

    cached = redis_client.get(cache_key)
    if cached:
        return jsonify(json.loads(cached))

    departments = Department.query.all()

    result = [{"id": d.id, "name": d.name} for d in departments]

    redis_client.setex(cache_key, 300, json.dumps(result))  # 5 min cache

    return jsonify(result)


@patient_bp.route("/update-profile", methods=["PUT"])
@jwt_required()
def update_profile():

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    patient = get_current_patient()
    data = request.json

    patient.phone = data.get("phone")

    db.session.commit()

    return jsonify({"message": "Profile updated"})


@patient_bp.route("/search-doctors", methods=["GET"])
@jwt_required()
def search_doctors():

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    name = request.args.get("name", "")
    specialization = request.args.get("specialization", "")
    department = request.args.get("department", "")

    query = Doctor.query.join(User).join(Department)\
        .filter(User.is_blacklisted == False)
    if name:
        query = query.filter(User.username.contains(name))

    if specialization:
        query = query.filter(Doctor.specialization.contains(specialization))

    if department:
        query = query.filter(Department.name == department)  

    doctors = query.all()

    result = []

    for d in doctors:
        result.append({
            "doctor_id": d.id,
            "name": d.user.username,
            "specialization": d.specialization,
            "department": d.department.name if d.department else None
        })

    return jsonify(result)


@patient_bp.route("/book-appointment", methods=["POST"])
@jwt_required()
def book_appointment():

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    patient = get_current_patient()
    data = request.json

    doctor_id = data.get("doctor_id")

    date_value = datetime.strptime(data.get("date"), "%Y-%m-%d").date()
    time_value = datetime.strptime(data.get("time"), "%H:%M").time()

    existing = Appointment.query.filter_by(
        doctor_id=doctor_id,
        date=date_value,
        time=time_value
    ).filter(Appointment.status != "Cancelled").first()

    if existing:
        return jsonify({"message": "Slot already booked"}), 400

    appointment = Appointment(
        doctor_id=doctor_id,
        patient_id=patient.id,
        date=date_value,
        time=time_value,
        status="Scheduled"
    )

    db.session.add(appointment)
    db.session.commit()

    return jsonify({"message": "Appointment booked"})


@patient_bp.route("/cancel-appointment/<int:id>", methods=["PUT"])
@jwt_required()
def cancel_appointment(id):

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    patient = get_current_patient()
    appointment = Appointment.query.get(id)

    if not appointment:
        return jsonify({"message": "Appointment not found"}), 404

    if appointment.patient_id != patient.id:
        return jsonify({"message": "Unauthorized"}), 403

    appointment.status = "Cancelled"

    db.session.commit()

    return jsonify({"message": "Appointment cancelled"})


@patient_bp.route("/reschedule-appointment/<int:id>", methods=["PUT"])
@jwt_required()
def reschedule_appointment(id):

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    patient = get_current_patient()
    appointment = Appointment.query.get(id)

    if not appointment:
        return jsonify({"message": "Appointment not found"}), 404

    if appointment.patient_id != patient.id:
        return jsonify({"message": "Unauthorized"}), 403

    data = request.json

    appointment.date = datetime.strptime(data.get("date"), "%Y-%m-%d").date()
    appointment.time = datetime.strptime(data.get("time"), "%H:%M").time()

    db.session.commit()

    return jsonify({"message": "Appointment rescheduled"})


@patient_bp.route("/appointments/upcoming", methods=["GET"])
@jwt_required()
def upcoming_appointments():

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    patient = get_current_patient()
    today = date.today()

    appointments = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.date >= today,
        Appointment.status != "Cancelled" 
    ).all()

    result = []

    for a in appointments:
        doctor = Doctor.query.get(a.doctor_id)

        result.append({
            "appointment_id": a.id,
            "doctor_name": doctor.user.username,
            "date": str(a.date),
            "time": str(a.time),
            "status": a.status
        })

    return jsonify(result)


@patient_bp.route("/appointments/history", methods=["GET"])
@jwt_required()
def appointment_history():

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    patient = get_current_patient()
    today = date.today()

    appointments = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.status == "Completed"
    ).all()

    history = []

    for a in appointments:
        doctor = Doctor.query.get(a.doctor_id)
        treatment = Treatment.query.filter_by(appointment_id=a.id).first()

        history.append({
            "appointment_id": a.id,
            "doctor_name": doctor.user.username,
            "date": str(a.date),
            "status": a.status,
            "diagnosis": treatment.diagnosis if treatment else None,
            "prescription": treatment.prescription if treatment else None
        })

    return jsonify(history)


