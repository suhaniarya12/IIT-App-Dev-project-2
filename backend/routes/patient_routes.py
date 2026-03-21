from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date
from extensions import db
from models import User, Doctor, Patient, Appointment, Treatment

patient_bp = Blueprint("patient", __name__)


def patient_required():
    user = get_jwt_identity()
    if user["role"] != "patient":
        return False
    return True


@patient_bp.route("/update-profile", methods=["PUT"])
@jwt_required()
def update_profile():

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    user = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user["id"]).first()

    data = request.json

    patient.phone = data.get("phone")

    db.session.commit()

    return jsonify({"message": "Profile updated"})


@patient_bp.route("/search-doctors", methods=["GET"])
@jwt_required()
def search_doctors():

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    name = request.args.get("name")
    specialization = request.args.get("specialization")

    query = Doctor.query.join(User)

    if name:
        query = query.filter(User.username.contains(name))

    if specialization:
        query = query.filter(Doctor.specialization.contains(specialization))

    doctors = query.all()

    result = []

    for d in doctors:
        result.append({
            "doctor_id": d.id,
            "name": d.user.username,
            "specialization": d.specialization
        })

    return jsonify(result)


@patient_bp.route("/book-appointment", methods=["POST"])
@jwt_required()
def book_appointment():

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    user = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user["id"]).first()

    data = request.json

    doctor_id = data.get("doctor_id")
    date_value = data.get("date")
    time_value = data.get("time")

    existing = Appointment.query.filter_by(
        doctor_id=doctor_id,
        date=date_value,
        time=time_value
    ).filter(
        Appointment.status != "Cancelled"
    ).first()

    if existing:
        return jsonify({"message": "Slot already booked"}), 400

    appointment = Appointment(
        doctor_id=doctor_id,
        patient_id=patient.id,
        date=date_value,
        time=time_value,
        status="Booked"
    )

    db.session.add(appointment)
    db.session.commit()

    return jsonify({"message": "Appointment booked"})


@patient_bp.route("/cancel-appointment/<int:id>", methods=["PUT"])
@jwt_required()
def cancel_appointment(id):

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    appointment = Appointment.query.get(id)

    if not appointment:
        return jsonify({"message": "Appointment not found"}), 404

    appointment.status = "Cancelled"

    db.session.commit()

    return jsonify({"message": "Appointment cancelled"})


@patient_bp.route("/reschedule-appointment/<int:id>", methods=["PUT"])
@jwt_required()
def reschedule_appointment(id):

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    data = request.json

    appointment = Appointment.query.get(id)

    if not appointment:
        return jsonify({"message": "Appointment not found"}), 404

    appointment.date = data.get("date")
    appointment.time = data.get("time")

    db.session.commit()

    return jsonify({"message": "Appointment rescheduled"})


@patient_bp.route("/appointments/upcoming", methods=["GET"])
@jwt_required()
def upcoming_appointments():

    if not patient_required():
        return jsonify({"message": "Access denied"}), 403

    user = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user["id"]).first()

    today = date.today()

    appointments = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.date >= today
    ).all()

    result = []

    for a in appointments:
        result.append({
            "appointment_id": a.id,
            "doctor_id": a.doctor_id,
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

    user = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user["id"]).first()

    today = date.today()

    appointments = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.date < today
    ).all()

    history = []

    for a in appointments:

        treatment = Treatment.query.filter_by(appointment_id=a.id).first()

        history.append({
            "appointment_id": a.id,
            "doctor_id": a.doctor_id,
            "date": str(a.date),
            "status": a.status,
            "diagnosis": treatment.diagnosis if treatment else None,
            "prescription": treatment.prescription if treatment else None
        })

    return jsonify(history)


@patient_bp.route("/export-history", methods=["POST"])
@jwt_required()
def export_history():

    from tasks import export_patient_history

    user = get_jwt_identity()

    patient = Patient.query.filter_by(user_id=user["id"]).first()

    job = export_patient_history.delay(patient.id)

    return jsonify({
        "message": "Export started",
        "task_id": job.id
    })