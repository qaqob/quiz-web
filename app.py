from flask import Flask, request, jsonify, render_template, redirect, url_for
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
import random

from extension import db, jwt, bcrypt
from models import User, Result

app = Flask(__name__)

# config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quiz.db'
app.config['JWT_SECRET_KEY'] = 'super-secret-key'

# init
db.init_app(app)
jwt.init_app(app)
bcrypt.init_app(app)

# Register
@app.route('/register', methods=['POST'])
def register():
    data = request.json
    hashed = bcrypt.generate_password_hash(data['password']).decode('utf-8')

    user = User(username=data['username'], password=hashed)
    db.session.add(user)
    db.session.commit()

    return jsonify({"msg": "created"})

# Login
@app.route('/login', methods=['POST'])
def login():
    data = request.json

    user = User.query.filter_by(username=data['username']).first()

    if user and bcrypt.check_password_hash(user.password, data['password']):
        token = create_access_token(identity=user.id)
        return jsonify(access_token=token)

    return jsonify({"msg": "error"}), 401

# Home
@app.route("/")
def home():
    return redirect(url_for("login_page"))

# Quiz
@app.route('/quiz', methods=['GET'])
@jwt_required()
def quiz():
    user_id = get_jwt_identity()

    questions = []
    for _ in range(5):
        a = random.randint(1, 10)
        b = random.randint(1, 10)

        questions.append({"question": f"{a} + {b}"})

    return jsonify({"user": user_id, "quiz": questions})

# Pages
@app.route("/login_page")
def login_page():
    return render_template("login.html")

@app.route("/quiz_page")
def quiz_page():
    return render_template("quiz.html")

@app.route("/result_page")
def result_page():
    return render_template("result.html")

# Submit
@app.route('/submit_quiz', methods=['POST'])
@jwt_required()
def submit_quiz():
    user_id = get_jwt_identity()

    score = 80

    result = Result(user_id=user_id, score=score)
    db.session.add(result)
    db.session.commit()

    return jsonify({"score": score})

if __name__ == "__main__":
    app.run(debug=True)