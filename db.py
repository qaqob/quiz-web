from app import app
from extension import db

with app.app_context():
    db.create_all()