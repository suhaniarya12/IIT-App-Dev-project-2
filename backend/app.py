from flask import Flask
from config import Config
from extensions import db, jwt, bcrypt
from models import *
from flask import render_template

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    jwt.init_app(app)
    bcrypt.init_app(app)

    with app.app_context():
        db.create_all()
        create_admin()
    
    @app.route("/")
    def home():
        return render_template("index.html")


    from routes.auth_routes import auth_bp
    app.register_blueprint(auth_bp, url_prefix="/auth")

    from routes.admin_routes import admin_bp
    app.register_blueprint(admin_bp, url_prefix="/admin")

    from routes.doctor_routes import doctor_bp
    app.register_blueprint(doctor_bp, url_prefix="/doctor")

    from routes.patient_routes import patient_bp
    app.register_blueprint(patient_bp, url_prefix="/patient")

    return app

def create_admin():
    if not User.query.filter_by(role="admin").first():
        password = bcrypt.generate_password_hash("admin123").decode("utf-8")
        admin = User(username="admin", password=password, role="admin")
        db.session.add(admin)
        db.session.commit()


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)