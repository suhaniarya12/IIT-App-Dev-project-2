from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import User, Doctor, Patient, Appointment, Department

admin_bp = Blueprint("admin", __name__)


def admin_required():
    user = get_jwt_identity()
    if user["role"] != "admin":
        return False
    return True


@admin_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def dashboard():

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    total_doctors = Doctor.query.count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()

    return jsonify({
        "doctors": total_doctors,
        "patients": total_patients,
        "appointments": total_appointments
    })


@admin_bp.route("/add-doctor", methods=["POST"])
@jwt_required()
def add_doctor():

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    data = request.json

    username = data.get("username")
    password = data.get("password")
    specialization = data.get("specialization")
    department_id = data.get("department_id")

    user = User(username=username, password=password, role="doctor")

    db.session.add(user)
    db.session.commit()

    doctor = Doctor(
        user_id=user.id,
        specialization=specialization,
        department_id=department_id
    )

    db.session.add(doctor)
    db.session.commit()

    return jsonify({"message": "Doctor added"})


@admin_bp.route("/update-doctor/<int:id>", methods=["PUT"])
@jwt_required()
def update_doctor(id):

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    data = request.json

    doctor = Doctor.query.get(id)

    if not doctor:
        return jsonify({"message": "Doctor not found"}), 404

    doctor.specialization = data.get("specialization")

    db.session.commit()

    return jsonify({"message": "Doctor updated"})


@admin_bp.route("/search-doctors", methods=["GET"])
@jwt_required()
def search_doctors():

    if not admin_required():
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


@admin_bp.route("/search-patients", methods=["GET"])
@jwt_required()
def search_patients():

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    name = request.args.get("name")

    query = Patient.query.join(User)

    if name:
        query = query.filter(User.username.contains(name))

    patients = query.all()

    result = []

    for p in patients:
        result.append({
            "patient_id": p.id,
            "name": p.user.username
        })

    return jsonify(result)


@admin_bp.route("/appointments", methods=["GET"])
@jwt_required()
def appointments():

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    appointments = Appointment.query.all()

    result = []

    for a in appointments:
        result.append({
            "appointment_id": a.id,
            "doctor_id": a.doctor_id,
            "patient_id": a.patient_id,
            "date": str(a.date),
            "time": str(a.time),
            "status": a.status
        })

    return jsonify(result)


@admin_bp.route("/blacklist-user/<int:id>", methods=["PUT"])
@jwt_required()
def blacklist_user(id):

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    user = User.query.get(id)

    if not user:
        return jsonify({"message": "User not found"}), 404

    user.is_blacklisted = True

    db.session.commit()

    return jsonify({"message": "User blacklisted"})

@admin_bp.route("/patient-history/<int:patient_id>", methods=["GET"])
@jwt_required()
def admin_patient_history(patient_id):

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    appointments = Appointment.query.filter_by(patient_id=patient_id).all()

    history = []

    for a in appointments:

        treatment = Treatment.query.filter_by(appointment_id=a.id).first()

        history.append({
            "appointment_id": a.id,
            "doctor_id": a.doctor_id,
            "date": str(a.date),
            "time": str(a.time),
            "status": a.status,
            "diagnosis": treatment.diagnosis if treatment else None,
            "prescription": treatment.prescription if treatment else None
        })

    return jsonify(history)