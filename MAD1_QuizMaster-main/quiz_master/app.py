# Core Flask imports
from flask import Flask, render_template, request, redirect, url_for, flash, abort, session, jsonify

# Database and ORM
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_, and_, not_, func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import joinedload, relationship, sessionmaker

# Security and Authentication
from flask_bcrypt import Bcrypt
from flask_login import (
    LoginManager, 
    UserMixin, 
    login_user, 
    login_required, 
    logout_user, 
    current_user
)
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

# Date/Time handling
from datetime import datetime, timedelta
import time

# File handling and utilities
import os
from werkzeug.utils import secure_filename

# Decorators and functional programming
from functools import wraps

# Environment variables
from dotenv import load_dotenv

# Error handling
import logging
from logging.handlers import RotatingFileHandler

# JSON handling
import json

# Regular expressions
import re

# Random number generation
import random
import string

# Create Flask app FIRST
app = Flask(__name__)

# Define and register the filter immediately after app creation
def datetimeformat(value, format='%Y-%m-%d %H:%M'):
    if value is None:
        return ''
    return value.strftime(format)

app.jinja_env.filters['datetimeformat'] = datetimeformat

# App configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quiz.db'
app.config['SECRET_KEY'] = 'your_secret_key_here'  # Change this for production!
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Database Models
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    scores = db.relationship('Score', backref='user', lazy=True)

class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300))
    questions = db.relationship('Question', backref='quiz', lazy=True, cascade='all, delete-orphan')

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(500), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)
    options = db.relationship('Option', backref='question', lazy=True, cascade='all, delete-orphan')

class Option(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(300), nullable=False)
    is_correct = db.Column(db.Boolean, default=False)
    question_id = db.Column(db.Integer, db.ForeignKey('question.id'), nullable=False)

class Score(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    date_taken = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)
    quiz = db.relationship('Quiz', backref='scores')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Admin decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

def add_sample_quizzes():
    """Add all questions to the database"""
    # Create admin user
    admin_user = User(
        username='admin',
        password=bcrypt.generate_password_hash('admin123').decode('utf-8'),
        is_admin=True
    )
    db.session.add(admin_user)
    
    python_quiz = Quiz(title='Python Basics', description='Test your fundamental Python knowledge')
    db.session.add(python_quiz)

    # Python questions
    python_questions = [
        {
            'content': 'How do you create a variable in Python?',
            'options': [
                ('var name = 10', False),
                ('variable name = 10', False),
                ('name = 10', True),
                ('let name = 10', False)
            ]
        },
        {
            'content': 'What is the output of print(type(5.5))?',
            'options': [
                ("<class 'int'>", False),
                ("<class 'float'>", True),
                ("<class 'double'>", False),
                ("<class 'decimal'>", False)
            ]
        },
        {
            'content': 'Which of these is NOT a Python data type?',
            'options': [
                ('list', False),
                ('tuple', False),
                ('array', True),
                ('dict', False)
            ]
        },
        {
            'content': 'What does the // operator do?',
            'options': [
                ('Exponentiation', False),
                ('Floor division', True),
                ('Modulus', False),
                ('Integer division', False)
            ]
        },
        {
            'content': 'What is the output of print(3 * 2 ** 2)?',
            'options': [
                ('12', True),
                ('36', False),
                ('18', False),
                ('6', False)
            ]
        },
        {
            'content': 'How do you get the last item of a list?',
            'options': [
                ('list[0]', False),
                ('list[-1]', True),
                ('list[last]', False),
                ('list[len(list)]', False)
            ]
        },
        {
            'content': 'Which method removes the last list item?',
            'options': [
                ('list.remove()', False),
                ('list.pop()', True),
                ('list.delete()', False),
                ('list.clear()', False)
            ]
        },
        {
            'content': 'What does range(3) generate?',
            'options': [
                ('[0,1,2]', True),
                ('[1,2,3]', False),
                ('[3]', False),
                ('[1,3]', False)
            ]
        },
        {
            'content': 'Which loop is for sequence iteration?',
            'options': [
                ('for', True),
                ('while', False),
                ('do-while', False),
                ('repeat', False)
            ]
        },
        {
            'content': 'What is the output of print(10 > 9 and 5 < 4)?',
            'options': [
                ('True', False),
                ('False', True),
                ('Error', False),
                ('None', False)
            ]
        },
        {
            'content': 'How do you define a function?',
            'options': [
                ('def', True),
                ('function', False),
                ('lambda', False),
                ('func', False)
            ]
        },
        {
            'content': 'What does return do?',
            'options': [
                ('Exits function', False),
                ('Returns value and exits', True),
                ('Continues execution', False),
                ('Prints output', False)
            ]
        },
        {
            'content': 'How do you import a module?',
            'options': [
                ('include math', False),
                ('import math', True),
                ('require math', False),
                ('using math', False)
            ]
        },
        {
            'content': 'Which block catches exceptions?',
            'options': [
                ('try', False),
                ('catch', False),
                ('except', True),
                ('finally', False)
            ]
        },
        {
            'content': 'What file mode overwrites content?',
            'options': [
                ('"r"', False),
                ('"w"', True),
                ('"a"', False),
                ('"x"', False)
            ]
        },
        {
            'content': 'Which of these is mutable?',
            'options': [
                ('tuple', False),
                ('str', False),
                ('list', True),
                ('int', False)
            ]
        },
        {
            'content': 'What does lambda x: x*2 do?',
            'options': [
                ('Creates doubling function', True),
                ('Multiplies immediately', False),
                ('Defines loop', False),
                ('Raises error', False)
            ]
        },
        {
            'content': 'What is the output of print("Python"[1:4])?',
            'options': [
                ('Pyt', False),
                ('yth', True),
                ('thon', False),
                ('Python', False)
            ]
        },
        {
            'content': 'Which is a dictionary?',
            'options': [
                ('[1,2,3]', False),
                ('(1,2,3)', False),
                ('{"a":1}', True),
                ('"abc"', False)
            ]
        },
        {
            'content': 'What does __init__ do?',
            'options': [
                ('Initializes class', True),
                ('Imports module', False),
                ('Terminates program', False),
                ('Creates loop', False)
            ]
        }
    ]

    # Web Development Questions
    web_quiz = Quiz(title='Web Development', description='HTML, CSS and JavaScript fundamentals')
    db.session.add(web_quiz)
    
    web_questions = [
        {
            'content': 'What does HTML stand for?',
            'options': [
                ('Hyperlinks and Text Markup Language', False),
                ('Hyper Text Markup Language', True),
                ('Home Tool Markup Language', False),
                ('Hyper Text Marking Language', False)
            ]
        },
        {
            'content': 'Which tag creates a hyperlink?',
            'options': [
                ('<link>', False),
                ('<a>', True),
                ('<href>', False),
                ('<url>', False)
            ]
        },
        {
            'content': 'Correct image tag is:',
            'options': [
                ('<img src="img.jpg" alt="Image">', True),
                ('<image src="img.jpg">', False),
                ('<img href="img.jpg" alt="Image">', False),
                ('<picture src="img.jpg">', False)
            ]
        },
        {
            'content': 'What does CSS stand for?',
            'options': [
                ('Computer Style Sheets', False),
                ('Creative Style Sheets', False),
                ('Cascading Style Sheets', True),
                ('Colorful Style Sheets', False)
            ]
        },
        {
            'content': 'Which property changes text color?',
            'options': [
                ('font-color', False),
                ('text-color', False),
                ('color', True),
                ('text-style', False)
            ]
        },
        {
            'content': 'How do you select an ID in CSS?',
            'options': [
                ('.header', False),
                ('#header', True),
                ('*header', False),
                ('$header', False)
            ]
        },
        {
            'content': 'How do you declare a JavaScript variable?',
            'options': [
                ('variable x = 5;', False),
                ('let x = 5;', True),
                ('x = 5;', False),
                ('var x = 5;', False)
            ]
        },
        {
            'content': 'Which prints to console?',
            'options': [
                ('console.log()', True),
                ('print()', False),
                ('alert()', False),
                ('document.write()', False)
            ]
        },
        {
            'content': 'What is "5" + 2 in JavaScript?',
            'options': [
                ('7', False),
                ('"52"', True),
                ('Error', False),
                ('5', False)
            ]
        },
        {
            'content': 'What makes a site responsive?',
            'options': [
                ('display: flex;', False),
                ('@media queries', True),
                ('position: absolute;', False),
                ('float: left;', False)
            ]
        },
        {
            'content': 'What does flexbox do?',
            'options': [
                ('Adds shadows', False),
                ('Aligns in 1D layout', True),
                ('Creates animations', False),
                ('Changes fonts', False)
            ]
        },
        {
            'content': 'What does DOM stand for?',
            'options': [
                ('Data Object Model', False),
                ('Document Object Model', True),
                ('Dynamic Object Management', False),
                ('Display Order Model', False)
            ]
        },
        {
            'content': 'How select all <p> elements?',
            'options': [
                ('document.querySelector("p")', False),
                ('document.querySelectorAll("p")', True),
                ('document.getElementByTag("p")', False),
                ('document.getElementsByTagName("p")', False)
            ]
        },
        {
            'content': 'Which event is for clicks?',
            'options': [
                ('onhover', False),
                ('onchange', False),
                ('onclick', True),
                ('onload', False)
            ]
        },
        {
            'content': 'What does HTTP stand for?',
            'options': [
                ('Hyper Text Transfer Protocol', True),
                ('High-Level Text Transmission', False),
                ('Home Tool Transfer Program', False),
                ('Hyperlink Text Technology Protocol', False)
            ]
        },
        {
            'content': 'Which HTTP method fetches data?',
            'options': [
                ('POST', False),
                ('GET', True),
                ('DELETE', False),
                ('PUT', False)
            ]
        },
        {
            'content': 'What is JSON?',
            'options': [
                ('Programming language', False),
                ('Data format', True),
                ('CSS framework', False),
                ('Database type', False)
            ]
        },
        {
            'content': 'Which tool inspects HTML/CSS?',
            'options': [
                ('Terminal', False),
                ('Developer Tools', True),
                ('Command Prompt', False),
                ('Task Manager', False)
            ]
        },
        {
            'content': 'What does localStorage do?',
            'options': [
                ('Temporary session storage', False),
                ('Permanent browser storage', True),
                ('Deletes cookies', False),
                ('Connects to server', False)
            ]
        },
        {
            'content': 'Which builds UIs in JavaScript?',
            'options': [
                ('jQuery', False),
                ('React', True),
                ('Bootstrap', False),
                ('Node.js', False)
            ]
        }
    ]

    # Add all questions to database 
    for quiz, questions in [(python_quiz, python_questions), (web_quiz, web_questions)]:
        for q_data in questions:
            question = Question(content=q_data['content'], quiz=quiz)
            db.session.add(question)
            for opt_content, is_correct in q_data['options']:
                db.session.add(Option(content=opt_content, is_correct=is_correct, question=question))
    
    db.session.commit()

# Initialize database
with app.app_context():
    db.create_all()
    if not Quiz.query.first():
        add_sample_quizzes()
        print("Database initialized with sample data!")
    else:
        print("Database already contains data")

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}

# Routes
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            flash('Username already taken', 'danger')
            return redirect(url_for('register'))
            
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        flash('Account created! Please login', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Login failed. Check username and password', 'danger')
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    quizzes = Quiz.query.all()
    scores = Score.query.filter_by(user_id=current_user.id)\
              .join(Quiz)\
              .add_entity(Quiz)\
              .order_by(Score.date_taken.desc())\
              .all()
    
    score_data = []
    for score, quiz in scores:
        percentage = round((score.score / score.total) * 100, 1) if score.total > 0 else 0
        score_data.append({
            'score': score.score,
            'total': score.total,
            'percentage': percentage,
            'date': score.date_taken.strftime('%Y-%m-%d'),
            'quiz_title': quiz.title
        })
    
    return render_template('dashboard.html',
                         username=current_user.username,
                         quizzes=quizzes,
                         scores=score_data,
                         is_admin=current_user.is_admin)

# Fixed: Removed duplicate route, kept this more complete version
@app.route('/quiz/<int:quiz_id>')
@login_required
def start_quiz(quiz_id):
    quiz = Quiz.query.options(
        db.joinedload(Quiz.questions).joinedload(Question.options)
    ).get_or_404(quiz_id)
    return render_template('quiz.html', quiz=quiz)

@app.route('/submit-quiz/<int:quiz_id>', methods=['POST'])
@login_required
def submit_quiz(quiz_id):
    try:
        quiz = Quiz.query.get_or_404(quiz_id)
        score = 0
        
        for question in quiz.questions:
            selected_option_id = request.form.get(f'question_{question.id}')
            if selected_option_id:
                option = Option.query.get(selected_option_id)
                if option and option.is_correct:
                    score += 1

        percentage = round((score / len(quiz.questions)) * 100, 1) if len(quiz.questions) > 0 else 0

        new_score = Score(
            score=score,
            total=len(quiz.questions),
            user_id=current_user.id,
            quiz_id=quiz.id
        )
        db.session.add(new_score)
        db.session.commit()

        return render_template('results.html',
                            score=score,
                            total=len(quiz.questions),
                            quiz=quiz,
                            percentage=percentage)

    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Quiz submission error: {str(e)}")  # Changed from current_app to app
        flash('An error occurred while processing your quiz submission', 'error')
        return redirect(url_for('start_quiz', quiz_id=quiz_id))

@app.route('/quiz_results/<int:quiz_id>')
@login_required
def quiz_results(quiz_id):
    if 'quiz_results' not in session or session['quiz_results']['quiz_id'] != quiz_id:
        flash('No quiz results found', 'error')
        return redirect(url_for('dashboard'))
    
    quiz = Quiz.query.get_or_404(quiz_id)
    results = session['quiz_results']
    
    return render_template('quiz_results.html',
                         quiz=quiz,
                         score=results['score'],
                         total=results['total'],
                         percentage=results['percentage'],
                         answers=results['answers'])

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

# Admin Routes
@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    total_quizzes = Quiz.query.count()
    total_users = User.query.count()
    total_attempts = Score.query.count()
    
    # Get recent attempts with user and quiz info
    recent_attempts = db.session.query(
        Score,
        User.username,
        Quiz.title
    ).join(
        User, Score.user_id == User.id
    ).join(
        Quiz, Score.quiz_id == Quiz.id
    ).order_by(
        Score.date_taken.desc()
    ).limit(10).all()
    
    return render_template('admin_dashboard.html',
                         total_quizzes=total_quizzes,
                         total_users=total_users,
                         total_attempts=total_attempts,
                         recent_attempts=recent_attempts)

@app.route('/admin/quizzes')
@login_required
@admin_required
def manage_quizzes():
    quizzes = Quiz.query.options(
        db.joinedload(Quiz.questions).joinedload(Question.options)
    ).all()
    return render_template('admin_quizzes.html', quizzes=quizzes)

@app.route('/admin/quiz/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_quiz():
    if request.method == 'POST':
        try:
            title = request.form['title']
            description = request.form.get('description', '')
            
            if not title:
                flash('Quiz title is required', 'danger')
                return redirect(url_for('create_quiz'))
            
            new_quiz = Quiz(title=title, description=description)
            db.session.add(new_quiz)
            db.session.commit()
            
            flash('Quiz created successfully! Now add questions.', 'success')
            return redirect(url_for('add_questions', quiz_id=new_quiz.id))
        
        except Exception as e:
            db.session.rollback()
            flash('Error creating quiz: ' + str(e), 'danger')
            return redirect(url_for('create_quiz'))
    
    return render_template('create_quiz.html')


@app.route('/admin/quizzes/delete/<int:quiz_id>', methods=['POST'])
@admin_required
def delete_quiz(quiz_id):
    try:
        # Start by getting the quiz or return 404 if not found
        quiz = Quiz.query.get_or_404(quiz_id)
        
        # First delete all related questions and their answers
        questions = Question.query.filter_by(quiz_id=quiz.id).all()
        for question in questions:
            # Delete answers for this question first
            Answer.query.filter_by(question_id=question.id).delete()
            # Then delete the question
            db.session.delete(question)
        
        # Delete all scores associated with this quiz
        Score.query.filter_by(quiz_id=quiz.id).delete()
        
        # Now delete the quiz itself
        db.session.delete(quiz)
        
        # Commit all changes
        db.session.commit()
        
        flash('Quiz and all related questions, answers, and scores deleted successfully!', 'success')
    
    except IntegrityError as e:
        db.session.rollback()
        flash('Failed to delete quiz due to database constraints. Please try again.', 'error')
        app.logger.error(f"Error deleting quiz {quiz_id}: {str(e)}")
    
    except Exception as e:
        db.session.rollback()
        flash('An unexpected error occurred while deleting the quiz.', 'error')
        app.logger.error(f"Unexpected error deleting quiz {quiz_id}: {str(e)}")
    
    return redirect(url_for('manage_quizzes'))

@app.route('/admin/quizzes/add', methods=['GET', 'POST'])
@admin_required
def add_quiz():
    if request.method == 'POST':
        # Handle form submission and quiz creation
        title = request.form.get('title')
        description = request.form.get('description')
        
        new_quiz = Quiz(title=title, description=description)
        db.session.add(new_quiz)
        db.session.commit()
        
        flash('Quiz added successfully!', 'success')
        return redirect(url_for('manage_quizzes'))
    
    # For GET request, show the add quiz form
    return render_template('add_quiz.html')

@app.route('/admin/quiz/<int:quiz_id>/add-questions', methods=['GET', 'POST'])
@login_required
@admin_required
def add_questions(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    
    if request.method == 'POST':
        try:
            content = request.form['content']
            if not content:
                flash('Question content is required', 'danger')
                return redirect(url_for('add_questions', quiz_id=quiz_id))
            
            options = [
                (request.form.get('option1', ''), request.form.get('correct1') == 'on'),
                (request.form.get('option2', ''), request.form.get('correct2') == 'on'),
                (request.form.get('option3', ''), request.form.get('correct3') == 'on'),
                (request.form.get('option4', ''), request.form.get('correct4') == 'on')
            ]
            
            # Validate at least one correct option
            if not any(opt[1] for opt in options):
                flash('At least one option must be marked as correct', 'danger')
                return redirect(url_for('add_questions', quiz_id=quiz_id))
            
            question = Question(content=content, quiz_id=quiz_id)
            db.session.add(question)
            db.session.flush()  # Get the question ID
            
            for opt_content, is_correct in options:
                if opt_content:  # Only add non-empty options
                    option = Option(
                        content=opt_content,
                        is_correct=is_correct,
                        question_id=question.id
                    )
                    db.session.add(option)
            
            db.session.commit()
            flash('Question added successfully!', 'success')
            return redirect(url_for('add_questions', quiz_id=quiz_id))
        
        except Exception as e:
            db.session.rollback()
            flash('Error adding question: ' + str(e), 'danger')
            return redirect(url_for('add_questions', quiz_id=quiz_id))
    
    return render_template('add_questions.html', quiz=quiz)

@app.route('/admin/quiz/<int:quiz_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    
    if request.method == 'POST':
        try:
            quiz.title = request.form['title']
            quiz.description = request.form.get('description', '')
            db.session.commit()
            flash('Quiz updated successfully!', 'success')
            return redirect(url_for('manage_quizzes'))
        except Exception as e:
            db.session.rollback()
            flash('Error updating quiz: ' + str(e), 'danger')
            return redirect(url_for('edit_quiz', quiz_id=quiz_id))
    
    return render_template('edit_quiz.html', quiz=quiz)


@app.route('/admin/users')
@login_required
@admin_required
def manage_users():
    users = User.query.order_by(User.username.asc()).all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/results')
@login_required
@admin_required
def view_results():
    results = db.session.query(
        Score,
        User.username,
        Quiz.title
    ).join(
        User, Score.user_id == User.id
    ).join(
        Quiz, Score.quiz_id == Quiz.id
    ).order_by(
        Score.date_taken.desc()
    ).all()
    
    return render_template('admin_results.html', results=results)

if __name__ == '__main__':
    app.run(debug=True)