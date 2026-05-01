from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
import random

quiz_bp = Blueprint('quiz', __name__)

@quiz_bp.route('/generate_quiz')
@jwt_required()
def generate_quiz():
    questions = []

    for _ in range(5):
        a = random.randint(1, 10)
        b = random.randint(1, 10)

        questions.append({
            "question": f"{a} + {b}",
            "answer": a + b
        })

    return jsonify(questions)