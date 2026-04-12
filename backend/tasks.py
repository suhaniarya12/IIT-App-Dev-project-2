import sys
import os
sys.path.append(os.getcwd())

from celery_app import celery
from datetime import date, datetime
from models import Appointment, Treatment, Patient, Doctor
import csv
import smtplib
import requests


def send_gchat_message(message):
    webhook_url = "https://chat.googleapis.com/v1/spaces/AAQAveFURvY/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=C8VYfSdFtKJfNqdH6hQ56Y_W_U_RUZlQxOM4nsWgSM8"
    payload = {"text": message}
    try:
        response = requests.post(webhook_url, json=payload)
        print("GChat response:", response.status_code)
    except Exception as e:
        print("GChat failed:", e)


def send_email(to_email, subject, body):
    try:
        from email.mime.text import MIMEText

        server = smtplib.SMTP("localhost", 1025)

        msg = MIMEText(body, "html") 
        msg["Subject"] = subject
        msg["From"] = "hospital@demo.com"
        msg["To"] = to_email

        server.sendmail(msg["From"], [msg["To"]], msg.as_string())
        server.quit()

        print("Email sent (HTML)")

    except Exception as e:
        print("Email failed:", e)

@celery.task
def daily_reminders():
    from app import app

    with app.app_context():
        today = date.today()
        print("TODAY:", today)

        appointments = Appointment.query.filter(
            Appointment.date == today,
            Appointment.status == "Scheduled"
        ).all()

        print("MATCHED APPOINTMENTS:", len(appointments))

        for a in appointments:
            print("PROCESSING APPOINTMENT:", a.id)

            patient = Patient.query.get(a.patient_id)

            if not patient or not patient.user:
                print("NO USER FOUND")
                continue

            msg = f"""
Hello {patient.user.username},

Reminder: You have an appointment today at {a.time}.

Regards,
Hospital Team
"""

            print(f"Sending reminder to {patient.user.username}")

            send_email("test@demo.com", "Appointment Reminder", msg)
            send_gchat_message(msg)


@celery.task
def monthly_reports():
    from app import app

    with app.app_context():
        now = datetime.now()
        month = now.month
        year = now.year

        doctors = Doctor.query.all()

        for doc in doctors:
            
            appointments = Appointment.query.filter(
                Appointment.doctor_id == doc.id,
                Appointment.date.month == month,
                Appointment.date.year == year
            ).all()

            html_content = f"<h1>Monthly Report - Dr. {doc.user.username}</h1>"

            count = 0
            for a in appointments:
                if a.date.month == month and a.date.year == year:
                    html_content += f"<p>{a.date} - {a.status}</p>"
                    count += 1

            html_content += f"<h3>Total: {count}</h3>"

            print(f"Monthly report generated for {doc.user.username}")

            send_email("test@demo.com", "Monthly Report", html_content)

@celery.task
def export_patient_history(patient_id):

    from app import app

    with app.app_context():

        from models import Patient, Appointment, Treatment, Doctor
        import csv

        patient = Patient.query.get(patient_id)

        filename = f"patient_{patient_id}_history.csv"

        appointments = Appointment.query.filter_by(patient_id=patient_id).all()

        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)

            writer.writerow([
                "User ID",
                "Username",
                "Doctor",
                "Appointment Date",
                "Diagnosis",
                "Prescription"
            ])

            for a in appointments:
                treatment = Treatment.query.filter_by(appointment_id=a.id).first()
                doctor = Doctor.query.get(a.doctor_id)

                writer.writerow([
                    patient.user_id,
                    patient.user.username,
                    doctor.user.username if doctor else "",
                    a.date,
                    treatment.diagnosis if treatment else "",
                    treatment.prescription if treatment else ""
                ])

        print("CSV GENERATED:", filename)

        send_email(
            "test@demo.com",
            "CSV Ready",
            f"Your export is ready: {filename}"
        )

        send_gchat_message(f"CSV ready for {patient.user.username}")

        return filename