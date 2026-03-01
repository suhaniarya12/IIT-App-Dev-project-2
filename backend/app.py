from flask import Flask
from config import Config
from extensions import db
from models import *

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    with app.app_context():
        db.create_all()
        create_admin()

    return app

def create_admin():
    if not User.query.filter_by(role="admin").first():
        admin = User(username="admin", password="admin123", role="admin")
        db.session.add(admin)
        db.session.commit()

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)