from celery import shared_task
from datetime import date
from models import Appointment, Treatment
import csv
import smtplib
from weasyprint import HTML
import os


def send_email(to_email, subject, body):
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login("your_email@gmail.com", "your_app_password")  # replace

        message = f"Subject: {subject}\n\n{body}"
        server.sendmail("your_email@gmail.com", to_email, message)

        server.quit()
        print("Email sent successfully")

    except Exception as e:
        print("Email failed:", e)


@shared_task
def daily_reminders():

    from app import app

    with app.app_context():

        today = date.today()

        appointments = Appointment.query.filter_by(date=today).all()

        for a in appointments:
            msg = f"Reminder: Patient {a.patient_id} has appointment at {a.time}"
            print(msg)

            send_email("test@example.com", "Appointment Reminder", msg)


@shared_task
def monthly_reports():

    from app import app

    with app.app_context():

        appointments = Appointment.query.all()

        report = {}

        for a in appointments:
            report[a.doctor_id] = report.get(a.doctor_id, 0) + 1

        # Create HTML content
        html_content = "<h1>Monthly Report</h1>"

        for doctor, count in report.items():
            html_content += f"<p>Doctor {doctor}: {count} appointments</p>"

        base_dir = os.path.dirname(os.path.abspath(__file__))
        filename = os.path.join(base_dir, "monthly_report.pdf")

        HTML(string=html_content).write_pdf(filename)

        print("PDF GENERATED AT:", filename)

        return filename

@shared_task
def export_patient_history(patient_id):

    from app import app  

    with app.app_context():

        print("TASK STARTED")

        base_dir = os.path.dirname(os.path.abspath(__file__))
        filename = os.path.join(base_dir, f"patient_{patient_id}_history.csv")

        appointments = Appointment.query.filter_by(patient_id=patient_id).all()

        print("Appointments:", appointments)

        with open(filename, "w", newline="") as f:

            writer = csv.writer(f)

            writer.writerow(["AppointmentID", "Date", "Status", "Diagnosis", "Prescription"])

            if not appointments:
                writer.writerow(["NO DATA FOUND"])

            for a in appointments:

                treatment = Treatment.query.filter_by(appointment_id=a.id).first()

                writer.writerow([
                    a.id,
                    a.date,
                    a.status,
                    treatment.diagnosis if treatment else "",
                    treatment.prescription if treatment else ""
                ])

        print("CSV GENERATED AT:", filename)

        return filename