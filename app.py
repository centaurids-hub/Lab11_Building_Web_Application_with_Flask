from flask import Flask, render_template, redirect, url_for
from flask import request, flash

from flask_sqlalchemy import SQLAlchemy

from flask_login import LoginManager
from flask_login import UserMixin
from flask_login import login_user
from flask_login import login_required
from flask_login import logout_user
from flask_login import current_user

from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash

from werkzeug.utils import secure_filename

from flask_wtf import FlaskForm

from wtforms import StringField
from wtforms import PasswordField
from wtforms import SubmitField

from wtforms.validators import InputRequired
from wtforms.validators import Email
from wtforms.validators import Length

import os



# =========================================
# APP CONFIG
# =========================================

app = Flask(__name__)

app.config['SECRET_KEY'] = 'secretkey'

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///students.db'

app.config['UPLOAD_FOLDER'] = 'static/uploads'

db = SQLAlchemy(app)

login_manager = LoginManager(app)

login_manager.login_view = 'login'



# =========================================
# DATABASE MODELS
# =========================================

class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    email = db.Column(db.String(100), unique=True)

    password = db.Column(db.String(200))

    role = db.Column(db.String(20), default='viewer')

    display_name = db.Column(db.String(100))

    image_file = db.Column(
        db.String(100),
        default='default.png'
    )



class Student(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    full_name = db.Column(db.String(100))

    course = db.Column(db.String(100))

    program = db.Column(db.String(100))

    email = db.Column(
        db.String(100),
        unique=True
    )



# =========================================
# FORMS
# =========================================

class RegisterForm(FlaskForm):

    email = StringField(
        'Email',
        validators=[
            InputRequired(),
            Email(),
            Length(max=50)
        ]
    )

    password = PasswordField(
        'Password',
        validators=[
            InputRequired(),
            Length(min=4)
        ]
    )

    submit = SubmitField('Register')



class LoginForm(FlaskForm):

    email = StringField(
        'Email',
        validators=[
            InputRequired(),
            Email()
        ]
    )

    password = PasswordField(
        'Password',
        validators=[
            InputRequired()
        ]
    )

    submit = SubmitField('Login')



# =========================================
# LOGIN MANAGER
# =========================================

@login_manager.user_loader
def load_user(user_id):

    return User.query.get(int(user_id))



# =========================================
# ROUTES
# =========================================

@app.route('/')
def home():

    return render_template('home.html')



# =========================================
# REGISTER
# =========================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    form = RegisterForm()

    if form.validate_on_submit():

        existing_user = User.query.filter_by(
            email=form.email.data
        ).first()

        if existing_user:

            flash("Email already exists!")

            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(
            form.password.data
        )

        # FIRST USER = ADMIN
        role = 'viewer'

        if User.query.count() == 0:

            role = 'admin'

        user = User(
            email=form.email.data,
            password=hashed_pw,
            role=role
        )

        db.session.add(user)

        db.session.commit()

        flash("Registration Successful!")

        return redirect(url_for('login'))

    return render_template(
        'register.html',
        form=form
    )



# =========================================
# LOGIN
# =========================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    form = LoginForm()

    if form.validate_on_submit():

        user = User.query.filter_by(
            email=form.email.data
        ).first()

        if user and check_password_hash(
            user.password,
            form.password.data
        ):

            login_user(user)

            flash("Login Successful!")

            return redirect(url_for('students'))

        else:

            flash("Invalid Credentials!")

    return render_template(
        'login.html',
        form=form
    )



# =========================================
# LOGOUT
# =========================================

@app.route('/logout')
@login_required
def logout():

    logout_user()

    flash("Logged out successfully!")

    return redirect(url_for('home'))



# =========================================
# STUDENTS PAGE
# =========================================

@app.route('/students')
@login_required
def students():

    student_list = Student.query.order_by(
        Student.full_name
    ).all()

    return render_template(
        'students.html',
        students=student_list
    )



# =========================================
# ADD STUDENT
# =========================================

@app.route('/add-student', methods=['POST'])
@login_required
def add_student():

    # ONLY ADMIN CAN ADD
    if current_user.role != 'admin':

        flash("Access denied!")

        return redirect(url_for('students'))

    name = request.form['name']

    course = request.form['course']

    program = request.form['program']

    email = request.form['email']

    student = Student(
        full_name=name,
        course=course,
        program=program,
        email=email
    )

    db.session.add(student)

    db.session.commit()

    flash("Student Added Successfully!")

    return redirect(url_for('students'))



# =========================================
# DELETE STUDENT
# =========================================

@app.route('/delete-student/<int:id>')
@login_required
def delete_student(id):

    if current_user.role != 'admin':

        flash("Access denied!")

        return redirect(url_for('students'))

    student = Student.query.get_or_404(id)

    db.session.delete(student)

    db.session.commit()

    flash("Student Deleted!")

    return redirect(url_for('students'))



# =========================================
# PROFILE PAGE
# =========================================

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():

    if request.method == 'POST':

        name = request.form['display_name']

        current_user.display_name = name

        # IMAGE UPLOAD
        if 'image' in request.files:

            file = request.files['image']

            if file.filename != '':

                filename = secure_filename(
                    file.filename
                )

                filepath = os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    filename
                )

                file.save(filepath)

                current_user.image_file = filename

        db.session.commit()

        flash("Profile updated!")

    return render_template(
        'profile.html'
    )



# =========================================
# CREATE DATABASE
# =========================================

with app.app_context():

    db.create_all()



# =========================================
# RUN APP
# =========================================

if __name__ == '__main__':

    app.run(debug=True)