from flask import Flask, request, jsonify, render_template, redirect, url_for, session
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from sqlalchemy import func
import random

from extension import db, jwt, bcrypt
from models import User, Result

app = Flask(__name__)

# config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quiz.db'
app.config['JWT_SECRET_KEY'] = 'super-secret-key'
app.config['SECRET_KEY'] = 'session-secret-key'

# In-memory storage for quiz answers to avoid cookie issues
QUIZ_SESSIONS = {}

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
        token = create_access_token(identity=str(user.id))
        return jsonify(access_token=token)

    return jsonify({"msg": "error"}), 401

# Home
@app.route("/")
def home():
    return render_template("index.html")

# Quiz — generate questions and store answers in session
@app.route('/quiz', methods=['GET'])
@jwt_required()
def quiz():
    user_id = int(get_jwt_identity())

    questions = []
    answers = []
    for _ in range(5):
        a = random.randint(1, 10)
        b = random.randint(1, 10)

        questions.append({"question": f"{a} + {b}"})
        answers.append(a + b)

    # Store correct answers in server memory keyed by user
    QUIZ_SESSIONS[user_id] = answers

    response = jsonify({"user": user_id, "quiz": questions})
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return response

# Pages
@app.route("/login_page")
def login_page():
    return render_template("login.html")

@app.route("/register_page")
def register_page():
    return render_template("register.html")

@app.route("/quiz_page")
def quiz_page():
    return render_template("quiz.html")

@app.route("/result_page")
def result_page():
    return render_template("resullt.html")

@app.route("/dashboard_page")
def dashboard_page():
    return render_template("dashboard.html")

# Leaderboard API — top scores
@app.route('/leaderboard')
def leaderboard():
    # For each user, get their best (highest) score
    results = (
        db.session.query(
            User.username,
            func.max(Result.score).label('best_score'),
            func.count(Result.id).label('games_played')
        )
        .join(Result, User.id == Result.user_id)
        .group_by(User.id)
        .order_by(func.max(Result.score).desc())
        .limit(20)
        .all()
    )

    data = []
    for rank, row in enumerate(results, 1):
        data.append({
            "rank": rank,
            "username": row.username,
            "best_score": row.best_score,
            "games_played": row.games_played
        })

    return jsonify(data)

# Submit — validate answers against stored session data
@app.route('/submit_quiz', methods=['POST'])
@jwt_required()
def submit_quiz():
    user_id = int(get_jwt_identity())
    data = request.json

    correct_answers = QUIZ_SESSIONS.get(user_id, [])
    user_answers = data.get('answers', [])

    score = 0
    total = len(correct_answers)

    for i in range(min(len(user_answers), total)):
        if user_answers[i] == correct_answers[i]:
            score += 1

    result = Result(user_id=user_id, score=score)
    db.session.add(result)
    db.session.commit()

    # Clean up session
    if user_id in QUIZ_SESSIONS:
        del QUIZ_SESSIONS[user_id]

    return jsonify({"score": score, "total": total})

if __name__ == "__main__":
    app.run(debug=True)