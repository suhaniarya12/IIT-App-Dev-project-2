from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from extensions import db
from models import User, Doctor, Patient, Appointment, Treatment, Department
from extensions import bcrypt
from extensions import redis_client
import json



admin_bp = Blueprint("admin", __name__)


def admin_required():
    claims = get_jwt()
    return claims.get("role") == "admin"



@admin_bp.route("/dashboard")
@jwt_required()
def dashboard():

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    cache_key = "admin_dashboard"

    cached = redis_client.get(cache_key)
    if cached:
        return jsonify(json.loads(cached))

    doctors = Doctor.query.count()
    patients = Patient.query.count()
    appointments = Appointment.query.count()

    result = {
        "doctors": doctors,
        "patients": patients,
        "appointments": appointments
    }

    redis_client.setex(cache_key, 60, json.dumps(result))

    return jsonify(result)


@admin_bp.route("/doctors", methods=["GET"])
@jwt_required()
def get_doctors():

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    doctors = Doctor.query.join(User).join(Department, isouter=True).all()

    return jsonify([
        {
            "id": d.id,
            "user_id": d.user_id,
            "name": d.user.username,
            "specialization": d.specialization,
            "department": d.department.name if d.department else None,
             "is_blacklisted": d.user.is_blacklisted
        }
        for d in doctors
    ])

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

    print("USERNAME:", username)
    print("PASSWORD:", password)

    if not username or not password:
        return jsonify({"message": "Username and password required"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"message": "Username already exists"}), 400

    hashed = bcrypt.generate_password_hash(password).decode("utf-8")

    user = User(username=username, password=hashed, role="doctor")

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

@admin_bp.route("/delete-doctor/<int:id>", methods=["DELETE"])
@jwt_required()
def delete_doctor(id):

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    doctor = Doctor.query.get(id)

    if not doctor:
        return jsonify({"message": "Doctor not found"}), 404

    user = User.query.get(doctor.user_id)

    appointments = Appointment.query.filter_by(doctor_id=id).all()

    for a in appointments:
        Treatment.query.filter_by(appointment_id=a.id).delete()

    Appointment.query.filter_by(doctor_id=id).delete()

    db.session.delete(doctor)

    if user:
        db.session.delete(user)

    db.session.commit()

    return jsonify({"message": "Doctor deleted"})

@admin_bp.route("/delete-patient/<int:id>", methods=["DELETE"])
@jwt_required()
def delete_patient(id):

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    patient = Patient.query.get(id)

    if not patient:
        return jsonify({"message": "Patient not found"}), 404

    user = User.query.get(patient.user_id)

    appointments = Appointment.query.filter_by(patient_id=id).all()

    for a in appointments:
        Treatment.query.filter_by(appointment_id=a.id).delete()

    Appointment.query.filter_by(patient_id=id).delete()

    db.session.delete(patient)

    if user:
        db.session.delete(user)

    db.session.commit()

    return jsonify({"message": "Patient deleted"})


@admin_bp.route("/update-doctor/<int:id>", methods=["PUT"])
@jwt_required()
def update_doctor(id):

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    data = request.json

    doctor = Doctor.query.get(id)

    if not doctor:
        return jsonify({"message": "Doctor not found"}), 404

    user = User.query.get(doctor.user_id)

    user.username = data.get("name", user.username)
    doctor.specialization = data.get("specialization", doctor.specialization)

    db.session.commit()

    return jsonify({"message": "Doctor updated"})


@admin_bp.route("/update-patient/<int:id>", methods=["PUT"])
@jwt_required()
def update_patient(id):

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    data = request.json

    patient = Patient.query.get(id)

    if not patient:
        return jsonify({"message": "Patient not found"}), 404

    patient.full_name = data.get("name", patient.full_name)
    patient.phone = data.get("phone", patient.phone)

    db.session.commit()

    return jsonify({"message": "Patient updated"})

@admin_bp.route("/search-appointments", methods=["GET"])
@jwt_required()
def search_appointments():

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    query = request.args.get("q", "")

    appointments = Appointment.query.join(Doctor).join(Patient).join(User, Doctor.user).all()

    result = []

    for a in appointments:
        doctor_name = a.doctor.user.username
        patient_name = a.patient.user.username

        if query.lower() in doctor_name.lower() or query.lower() in patient_name.lower():
            result.append({
                "appointment_id": a.id,
                "doctor_name": doctor_name,
                "patient_name": patient_name,
                "date": str(a.date),
                "time": str(a.time),
                "status": a.status
            })

    return jsonify(result)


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
            "specialization": d.specialization,
            "department": d.department.name if d.department else None,
            "is_blacklisted": d.user.is_blacklisted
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
            "user_id": p.user_id, 
            "name": p.user.username,
            "is_blacklisted": p.user.is_blacklisted 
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
        doctor = Doctor.query.get(a.doctor_id)
        patient = Patient.query.get(a.patient_id)

        result.append({
            "appointment_id": a.id,
            "doctor_name": doctor.user.username if doctor else "",
            "patient_name": patient.full_name if patient else "",
            "date": str(a.date),
            "time": str(a.time),
            "status": a.status
        })

    return jsonify(result)

@admin_bp.route("/appointments-filter", methods=["GET"])
@jwt_required()
def appointments_filter():

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    from datetime import date
    filter_type = request.args.get("type")

    if filter_type == "past":
        appointments = Appointment.query.filter(Appointment.date < date.today()).all()
    else:
        appointments = Appointment.query.filter(Appointment.date >= date.today()).all()

    result = []

    for a in appointments:
        doctor = Doctor.query.get(a.doctor_id)
        patient = Patient.query.get(a.patient_id)

        result.append({
            "appointment_id": a.id,
            "doctor_name": doctor.user.username if doctor else "",
            "patient_name": patient.full_name if patient else "",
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

@admin_bp.route("/unblacklist-user/<int:id>", methods=["PUT"])
@jwt_required()
def unblacklist_user(id):

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    user = User.query.get(id)

    if not user:
        return jsonify({"message": "User not found"}), 404

    user.is_blacklisted = False

    db.session.commit()

    return jsonify({"message": "User unblacklisted"})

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

@admin_bp.route("/departments", methods=["POST"])
@jwt_required()
def add_department():

    if not admin_required():
        return jsonify({"message": "Access denied"}), 403

    data = request.json

    dept = Department(name=data.get("name"))

    db.session.add(dept)
    db.session.commit()

    return jsonify({"message": "Department added"})

@admin_bp.route("/departments", methods=["GET"])
@jwt_required()
def get_departments():

    departments = Department.query.all()

    return jsonify([
        {"id": d.id, "name": d.name}
        for d in departments
    ])

