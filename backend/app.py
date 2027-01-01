
from flask import Flask, request, jsonify
from models import db, User, ExaminerProfile, Course, Examination, ExaminationSlot, Booking, ExaminationRubric, Evaluation, EvaluationScore
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from datetime import datetime, timedelta, date, time
from config import Config
from flask_mail import BadHeaderError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
import smtplib
import re
from email_utils import mail, send_examiner_credentials
from tasks import export_exam_history
from celery_config import celery_app
from redis import Redis
from uuid import uuid4
from cache_utils import get_cache, set_cache, clear_cache
import os

app = Flask(__name__)

app.config.from_object(Config)

mail.init_app(app)

CORS(app, origins=[
    "http://localhost:5173",
    "http://localhost:5174"
])

jwt = JWTManager(app)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///emp_v2.db"

db.init_app(app)

with app.app_context():

    db.create_all()

    admin = User.query.filter_by(role="Admin").first()

    if admin is None:
        admin_email = os.getenv("ADMIN_EMAIL")
        admin_password = os.getenv("ADMIN_PASSWORD")

        if not admin_email or not admin_password:
            raise RuntimeError(
                "Please configure admin credentials in .env"
            )

        admin = User(
            name="Admin",
            email=admin_email,
            password=generate_password_hash(admin_password),
            role="Admin"
        )

        db.session.add(admin)
        db.session.commit()




def update_examination_statuses():

    today = datetime.today().date()

    examinations = Examination.query.all()

    changed = False

    for exam in examinations:

        if exam.status == "Slot Creation":

            if today > exam.slot_creation_end_date:
                exam.status = "Closed"
                changed = True

        elif exam.status == "Booking Open":

            if today > exam.slot_booking_end_date:
                exam.status = "Closed"
                changed = True

    if changed:
        db.session.commit()
        clear_cache()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({"message": "Email and password must be strings"}), 400

    if not email.strip() or not password:
        return jsonify({"message": "Email and password are required"}), 400

    user = User.query.filter_by(email=email.strip().lower()).first()

    if user is not None and check_password_hash(user.password, password):
        if user.role == "Examiner":
            examiner = ExaminerProfile.query.filter_by(user_id=user.user_id).first()

            if examiner is None:
                return jsonify({"message": "Examiner profile not found"}), 403

            if examiner.status != "Approved":
                return jsonify({"message": "Examiner account is not approved or is deactivated"}), 403
            
        token = create_access_token(identity=str(user.user_id))

        return jsonify({
            "message": "Login successful",
            "token": token,
            "role": user.role
        }), 200

    else:
        return jsonify({"message": "Invalid email or password"}), 401

@app.route('/api/student/register', methods=['POST'])
def student_register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not isinstance(name, str) or not isinstance(email, str) or not isinstance(password, str):
        return jsonify({"message": "Email, name and password must be strings"}), 400

    if not name.strip() or not email.strip() or not password:
        return jsonify({"message": "Email, name and password are required"}), 400

    name = name.strip()
    email = email.strip().lower()

    user = User.query.filter_by(email=email.strip().lower()).first()

    if user:
        return jsonify({"message": "Email already registered"}), 409

    new_user = User(name=name, email=email, password=generate_password_hash(password), role="Student")

    db.session.add(new_user)
    db.session.commit()

    return jsonify({"message": "Registration successful"}), 201

@app.route('/api/admin/dashboard', methods=['GET'])
@jwt_required()
def admin_dashboard():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    update_examination_statuses()

    return jsonify({
        "total_courses": Course.query.count(),
        "total_examinations": Examination.query.count(),
        "total_examiners": ExaminerProfile.query.count(),
        "total_students": User.query.filter_by(role="Student").count(),
        "total_slots": ExaminationSlot.query.count(),
        "total_bookings": Booking.query.count()
    }), 200

@app.route('/api/student/dashboard', methods=['GET'])
@jwt_required()
def student_dashboard():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Student":
        return jsonify({"message": "Access denied"}), 403

    today = date.today()
    now = datetime.now()

    total_available_examinations = Examination.query.filter(
        Examination.status == "Booking Open",
        Examination.slot_booking_start_date <= today,
        Examination.slot_booking_end_date >= today
    ).count()

    available_slots = ExaminationSlot.query.join(Examination).filter(
        ExaminationSlot.status == "Available",
        ExaminationSlot.available_seats > 0,
        Examination.status == "Booking Open",
        Examination.slot_booking_start_date <= today,
        Examination.slot_booking_end_date >= today
    ).all()

    total_available_slots = 0

    for slot in available_slots:

        if slot.examiner.status != "Approved":
            continue

        if datetime.combine(slot.date, slot.start_time) <= now:
            continue

        total_available_slots += 1

    upcoming_bookings = Booking.query.join(ExaminationSlot).filter(
        Booking.student_id == user.user_id,
        Booking.status == "Booked",
        ExaminationSlot.date >= today
    ).all()

    total_upcoming_examinations = 0

    for booking in upcoming_bookings:

        slot = booking.slot

        if (
            datetime.combine(slot.date, slot.start_time) > now
            and slot.status not in ["Cancelled", "Completed"]
            and slot.examination.status != "Completed"
        ):
            total_upcoming_examinations += 1

    total_booked_slots = Booking.query.filter_by(
        student_id=user.user_id,
        status="Booked"
    ).count()

    total_published_results = Evaluation.query.join(Booking).filter(
        Evaluation.student_id == user.user_id,
        Booking.student_id == user.user_id,
        Booking.status != "Cancelled",
        Evaluation.status == "Published"
    ).count()

    return jsonify({
        "total_available_examinations": total_available_examinations,
        "total_available_slots": total_available_slots,
        "total_upcoming_examinations": total_upcoming_examinations,
        "total_booked_slots": total_booked_slots,
        "total_published_results": total_published_results
    }), 200

@app.route('/api/examiner/dashboard', methods=['GET'])
@jwt_required()
def examiner_dashboard():
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(user_id=user.user_id).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    total_examinations = Examination.query.filter_by(
        examiner_id=examiner.examiner_id
    ).count()

    all_slots = ExaminationSlot.query.filter_by(
        examiner_id=examiner.examiner_id
    ).all()

    total_slots = len(all_slots)

    slot_ids = []

    for slot in all_slots:
        slot_ids.append(slot.slot_id)

    total_booked_students = db.session.query(
        Booking.student_id
    ).filter(
        Booking.slot_id.in_(slot_ids),
        Booking.status != "Cancelled"
    ).distinct().count()

    completed_slot_ids = []

    for slot in all_slots:
        if slot.status == "Completed":
            completed_slot_ids.append(slot.slot_id)

    all_bookings = Booking.query.filter(
        Booking.status != "Cancelled",
        Booking.slot_id.in_(completed_slot_ids)
    ).all()

    pending_evaluations = 0

    for booking in all_bookings:
        evaluated = Evaluation.query.filter(
                Evaluation.booking_id == booking.booking_id,
                Evaluation.status.in_(["Completed", "Published"])
            ).first()

        if evaluated is None:
            pending_evaluations += 1

    return jsonify({
        "total_examinations": total_examinations,
        "total_slots": total_slots,
        "total_booked_students": total_booked_students,
        "pending_evaluations": pending_evaluations
    }), 200

@app.route('/api/admin/courses', methods=['POST'])
@jwt_required()
def create_course():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid JSON data"}), 400

    course_code = data.get("course_code")
    course_name = data.get("course_name")
    description = data.get("description")

    if not course_code or not course_name:
        return jsonify({"message": "Course code and course name are required"}), 400

    if not isinstance(course_code, str) or not isinstance(course_name, str):
        return jsonify({"message": "Course code and course name must be strings"}), 400

    course_code = course_code.strip()
    course_name = course_name.strip()

    if not course_code or not course_name:
        return jsonify({"message": "Course code and course name are required"}), 400

    if Course.query.filter_by(course_code=course_code).first() or Course.query.filter_by(course_name=course_name).first():
        return jsonify({"message": "A course with the same course code or course name already exists"}), 409

    if description is not None and not isinstance(description, str):
        return jsonify({"message": "Description must be a string"}), 400

    new_course = Course(
        course_code=course_code,
        course_name=course_name,
        status="Active",
        description=description
    )

    db.session.add(new_course)
    db.session.commit()

    return jsonify({"message": "Course created successfully"}), 201

@app.route('/api/admin/courses', methods=['GET'])
@jwt_required()
def view_courses():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    all_courses = Course.query.all()

    courses = []

    for course in all_courses:
        courses.append({
            "course_id": course.course_id,
            "course_code": course.course_code,
            "course_name": course.course_name,
            "description": course.description,
            "status": course.status
        })

    return jsonify(courses), 200

@app.route('/api/admin/courses/<int:course_id>', methods=['PUT'])
@jwt_required()
def edit_course(course_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    course = db.session.get(Course, course_id)

    if course is None:
        return jsonify({"message": "Course not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid JSON data"}), 400
    

    course_code = data.get("course_code")
    course_name = data.get("course_name")
    description = data.get("description")
    status = data.get("status")
    
    if not course_code or not course_name:
        return jsonify({"message": "Course code and course name are required"}), 400

    if not isinstance(course_code, str) or not isinstance(course_name, str):
        return jsonify({"message": "Course code and course name must be strings"}), 400

    course_code = course_code.strip()
    course_name = course_name.strip()

    if not course_code or not course_name:
        return jsonify({"message": "Course code and course name are required"}), 400

    if description is not None and not isinstance(description, str):
        return jsonify({"message": "Description must be a string"}), 400

    if status not in ["Active", "Inactive"]:
        return jsonify({"message": "Invalid course status"}), 400

    existing_course_code = Course.query.filter(Course.course_code == course_code, Course.course_id != course_id).first()
    existing_course_name = Course.query.filter(Course.course_name == course_name, Course.course_id != course_id).first()

    if existing_course_code or existing_course_name:
        return jsonify({"message": "A course with the same course code or course name already exists"}), 409

    course.course_code = course_code
    course.course_name = course_name
    course.description = description
    course.status = status

    db.session.commit()
    clear_cache()

    return jsonify({"message": "Course updated successfully"}), 200

@app.route('/api/admin/courses/<int:course_id>', methods=['DELETE'])
@jwt_required()
def delete_course(course_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    course = db.session.get(Course, course_id)

    if course is None:
        return jsonify({"message": "Course not found"}), 404

    if course.examinations:
        return jsonify({"message": "Cannot delete this course because it has associated examinations"}), 409

    db.session.delete(course)
    db.session.commit()
    clear_cache()

    return jsonify({"message": "Course deleted successfully"}), 200

@app.route('/api/admin/examinations', methods=['POST'])
@jwt_required()
def create_examination():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400
    
    course_id = data.get("course_id")
    exam_name = data.get("exam_name")
    exam_type = data.get("exam_type")
    duration = data.get("duration")
    max_marks = data.get("max_marks")
    slot_creation_start_date = data.get("slot_creation_start_date")
    slot_creation_end_date = data.get("slot_creation_end_date")
    slot_booking_start_date = data.get("slot_booking_start_date")
    slot_booking_end_date = data.get("slot_booking_end_date")

   

    if None in [
        course_id, exam_name, exam_type, 
        duration, max_marks, slot_creation_start_date, 
        slot_creation_end_date, slot_booking_start_date, slot_booking_end_date
        ]:
        return jsonify({"message": "All fields are required"}), 400

    if not isinstance(course_id, int) or not isinstance(duration, int) or not isinstance(max_marks, int) :
        return jsonify({"message": "Invalid data types"}), 400



    if (not isinstance(exam_name, str) or not isinstance(exam_type, str) or 
        not isinstance(slot_creation_start_date, str) or
        not isinstance(slot_creation_end_date, str) or
        not isinstance(slot_booking_start_date, str) or
        not isinstance(slot_booking_end_date, str)):

        return jsonify({"message": "Invalid data types"}), 400

    try:
        slot_creation_start_date = datetime.strptime(slot_creation_start_date, "%Y-%m-%d").date()
        slot_creation_end_date = datetime.strptime(slot_creation_end_date, "%Y-%m-%d").date()
        slot_booking_start_date = datetime.strptime(slot_booking_start_date, "%Y-%m-%d").date()
        slot_booking_end_date = datetime.strptime(slot_booking_end_date, "%Y-%m-%d").date()

    except ValueError:
        return jsonify({"message": "Invalid examination dates"}), 400

    exam_name = exam_name.strip()
    exam_type = exam_type.strip()

    if not exam_name or not exam_type:
        return jsonify({"message": "Examination name and type are required"}), 400

    course = db.session.get(Course, course_id)

    if course is None:
        return jsonify({"message": "Invalid course"}),404

    if course.status!="Active":
        return jsonify({"message": "Cannot create an examination under an inactive course"}), 400

    if exam_type not in ["Viva", "Practical", "Project Demo", "Assessment"]:
        return jsonify({"message": "Invalid examination type"}), 400

    if duration <= 0 or max_marks <= 0:
        return jsonify({"message": "Duration and maximum marks must be positive"}), 400

    if slot_creation_start_date > slot_creation_end_date:
        return jsonify({"message": "Invalid slot creation period"}), 400

    if slot_booking_start_date > slot_booking_end_date:
        return jsonify({"message": "Invalid slot booking period"}), 400

    if slot_creation_end_date >= slot_booking_start_date:
        return jsonify({"message": "Slot creation must end before student booking begins"}), 400

    new_examination = Examination(course_id=course_id, exam_name=exam_name, 
                                  exam_type=exam_type, duration=duration, 
                                  max_marks=max_marks, status="Draft",
                                  slot_creation_start_date=slot_creation_start_date,
                                  slot_creation_end_date=slot_creation_end_date, 
                                  slot_booking_start_date=slot_booking_start_date,
                                  slot_booking_end_date=slot_booking_end_date)

    db.session.add(new_examination)
    db.session.commit()
    clear_cache()

    return jsonify({"message": "Examination added successfully"}), 201
    
@app.route('/api/admin/examinations', methods=['GET'])
@jwt_required()
def view_examinations():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    update_examination_statuses()

    cache_key = f"emp:admin:examinations:{date.today().isoformat()}"

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    all_exams = Examination.query.all()

    exams = []

    for exam in all_exams:
        results_published = Evaluation.query.join(Booking).join(
            ExaminationSlot
            ).filter(
                ExaminationSlot.exam_id == exam.exam_id,
                Evaluation.status == "Published"
            ).first() is not None
        exams.append({
            "exam_id": exam.exam_id,
            "course_id": exam.course_id,
            "course_name": exam.course.course_name,
            "exam_name": exam.exam_name,
            "exam_type": exam.exam_type,
            "duration": exam.duration,
            "max_marks": exam.max_marks,
            "slot_creation_start_date": exam.slot_creation_start_date.isoformat(),
            "slot_creation_end_date": exam.slot_creation_end_date.isoformat(),
            "slot_booking_start_date": exam.slot_booking_start_date.isoformat(),
            "slot_booking_end_date": exam.slot_booking_end_date.isoformat(),
            "examiner_id": exam.examiner_id,
            "status": exam.status,
            "results_published": results_published
        })

    set_cache(cache_key, exams)

    return jsonify(exams), 200

@app.route('/api/admin/examinations/<int:exam_id>', methods=['PUT'])
@jwt_required()
def edit_examination(exam_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        return jsonify({"message": "Examination not found"}), 404

    if exam.status == "Completed":
        return jsonify({"message": "Cannot edit a completed examination"}), 409

    for slot in exam.slots:

        for booking in slot.bookings:

            evaluation = Evaluation.query.filter_by(
            booking_id=booking.booking_id
            ).first()

            if evaluation:
                return jsonify({
                "message": "Cannot edit examination after evaluation has started"
                }), 409

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid JSON data"}), 400

    course_id = data.get("course_id")
    exam_name = data.get("exam_name")
    exam_type = data.get("exam_type")
    duration = data.get("duration")
    max_marks = data.get("max_marks")
    slot_creation_start_date = data.get("slot_creation_start_date")
    slot_creation_end_date = data.get("slot_creation_end_date")
    slot_booking_start_date = data.get("slot_booking_start_date")
    slot_booking_end_date = data.get("slot_booking_end_date")

    if None in [
        course_id, exam_name, exam_type,
        duration, max_marks, slot_creation_start_date,
        slot_creation_end_date, slot_booking_start_date,
        slot_booking_end_date
    ]:
        return jsonify({"message": "All fields are required"}), 400

    if type(course_id) != int or type(duration) != int or type(max_marks) != int:
        return jsonify({"message": "Invalid data types"}), 400

    if (not isinstance(exam_name, str) or
        not isinstance(exam_type, str) or
        not isinstance(slot_creation_start_date, str) or
        not isinstance(slot_creation_end_date, str) or
        not isinstance(slot_booking_start_date, str) or
        not isinstance(slot_booking_end_date, str)):

        return jsonify({"message": "Invalid data types"}), 400

    exam_name = exam_name.strip()
    exam_type = exam_type.strip()

    if not exam_name or not exam_type:
        return jsonify({"message": "Examination name and type are required"}), 400

    course = db.session.get(Course, course_id)

    if course is None:
        return jsonify({"message": "Invalid course"}), 404

    if course_id != exam.course_id and course.status != "Active":
        return jsonify({"message": "Cannot move examination to an inactive course"}), 400

    if exam_type not in ["Viva", "Practical", "Project Demo", "Assessment"]:
        return jsonify({"message": "Invalid examination type"}), 400

    if duration <= 0 or max_marks <= 0:
        return jsonify({"message": "Duration and maximum marks must be positive"}), 400

    try:
        slot_creation_start_date = datetime.strptime(slot_creation_start_date, "%Y-%m-%d").date()
        slot_creation_end_date = datetime.strptime(slot_creation_end_date, "%Y-%m-%d").date()
        slot_booking_start_date = datetime.strptime(slot_booking_start_date, "%Y-%m-%d").date()
        slot_booking_end_date = datetime.strptime(slot_booking_end_date, "%Y-%m-%d").date()

    except ValueError:
        return jsonify({"message": "Invalid examination dates"}), 400

    if slot_creation_start_date > slot_creation_end_date:
        return jsonify({"message": "Invalid slot creation period"}), 400

    if slot_booking_start_date > slot_booking_end_date:
        return jsonify({"message": "Invalid slot booking period"}), 400

    if slot_creation_end_date >= slot_booking_start_date:
        return jsonify({"message": "Slot creation must end before student booking begins"}), 400

    total_rubric_marks = 0

    for rubric in exam.rubrics:
        total_rubric_marks += rubric.max_marks

    if max_marks < total_rubric_marks:
        return jsonify({
        "message": "Maximum marks cannot be less than total rubric marks"
        }), 400

    for slot in exam.slots:

        if slot.bookings and course_id != exam.course_id:
            return jsonify({"message": "Cannot change course after booking records exist"}), 409

        if slot.status == "Cancelled":
            continue

        if slot.date <= slot_booking_end_date:
            return jsonify({"message": "Booking period must end before existing examination slots"}), 409

        slot_duration = (
        datetime.combine(slot.date, slot.end_time) -
        datetime.combine(slot.date, slot.start_time)
        ).total_seconds() / 60

        if slot_duration < duration:
            return jsonify({"message": "Examination duration exceeds an existing slot duration"}), 409

    exam.course_id = course_id
    exam.exam_name = exam_name
    exam.exam_type = exam_type
    exam.duration = duration
    exam.max_marks = max_marks
    exam.slot_creation_start_date = slot_creation_start_date
    exam.slot_creation_end_date = slot_creation_end_date
    exam.slot_booking_start_date = slot_booking_start_date
    exam.slot_booking_end_date = slot_booking_end_date

    db.session.commit()
    clear_cache()

    return jsonify({"message": "Examination updated successfully"}), 200

@app.route('/api/admin/examinations/<int:exam_id>', methods=['DELETE'])
@jwt_required()
def delete_examination(exam_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        return jsonify({"message": "Examination not found"}), 404

    if exam.rubrics or exam.slots:
        return jsonify({"message": "Cannot delete examination because it has associated rubrics or slots"}), 409

    db.session.delete(exam)
    db.session.commit()
    clear_cache()

    return jsonify({"message": "Examination deleted successfully"}), 200

@app.route('/api/admin/examinations/<int:exam_id>/rubrics', methods=['POST'])
@jwt_required()
def create_rubric(exam_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        return jsonify({"message": "Examination not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    criterion_name = data.get("criterion_name")
    max_marks = data.get("max_marks")
    weightage = data.get("weightage")
    description = data.get("description")

    if not isinstance(criterion_name, str):
        return jsonify({"message": "Invalid criterion name"}), 400

    criterion_name = criterion_name.strip()

    if not criterion_name:
        return jsonify({"message": "Criterion name is required"}), 400

    if type(max_marks) != int or type(weightage) != int:
        return jsonify({"message": "Invalid data types"}), 400

    if max_marks <= 0 or weightage <= 0:
        return jsonify({"message": "Marks and weightage must be positive"}), 400

    if description is not None and not isinstance(description, str):
        return jsonify({"message": "Invalid description"}), 400

    total_marks = max_marks
    total_weightage = weightage

    for rubric in exam.rubrics:

        if rubric.evaluation_scores:
            return jsonify({"message": "Evaluation has already started"}), 409

        total_marks += rubric.max_marks
        total_weightage += rubric.weightage

    if total_marks > exam.max_marks:
        return jsonify({"message": "Total rubric marks exceed examination marks"}), 400

    if total_weightage > 100:
        return jsonify({"message": "Total weightage cannot exceed 100"}), 400

    new_rubric = ExaminationRubric(
        exam_id=exam_id,
        criterion_name=criterion_name,
        max_marks=max_marks,
        weightage=weightage,
        description=description
    )

    db.session.add(new_rubric)
    db.session.commit()
    clear_cache()

    return jsonify({"message": "Rubric added successfully"}), 201

@app.route('/api/admin/examinations/<int:exam_id>/rubrics', methods=['GET'])
@jwt_required()
def view_rubrics(exam_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        return jsonify({"message": "Examination not found"}), 404

    cache_key = f"emp:admin:rubrics:{exam_id}"

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    rubrics = []

    for rubric in exam.rubrics:

        rubrics.append({
            "rubric_id": rubric.rubric_id,
            "exam_id": rubric.exam_id,
            "criterion_name": rubric.criterion_name,
            "max_marks": rubric.max_marks,
            "weightage": rubric.weightage,
            "description": rubric.description
        })

    set_cache(cache_key, rubrics)

    return jsonify(rubrics), 200

@app.route('/api/admin/rubrics/<int:rubric_id>', methods=['PUT'])
@jwt_required()
def edit_rubric(rubric_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    rubric = db.session.get(ExaminationRubric, rubric_id)

    if rubric is None:
        return jsonify({"message": "Rubric not found"}), 404

    exam = rubric.examination

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    criterion_name = data.get("criterion_name")
    max_marks = data.get("max_marks")
    weightage = data.get("weightage")
    description = data.get("description")

    if not isinstance(criterion_name, str):
        return jsonify({"message": "Invalid criterion name"}), 400

    criterion_name = criterion_name.strip()

    if not criterion_name:
        return jsonify({"message": "Criterion name is required"}), 400

    if type(max_marks) != int or type(weightage) != int:
        return jsonify({"message": "Invalid data types"}), 400

    if max_marks <= 0 or weightage <= 0:
        return jsonify({"message": "Marks and weightage must be positive"}), 400

    if description is not None and not isinstance(description, str):
        return jsonify({"message": "Invalid description"}), 400

    total_marks = max_marks
    total_weightage = weightage

    for existing_rubric in exam.rubrics:

        if existing_rubric.evaluation_scores:
            return jsonify({"message": "Evaluation has already started"}), 409

        if existing_rubric.rubric_id != rubric_id:
            total_marks += existing_rubric.max_marks
            total_weightage += existing_rubric.weightage

    if total_marks > exam.max_marks:
        return jsonify({"message": "Total rubric marks exceed examination marks"}), 400

    if total_weightage > 100:
        return jsonify({"message": "Total weightage cannot exceed 100"}), 400

    rubric.criterion_name = criterion_name
    rubric.max_marks = max_marks
    rubric.weightage = weightage
    rubric.description = description

    db.session.commit()
    clear_cache()

    return jsonify({"message": "Rubric updated successfully"}), 200

@app.route('/api/admin/rubrics/<int:rubric_id>', methods=['DELETE'])
@jwt_required()
def delete_rubric(rubric_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    rubric = db.session.get(ExaminationRubric, rubric_id)

    if rubric is None:
        return jsonify({"message": "Rubric not found"}), 404

    for existing_rubric in rubric.examination.rubrics:

        if existing_rubric.evaluation_scores:
            return jsonify({"message": "Evaluation has already started"}), 409

    db.session.delete(rubric)
    db.session.commit()
    clear_cache()

    return jsonify({"message": "Rubric deleted successfully"}), 200


@app.route('/api/admin/examiners', methods=['POST'])
@jwt_required()
def create_examiner():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    contact_details = data.get("contact_details")
    department = data.get("department")

    if (not isinstance(name, str) or
        not isinstance(email, str) or
        not isinstance(password, str) or
        not isinstance(contact_details, str) or
        not isinstance(department, str)):

        return jsonify({"message": "Invalid data types"}), 400

    name = name.strip()
    email = email.strip().lower()
    contact_details = contact_details.strip()
    department = department.strip()

    if not name or not email or not password.strip() or not contact_details or not department:
        return jsonify({"message": "All fields are required"}), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"message": "Invalid email address"}), 400

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({"message": "Email already registered"}), 400

    new_user = User(
        name=name,
        email=email,
        password=generate_password_hash(password, method="pbkdf2:sha256"),
        role="Examiner"
    )

    try:

        db.session.add(new_user)
        db.session.flush()

        new_examiner = ExaminerProfile(
            user_id=new_user.user_id,
            contact_details=contact_details,
            department=department,
            status="Pending"
        )

        db.session.add(new_examiner)
        db.session.flush()

    except IntegrityError:

        db.session.rollback()

        return jsonify({
            "message": "Examiner account already exists or has conflicting details"
        }), 409

    except SQLAlchemyError:

        db.session.rollback()

        return jsonify({
            "message": "Database error. Examiner account was not created."
        }), 500

    try:

        send_examiner_credentials(name, email, password)

    except (OSError, smtplib.SMTPException, ValueError, BadHeaderError):

        db.session.rollback()

        return jsonify({
            "message": "Email delivery could not be confirmed. Examiner account was not created."
        }), 503

    try:

        db.session.commit()

    except SQLAlchemyError:

        db.session.rollback()

        return jsonify({
            "message": "Email submitted to SMTP, but account creation could not be confirmed. Check the examiner list before retrying."
        }), 500

    return jsonify({
        "message": "Examiner added successfully and credentials email submitted"
    }), 201


@app.route('/api/admin/examiners', methods=['GET'])
@jwt_required()
def view_examiners():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    all_examiners = ExaminerProfile.query.all()

    examiners = []

    for examiner in all_examiners:

        examiner_user = db.session.get(User, examiner.user_id)

        examiners.append({
            "examiner_id": examiner.examiner_id,
            "user_id": examiner.user_id,
            "name": examiner_user.name,
            "email": examiner_user.email,
            "contact_details": examiner.contact_details,
            "department": examiner.department,
            "status": examiner.status
        })

    return jsonify(examiners), 200

@app.route('/api/admin/examiners/<int:examiner_id>/deactivate', methods=['PUT'])
@jwt_required()
def deactivate_examiner(examiner_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    examiner = db.session.get(ExaminerProfile, examiner_id)

    if examiner is None:
        return jsonify({"message": "Examiner not found"}), 404

    examiner.status = "Deactivated"

    db.session.commit()
    clear_cache()

    return jsonify({"message": "Examiner deactivated successfully"}), 200

@app.route('/api/admin/examiners/<int:examiner_id>/approve', methods=['PUT'])
@jwt_required()
def approve_examiner(examiner_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    examiner = db.session.get(ExaminerProfile, examiner_id)

    if examiner is None:
        return jsonify({"message": "Examiner not found"}), 404

    examiner.status = "Approved"

    db.session.commit()
    clear_cache()

    return jsonify({"message": "Examiner approved successfully"}), 200

@app.route('/api/admin/examinations/<int:exam_id>/assign-examiner', methods=['PUT'])
@jwt_required()
def assign_examiner(exam_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        return jsonify({"message": "Examination not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    examiner_id = data.get("examiner_id")

    if type(examiner_id) != int:
        return jsonify({"message": "Invalid examiner ID"}), 400

    examiner = db.session.get(ExaminerProfile, examiner_id)

    if examiner is None:
        return jsonify({"message": "Examiner not found"}), 404

    if examiner.status != "Approved":
        return jsonify({"message": "Only approved examiners can be assigned"}), 400

    if exam.status == "Completed":
        return jsonify({"message": "Examination is already completed"}), 409

    if exam.examiner_id != examiner_id:

        slots_to_transfer = []

        for slot in exam.slots:

            if slot.status in ["Completed", "Cancelled"]:
                continue

            for booking in slot.bookings:

                evaluation = Evaluation.query.filter_by(
                booking_id=booking.booking_id
                ).first()

                if evaluation or booking.status == "Completed":
                    return jsonify({"message": "Slot contains completed examinations or evaluations"}), 409

            for existing_slot in examiner.slots:

                if existing_slot.status in ["Completed", "Cancelled"]:
                    continue

                if existing_slot.slot_id == slot.slot_id:
                    continue

                if (existing_slot.date == slot.date and
                slot.start_time < existing_slot.end_time and
                slot.end_time > existing_slot.start_time):

                    return jsonify({"message": "Selected examiner has a scheduling conflict"}), 409

            slots_to_transfer.append(slot)

        for slot in slots_to_transfer:
            slot.examiner_id = examiner_id

    exam.examiner_id = examiner_id

    db.session.commit()
    clear_cache()

    return jsonify({"message": "Examiner assigned successfully"}), 200

@app.route('/api/admin/examinations/<int:exam_id>/timeline', methods=['PUT'])
@jwt_required()
def manage_timeline(exam_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    update_examination_statuses()

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        return jsonify({"message": "Examination not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    action = data.get("action")

    if exam.status == "Completed":
        return jsonify({"message": "Examination is already completed"}), 409

    today = datetime.today().date()

    if action == "open_slot_creation":

        if not (exam.slot_creation_start_date <= today <= exam.slot_creation_end_date):
            return jsonify({
                "message": "Outside the slot creation period"
            }), 400

        exam.status = "Slot Creation"

    elif action == "close_slot_creation":

        if exam.status != "Slot Creation":
            return jsonify({
                "message": "Slot creation is not open"
            }), 400

        exam.status = "Closed"

    elif action == "open_booking":

        if not (exam.slot_booking_start_date <= today <= exam.slot_booking_end_date):
            return jsonify({
                "message": "Outside the slot booking period"
            }), 400

        exam.status = "Booking Open"

    elif action == "close_booking":

        if exam.status != "Booking Open":
            return jsonify({
                "message": "Student booking is not open"
            }), 400

        exam.status = "Closed"

    else:
        return jsonify({"message": "Invalid action"}), 400

    db.session.commit()
    clear_cache()

    return jsonify({
        "message": "Examination status updated successfully",
        "status": exam.status
    }), 200

@app.route('/api/admin/examinations/<int:exam_id>/publish', methods=['PUT'])
@jwt_required()
def publish_results(exam_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        return jsonify({"message": "Examination not found"}), 404

    if exam.status != "Completed":
        return jsonify({
            "message": "Examination must be completed before publishing results"
        }), 400

    evaluations = []

    for slot in exam.slots:

        for booking in slot.bookings:

            if booking.status == "Cancelled":
                continue

            evaluation = Evaluation.query.filter_by(
                booking_id=booking.booking_id
            ).first()

            if evaluation is None or evaluation.status not in ["Completed", "Published"]:
                return jsonify({
                    "message": "Some evaluations are pending"
                }), 400

            evaluations.append(evaluation)

    if not evaluations:
        return jsonify({"message": "No results available to publish"}), 400

    for evaluation in evaluations:
        evaluation.status = "Published"

    db.session.commit()
    clear_cache()

    return jsonify({
        "message": "Results published successfully"
    }), 200

@app.route('/api/admin/students', methods=['GET'])
@jwt_required()
def view_students():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    all_students = User.query.filter_by(role="Student").all()

    students = []

    for student in all_students:

        students.append({
            "student_id": student.user_id,
            "name": student.name,
            "email": student.email
        })

    return jsonify(students), 200

@app.route('/api/admin/students/<int:student_id>/history', methods=['GET'])
@jwt_required()
def view_student_history(student_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    student = db.session.get(User, student_id)

    if student is None or student.role != "Student":
        return jsonify({"message": "Student not found"}), 404

    history = []

    for booking in student.bookings:

        slot = booking.slot
        exam = slot.examination

        examiner = db.session.get(ExaminerProfile, slot.examiner_id)
        examiner_user = db.session.get(User, examiner.user_id)

        history.append({
            "booking_id": booking.booking_id,
            "exam_id": exam.exam_id,
            "exam_name": exam.exam_name,
            "course_name": exam.course.course_name,
            "examiner_name": examiner_user.name,
            "slot_id": slot.slot_id,
            "date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
            "booking_date": booking.booking_date.isoformat(),
            "status": booking.status
        })

    return jsonify({
        "student_id": student.user_id,
        "student_name": student.name,
        "history": history
    }), 200

@app.route('/api/admin/slots', methods=['GET'])
@jwt_required()
def view_slots():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    cache_key = "emp:admin:slots"

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return jsonify(cached_data), 200

    all_slots = ExaminationSlot.query.all()

    slots = []

    for slot in all_slots:

        exam = slot.examination
        examiner = slot.examiner

        examiner_user = db.session.get(User, examiner.user_id)

        slots.append({
            "slot_id": slot.slot_id,
            "exam_id": slot.exam_id,
            "exam_name": exam.exam_name,
            "course_name": exam.course.course_name,
            "examiner_id": slot.examiner_id,
            "examiner_name": examiner_user.name,
            "date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
            "capacity": slot.capacity,
            "available_seats": slot.available_seats,
            "status": slot.status,
            "meeting_link": slot.meeting_link
        })

    set_cache(cache_key, slots)

    return jsonify(slots), 200

@app.route('/api/admin/slots/<int:slot_id>/reschedule', methods=['PUT'])
@jwt_required()
def reschedule_slot(slot_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    slot = db.session.get(ExaminationSlot, slot_id)

    if slot is None:
        return jsonify({"message": "Slot not found"}), 404

    if slot.status in ["Completed", "Cancelled"]:
        return jsonify({"message": "Cannot reschedule this slot"}), 409

    if slot.examination.status == "Completed":
        return jsonify({"message": "Examination is already completed"}), 409

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    date = data.get("date")
    start_time = data.get("start_time")
    end_time = data.get("end_time")

    if (not isinstance(date, str) or
        not isinstance(start_time, str) or
        not isinstance(end_time, str)):

        return jsonify({"message": "Invalid data types"}), 400

    try:
        date = datetime.strptime(date, "%Y-%m-%d").date()
        start_time = datetime.strptime(start_time, "%H:%M").time()
        end_time = datetime.strptime(end_time, "%H:%M").time()

    except ValueError:
        return jsonify({"message": "Invalid date or time"}), 400

    if date < datetime.today().date():
        return jsonify({"message": "Cannot reschedule to a past date"}), 400

    if start_time >= end_time:
        return jsonify({"message": "Invalid slot timing"}), 400

    if datetime.combine(date, start_time) <= datetime.now():
        return jsonify({"message": "Slot start time must be in the future" }), 400

    if date <= slot.examination.slot_booking_end_date:
        return jsonify({"message": "Slot date must be after the booking period"}), 400

    slot_duration = (
    datetime.combine(date, end_time) -
    datetime.combine(date, start_time)
    ).total_seconds() / 60

    if slot_duration < slot.examination.duration:
        return jsonify({"message": "Slot duration cannot be shorter than examination duration" }), 400

    for booking in slot.bookings:

        evaluation = Evaluation.query.filter_by(
            booking_id=booking.booking_id
        ).first()

        if evaluation or booking.status == "Completed":
            return jsonify({
                "message": "Slot contains completed bookings or evaluations"
            }), 409

    for existing_slot in slot.examiner.slots:

        if existing_slot.slot_id == slot_id:
            continue

        if existing_slot.status in ["Completed", "Cancelled"]:
            continue

        if (existing_slot.date == date and
            start_time < existing_slot.end_time and
            end_time > existing_slot.start_time):

            return jsonify({
                "message": "Examiner has a scheduling conflict"
            }), 409

    slot.date = date
    slot.start_time = start_time
    slot.end_time = end_time

    db.session.commit()
    clear_cache()

    return jsonify({"message": "Slot rescheduled successfully"}), 200

@app.route('/api/admin/bookings', methods=['GET'])
@jwt_required()
def view_bookings():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    all_bookings = Booking.query.all()

    bookings = []

    for booking in all_bookings:

        student = booking.student
        slot = booking.slot
        exam = slot.examination
        examiner = slot.examiner

        examiner_user = db.session.get(User, examiner.user_id)

        bookings.append({
            "booking_id": booking.booking_id,
            "student_id": booking.student_id,
            "student_name": student.name,
            "slot_id": slot.slot_id,
            "exam_id": exam.exam_id,
            "exam_name": exam.exam_name,
            "course_name": exam.course.course_name,
            "examiner_name": examiner_user.name,
            "date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
            "booking_date": booking.booking_date.isoformat(),
            "status": booking.status
        })

    return jsonify(bookings), 200

@app.route('/api/admin/bookings/<int:booking_id>/reschedule', methods=['PUT'])
@jwt_required()
def reschedule_booking(booking_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Admin":
        return jsonify({"message": "Access denied"}), 403

    booking = db.session.get(Booking, booking_id)

    if booking is None:
        return jsonify({"message": "Booking not found"}), 404

    if booking.status != "Booked":
        return jsonify({"message": "Only active bookings can be rescheduled"}), 409

    evaluation = Evaluation.query.filter_by(
        booking_id=booking_id
    ).first()

    if evaluation:
        return jsonify({"message": "Booking has already been evaluated"}), 409

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    new_slot_id = data.get("slot_id")

    if type(new_slot_id) != int:
        return jsonify({"message": "Invalid slot ID"}), 400

    old_slot = booking.slot

    new_slot = db.session.get(ExaminationSlot, new_slot_id)

    if new_slot is None:
        return jsonify({"message": "Slot not found"}), 404

    if old_slot.slot_id == new_slot_id:
        return jsonify({"message": "Select a different slot"}), 400

    if old_slot.exam_id != new_slot.exam_id:
        return jsonify({"message": "Select a slot of the same examination"}), 400

    if new_slot.examination.status == "Completed":
        return jsonify({"message": "Examination is already completed"}), 409

    if new_slot.status != "Available" or new_slot.available_seats <= 0:
        return jsonify({"message": "Selected slot is not available"}), 409

    if new_slot.examiner.status != "Approved":
        return jsonify({"message": "Selected examiner is not active"}), 409

    if datetime.combine(new_slot.date, new_slot.start_time) <= datetime.now():
        return jsonify({"message": "Selected slot has already started or expired"}), 400

    if old_slot.available_seats >= old_slot.capacity:
        return jsonify({"message": "Invalid seat availability in original slot"}), 409

    old_slot.available_seats += 1

    if old_slot.status == "Full":
        old_slot.status = "Available"

    new_slot.available_seats -= 1

    if new_slot.available_seats == 0:
        new_slot.status = "Full"

    booking.slot_id = new_slot_id

    db.session.commit()
    clear_cache()

    return jsonify({"message": "Booking rescheduled successfully"}), 200

@app.route('/api/examiner/examinations', methods=['GET'])
@jwt_required()
def examiner_examinations():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    update_examination_statuses()

    all_exams = Examination.query.filter_by(
        examiner_id=examiner.examiner_id
    ).all()

    examinations = []

    for exam in all_exams:
        examinations.append({
            "exam_id": exam.exam_id,
            "course_id": exam.course_id,
            "course_name": exam.course.course_name,
            "exam_name": exam.exam_name,
            "exam_type": exam.exam_type,
            "duration": exam.duration,
            "max_marks": exam.max_marks,
            "slot_creation_start_date": exam.slot_creation_start_date.isoformat(),
            "slot_creation_end_date": exam.slot_creation_end_date.isoformat(),
            "slot_booking_start_date": exam.slot_booking_start_date.isoformat(),
            "slot_booking_end_date": exam.slot_booking_end_date.isoformat(),
            "status": exam.status
        })

    return jsonify(examinations), 200

@app.route('/api/examiner/slots', methods=['POST'])
@jwt_required()
def examiner_create_slot():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    exam_id = data.get("exam_id")

    if type(exam_id) != int or exam_id <= 0:
        return jsonify({"message": "Invalid examination ID"}), 400

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        return jsonify({"message": "Examination not found"}), 404

    if exam.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    today = date.today()

    if today < exam.slot_creation_start_date or today > exam.slot_creation_end_date:
        return jsonify({"message": "Slot creation period is not open"}), 400

    if exam.status != "Slot Creation":
        return jsonify({"message": "Slot creation is not allowed"}), 400

    slot_date = data.get("slot_date")
    start_time = data.get("start_time")
    end_time = data.get("end_time")
    max_capacity = data.get("max_capacity")
    meeting_link = data.get("meeting_link")

    if not slot_date or not start_time or not end_time or max_capacity is None:
        return jsonify({"message": "All required fields must be provided"}), 400

    if type(max_capacity) != int:
        return jsonify({"message": "Capacity must be an integer"}), 400

    try:
        slot_date = datetime.strptime(slot_date, "%Y-%m-%d").date()
        start_time = datetime.strptime(start_time, "%H:%M").time()
        end_time = datetime.strptime(end_time, "%H:%M").time()

    except (ValueError, TypeError):
        return jsonify({"message": "Invalid date or time"}), 400

    if slot_date < today:
        return jsonify({"message": "Slot date cannot be in the past"}), 400

    if end_time <= start_time:
        return jsonify({"message": "End time must be after start time"}), 400

    if max_capacity <= 0:
        return jsonify({"message": "Capacity must be greater than zero"}), 400

    if slot_date <= exam.slot_booking_end_date:
        return jsonify({
            "message": "Slot date must be after the booking period"
        }), 400

    slot_duration = (
        datetime.combine(slot_date, end_time) -
        datetime.combine(slot_date, start_time)
    ).total_seconds() / 60

    if slot_duration < exam.duration:
        return jsonify({
            "message": "Slot duration cannot be shorter than examination duration"
        }), 400

    overlapping_slot = ExaminationSlot.query.filter(
        ExaminationSlot.examiner_id == examiner.examiner_id,
        ExaminationSlot.date == slot_date,
        ExaminationSlot.start_time < end_time,
        ExaminationSlot.end_time > start_time,
        ExaminationSlot.status != "Cancelled"
    ).first()

    if overlapping_slot is not None:
        return jsonify({"message": "Slot overlaps with an existing slot"}), 409

    if meeting_link is not None:
        if not isinstance(meeting_link, str) or len(meeting_link) > 300:
            return jsonify({"message": "Invalid meeting link"}), 400

        meeting_link = meeting_link.strip()

    new_slot = ExaminationSlot(
        exam_id=exam.exam_id,
        examiner_id=examiner.examiner_id,
        date=slot_date,
        start_time=start_time,
        end_time=end_time,
        capacity=max_capacity,
        available_seats=max_capacity,
        status="Available",
        meeting_link=meeting_link
    )

    db.session.add(new_slot)
    db.session.commit()
    clear_cache()

    return jsonify({
        "message": "Slot created successfully",
        "slot_id": new_slot.slot_id
    }), 201

@app.route('/api/examiner/slots', methods=['GET'])
@jwt_required()
def examiner_get_slots():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    all_slots = ExaminationSlot.query.filter_by(
        examiner_id=examiner.examiner_id
    ).all()

    slots = []

    for slot in all_slots:
        slots.append({
            "slot_id": slot.slot_id,
            "exam_id": slot.exam_id,
            "exam_name": slot.examination.exam_name,
            "course_name": slot.examination.course.course_name,
            "slot_date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
            "max_capacity": slot.capacity,
            "available_seats": slot.available_seats,
            "status": slot.status,
            "meeting_link": slot.meeting_link
        })

    return jsonify(slots), 200

@app.route('/api/examiner/slots/<int:slot_id>', methods=['PUT'])
@jwt_required()
def examiner_edit_slot(slot_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    slot = db.session.get(ExaminationSlot, slot_id)

    if slot is None:
        return jsonify({"message": "Slot not found"}), 404

    if slot.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    exam = slot.examination

    if exam.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    today = date.today()

    if today >= exam.slot_booking_start_date:
        return jsonify({
            "message": "Slot cannot be edited after booking starts"
        }), 400

    if exam.status in ["Booking Open", "Completed"]:
        return jsonify({"message": "Slot editing is not allowed"}), 400

    if slot.status in ["Cancelled", "Completed"]:
        return jsonify({"message": "Slot editing is not allowed"}), 400

    existing_booking = Booking.query.filter_by(
        slot_id=slot.slot_id
    ).first()

    if existing_booking is not None:
        return jsonify({
            "message": "Slot already has booking records"
        }), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    slot_date = data.get("slot_date")
    start_time = data.get("start_time")
    end_time = data.get("end_time")
    max_capacity = data.get("max_capacity")
    meeting_link = data.get("meeting_link")

    if not slot_date or not start_time or not end_time or max_capacity is None:
        return jsonify({
            "message": "All required fields must be provided"
        }), 400

    if type(max_capacity) != int or max_capacity <= 0:
        return jsonify({
            "message": "Capacity must be a positive integer"
        }), 400

    try:
        slot_date = datetime.strptime(slot_date, "%Y-%m-%d").date()
        start_time = datetime.strptime(start_time, "%H:%M").time()
        end_time = datetime.strptime(end_time, "%H:%M").time()

    except (ValueError, TypeError):
        return jsonify({"message": "Invalid date or time"}), 400

    if slot_date < today:
        return jsonify({
            "message": "Slot date cannot be in the past"
        }), 400

    if end_time <= start_time:
        return jsonify({
            "message": "End time must be after start time"
        }), 400

    if slot_date <= exam.slot_booking_end_date:
        return jsonify({
            "message": "Slot date must be after the booking period"
        }), 400

    slot_duration = (
        datetime.combine(slot_date, end_time) -
        datetime.combine(slot_date, start_time)
    ).total_seconds() / 60

    if slot_duration < exam.duration:
        return jsonify({
            "message": "Slot duration cannot be shorter than examination duration"
        }), 400

    overlapping_slot = ExaminationSlot.query.filter(
        ExaminationSlot.examiner_id == examiner.examiner_id,
        ExaminationSlot.slot_id != slot.slot_id,
        ExaminationSlot.date == slot_date,
        ExaminationSlot.start_time < end_time,
        ExaminationSlot.end_time > start_time,
        ExaminationSlot.status != "Cancelled"
    ).first()

    if overlapping_slot is not None:
        return jsonify({
            "message": "Slot overlaps with an existing slot"
        }), 409

    if meeting_link is not None:
        if not isinstance(meeting_link, str) or len(meeting_link) > 300:
            return jsonify({"message": "Invalid meeting link"}), 400

        meeting_link = meeting_link.strip()

    slot.date = slot_date
    slot.start_time = start_time
    slot.end_time = end_time
    slot.capacity = max_capacity
    slot.available_seats = max_capacity
    slot.meeting_link = meeting_link
    slot.status = "Available"

    db.session.commit()
    clear_cache()

    return jsonify({"message": "Slot updated successfully"}), 200

@app.route('/api/examiner/slots/<int:slot_id>', methods=['DELETE'])
@jwt_required()
def examiner_delete_slot(slot_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    slot = db.session.get(ExaminationSlot, slot_id)

    if slot is None:
        return jsonify({"message": "Slot not found"}), 404

    if slot.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    exam = slot.examination

    if exam.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    today = date.today()

    if today >= exam.slot_booking_start_date:
        return jsonify({
            "message": "Slot cannot be deleted after booking starts"
        }), 400

    if exam.status in ["Booking Open", "Completed"]:
        return jsonify({"message": "Slot deletion is not allowed"}), 400

    if slot.status in ["Cancelled", "Completed"]:
        return jsonify({"message": "Slot deletion is not allowed"}), 400

    existing_booking = Booking.query.filter_by(
        slot_id=slot.slot_id
    ).first()

    if existing_booking is not None:
        return jsonify({
            "message": "Slot cannot be deleted because booking records exist"
        }), 400

    db.session.delete(slot)
    db.session.commit()
    clear_cache()

    return jsonify({"message": "Slot deleted successfully"}), 200

@app.route('/api/examiner/bookings', methods=['GET'])
@jwt_required()
def examiner_bookings():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    all_slots = ExaminationSlot.query.filter_by(
        examiner_id=examiner.examiner_id
    ).all()

    slot_ids = []

    for slot in all_slots:
        slot_ids.append(slot.slot_id)

    all_bookings = Booking.query.filter(
        Booking.slot_id.in_(slot_ids),
        Booking.status != "Cancelled"
    ).all()

    bookings = []

    for booking in all_bookings:

        evaluated = Evaluation.query.filter(
            Evaluation.booking_id == booking.booking_id,
            Evaluation.status.in_(["Completed", "Published"])
        ).first()

        bookings.append({
            "booking_id": booking.booking_id,
            "student_id": booking.student_id,
            "student_name": booking.student.name,
            "student_email": booking.student.email,
            "exam_id": booking.slot.exam_id,
            "exam_name": booking.slot.examination.exam_name,
            "course_name": booking.slot.examination.course.course_name,
            "slot_id": booking.slot_id,
            "slot_date": booking.slot.date.isoformat(),
            "start_time": booking.slot.start_time.strftime("%H:%M"),
            "end_time": booking.slot.end_time.strftime("%H:%M"),
            "booking_date": booking.booking_date.isoformat(),
            "booking_status": booking.status,
            "slot_status": booking.slot.status,
            "evaluation_status": "Completed" if evaluated else "Pending"
        })

    return jsonify(bookings), 200

@app.route('/api/examiner/evaluations/<int:booking_id>', methods=['GET'])
@jwt_required()
def examiner_get_evaluation(booking_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    booking = db.session.get(Booking, booking_id)

    if booking is None:
        return jsonify({"message": "Booking not found"}), 404

    slot = booking.slot
    exam = slot.examination

    if slot.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    if booking.status == "Cancelled":
        return jsonify({
            "message": "Cancelled bookings cannot be evaluated"
        }), 400

    rubrics = []

    for rubric in exam.rubrics:
        rubrics.append({
            "rubric_id": rubric.rubric_id,
            "criterion_name": rubric.criterion_name,
            "max_marks": rubric.max_marks,
            "weightage": rubric.weightage,
            "description": rubric.description
        })

    evaluation = Evaluation.query.filter_by(
        booking_id=booking.booking_id
    ).first()

    evaluation_details = None

    if evaluation is not None:

        scores = []

        for score in evaluation.scores:
            scores.append({
                "rubric_id": score.rubric_id,
                "marks_obtained": score.marks_obtained
            })

        evaluation_details = {
            "evaluation_id": evaluation.evaluation_id,
            "total_marks": evaluation.total_marks,
            "remarks": evaluation.remarks,
            "status": evaluation.status,
            "scores": scores
        }

    return jsonify({
        "booking_id": booking.booking_id,
        "student_name": booking.student.name,
        "exam_name": exam.exam_name,
        "max_marks": exam.max_marks,
        "slot_status": slot.status,
        "rubrics": rubrics,
        "evaluation": evaluation_details
    }), 200

@app.route('/api/examiner/evaluations/<int:booking_id>', methods=['POST'])
@jwt_required()
def examiner_submit_evaluation(booking_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    booking = db.session.get(Booking, booking_id)

    if booking is None:
        return jsonify({"message": "Booking not found"}), 404

    slot = booking.slot
    exam = slot.examination

    if slot.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    if booking.status == "Cancelled":
        return jsonify({
            "message": "Cancelled bookings cannot be evaluated"
        }), 400

    if slot.status != "Completed":
        return jsonify({
            "message": "Slot must be completed before evaluation"
        }), 400

    existing_evaluation = Evaluation.query.filter_by(
        booking_id=booking.booking_id
    ).first()

    if existing_evaluation is not None:

        if existing_evaluation.examiner_id != examiner.examiner_id:
            return jsonify({"message": "Access denied"}), 403

        if existing_evaluation.status != "Completed":
            return jsonify({
                "message": "Published evaluations cannot be modified"
            }), 409

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    scores = data.get("scores")
    remarks = data.get("remarks", "")

    if not isinstance(scores, list) or not scores:
        return jsonify({"message": "Rubric scores are required"}), 400

    if not isinstance(remarks, str) or len(remarks) > 100:
        return jsonify({
            "message": "Remarks cannot exceed 100 characters"
        }), 400

    rubrics = exam.rubrics

    if not rubrics:
        return jsonify({
            "message": "No rubrics defined for this examination"
        }), 400

    if len(scores) != len(rubrics):
        return jsonify({
            "message": "Marks must be provided for every rubric"
        }), 400

    total_marks = 0
    submitted_rubric_ids = []
    validated_scores = []

    for score in scores:

        if not isinstance(score, dict):
            return jsonify({"message": "Invalid score data"}), 400

        rubric_id = score.get("rubric_id")
        marks = score.get("marks_obtained")

        if type(rubric_id) != int:
            return jsonify({"message": "Invalid rubric ID"}), 400

        rubric = ExaminationRubric.query.filter_by(
            rubric_id=rubric_id,
            exam_id=exam.exam_id
        ).first()

        if rubric is None:
            return jsonify({"message": "Invalid rubric"}), 400

        if rubric_id in submitted_rubric_ids:
            return jsonify({
                "message": "Duplicate rubric score"
            }), 400

        if type(marks) != int:
            return jsonify({
                "message": "Marks must be integers"
            }), 400

        if marks < 0 or marks > rubric.max_marks:
            return jsonify({
                "message": "Invalid marks for " + rubric.criterion_name
            }), 400

        submitted_rubric_ids.append(rubric_id)

        total_marks += marks

        validated_scores.append({
            "rubric_id": rubric_id,
            "marks_obtained": marks
        })

    if total_marks > exam.max_marks:
        return jsonify({
            "message": "Total marks exceed examination maximum marks"
        }), 400

    if existing_evaluation is not None:

        existing_scores = {
            score.rubric_id: score
            for score in existing_evaluation.scores
        }

        if set(existing_scores) != set(submitted_rubric_ids):
            return jsonify({
                "message": "Existing rubric scores are inconsistent"
            }), 409

        for score in validated_scores:

            existing_scores[score["rubric_id"]].marks_obtained = (
                score["marks_obtained"]
            )

        existing_evaluation.total_marks = total_marks
        existing_evaluation.remarks = remarks.strip()

        db.session.commit()

        return jsonify({
            "message": "Evaluation updated successfully",
            "evaluation_id": existing_evaluation.evaluation_id,
            "total_marks": total_marks
        }), 200

    # Create a new evaluation

    new_evaluation = Evaluation(
        booking_id=booking.booking_id,
        examiner_id=examiner.examiner_id,
        student_id=booking.student_id,
        total_marks=total_marks,
        remarks=remarks.strip(),
        evaluation_date=datetime.now(),
        status="Completed"
    )

    db.session.add(new_evaluation)
    db.session.flush()

    for score in validated_scores:

        new_score = EvaluationScore(
            evaluation_id=new_evaluation.evaluation_id,
            rubric_id=score["rubric_id"],
            marks_obtained=score["marks_obtained"]
        )

        db.session.add(new_score)

    booking.status = "Completed"

    db.session.commit()

    return jsonify({
        "message": "Evaluation submitted successfully",
        "evaluation_id": new_evaluation.evaluation_id,
        "total_marks": total_marks
    }), 201

@app.route('/api/examiner/slots/<int:slot_id>/complete', methods=['PUT'])
@jwt_required()
def examiner_complete_slot(slot_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    slot = db.session.get(ExaminationSlot, slot_id)

    if slot is None:
        return jsonify({"message": "Slot not found"}), 404

    if slot.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    exam = slot.examination

    if exam.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    if exam.status == "Completed":
        return jsonify({
            "message": "Examination is already completed"
        }), 400

    if slot.status in ["Completed", "Cancelled"]:
        return jsonify({
            "message": "Slot cannot be marked as completed"
        }), 400

    slot_end = datetime.combine(slot.date, slot.end_time)

    if datetime.now() < slot_end:
        return jsonify({
            "message": "Slot cannot be completed before its end time"
        }), 400

    slot.status = "Completed"

    db.session.commit()
    clear_cache()

    return jsonify({
        "message": "Slot marked as completed successfully"
    }), 200

@app.route('/api/examiner/examinations/<int:exam_id>/complete', methods=['PUT'])
@jwt_required()
def examiner_complete_examination(exam_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Examiner":
        return jsonify({"message": "Access denied"}), 403

    update_examination_statuses()

    examiner = ExaminerProfile.query.filter_by(
        user_id=user.user_id
    ).first()

    if examiner is None:
        return jsonify({"message": "Examiner profile not found"}), 403

    if examiner.status != "Approved":
        return jsonify({"message": "Access denied"}), 403

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        return jsonify({"message": "Examination not found"}), 404

    if exam.examiner_id != examiner.examiner_id:
        return jsonify({"message": "Access denied"}), 403

    if exam.status == "Completed":
        return jsonify({
            "message": "Examination is already completed"
        }), 400

    if date.today() <= exam.slot_booking_end_date:
        return jsonify({
            "message": "Booking period has not ended"
        }), 400

    if exam.status != "Closed":
        return jsonify({
            "message": "Examination must be closed before completion"
        }), 400

    if not exam.slots:
        return jsonify({
            "message": "No slots exist for this examination"
        }), 400

    completed_slots = 0

    for slot in exam.slots:

        if slot.status not in ["Completed", "Cancelled"]:
            return jsonify({
                "message": "All active slots must be completed first"
            }), 400

        if slot.status == "Completed":
            completed_slots += 1

        for booking in slot.bookings:

            if booking.status == "Cancelled":
                continue

            evaluation = Evaluation.query.filter(
                Evaluation.booking_id == booking.booking_id,
                Evaluation.status.in_(["Completed", "Published"])
            ).first()

            if evaluation is None:
                return jsonify({
                    "message": "Some student evaluations are pending"
                }), 400

    if completed_slots == 0:
        return jsonify({
            "message": "At least one slot must be completed"
        }), 400

    exam.status = "Completed"

    db.session.commit()
    clear_cache()

    return jsonify({
        "message": "Examination marked as completed successfully"
    }), 200

@app.route('/api/student/profile', methods=['GET', 'PUT'])
@jwt_required()
def student_profile():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Student":
        return jsonify({"message": "Access denied"}), 403

    if request.method == "GET":
        return jsonify({
            "name": user.name,
            "email": user.email
        }), 200

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    name = data.get("name")
    email = data.get("email")

    if not isinstance(name, str) or not isinstance(email, str):
        return jsonify({"message": "Invalid name or email"}), 400

    name = name.strip()
    email = email.strip().lower()

    if not name or not email:
        return jsonify({"message": "Name and email are required"}), 400

    if len(name) > 50 or len(email) > 100:
        return jsonify({"message": "Name or email is too long"}), 400

    if email.count("@") != 1 or not all(email.split("@")) or any(c.isspace() for c in email):
        return jsonify({"message": "Invalid email address"}), 400

    existing_user = User.query.filter_by(email=email).first()

    if existing_user and existing_user.user_id != user.user_id:
        return jsonify({"message": "Email already registered"}), 409

    user.name = name
    user.email = email

    db.session.commit()
    return jsonify({"message": "Profile updated successfully"}), 200

@app.route('/api/student/examinations', methods=['GET'])
@jwt_required()
def student_examinations():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Student":
        return jsonify({"message": "Access denied"}), 403

    today = date.today()
    now = datetime.now()

    cache_key = f"emp:student:examinations:{today.isoformat()}"

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        for exam in cached_data:
            exam["slots"] = [
                slot for slot in exam["slots"]
                if datetime.fromisoformat(
                    slot["date"] + "T" + slot["start_time"]
                ) > now
            ]

        return jsonify(cached_data), 200

    all_exams = Examination.query.filter(
        Examination.status == "Booking Open",
        Examination.slot_booking_start_date <= today,
        Examination.slot_booking_end_date >= today
    ).all()

    examinations = []

    for exam in all_exams:

        slots = []

        for slot in exam.slots:

            if slot.status not in ["Available", "Full"]:
                continue

            if slot.examiner.status != "Approved":
                continue

            if datetime.combine(slot.date, slot.start_time) <= now:
                continue

            examiner_user = db.session.get(
                User, slot.examiner.user_id
            )

            slots.append({
                "slot_id": slot.slot_id,
                "examiner_name": examiner_user.name,
                "date": slot.date.isoformat(),
                "start_time": slot.start_time.strftime("%H:%M"),
                "end_time": slot.end_time.strftime("%H:%M"),
                "available_seats": slot.available_seats,
                "status": slot.status
            })

        examinations.append({
            "exam_id": exam.exam_id,
            "exam_name": exam.exam_name,
            "course_name": exam.course.course_name,
            "course_code": exam.course.course_code,
            "exam_type": exam.exam_type,
            "duration": exam.duration,
            "max_marks": exam.max_marks,
            "slot_booking_start_date": exam.slot_booking_start_date.isoformat(),
            "slot_booking_end_date": exam.slot_booking_end_date.isoformat(),
            "status": exam.status,
            "slots": slots
        })

    set_cache(cache_key, examinations, ttl=30)

    return jsonify(examinations), 200

@app.route('/api/student/bookings', methods=['POST'])
@jwt_required()
def student_book_slot():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Student":
        return jsonify({"message": "Access denied"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"message": "Invalid request data"}), 400

    exam_id = data.get("exam_id")
    slot_id = data.get("slot_id")

    if type(exam_id) != int or type(slot_id) != int:
        return jsonify({"message": "Invalid examination or slot ID"}), 400

    exam = db.session.get(Examination, exam_id)
    slot = db.session.get(ExaminationSlot, slot_id)

    if exam is None or slot is None:
        return jsonify({"message": "Examination or slot not found"}), 404

    if slot.exam_id != exam_id:
        return jsonify({"message": "Slot does not belong to this examination"}), 400

    today = date.today()

    if exam.status != "Booking Open":
        return jsonify({"message": "Booking is closed"}), 409

    if not exam.slot_booking_start_date <= today <= exam.slot_booking_end_date:
        return jsonify({"message": "Outside the booking period"}), 409

    if slot.status != "Available" or slot.available_seats <= 0:
        return jsonify({"message": "Slot is not available"}), 409

    if slot.examiner.status != "Approved":
        return jsonify({"message": "Examiner is not active"}), 409

    if datetime.combine(slot.date, slot.start_time) <= datetime.now():
        return jsonify({"message": "Slot has already started"}), 409

    existing_booking = Booking.query.join(ExaminationSlot).filter(
        Booking.student_id == user.user_id,
        ExaminationSlot.exam_id == exam_id,
        Booking.status != "Cancelled"
    ).first()

    if existing_booking is not None:
        return jsonify({
            "message": "You have already booked this examination"
        }), 409

    new_booking = Booking(
        student_id=user.user_id,
        slot_id=slot.slot_id,
        booking_date=datetime.now(),
        status="Booked"
    )

    db.session.add(new_booking)

    slot.available_seats -= 1

    if slot.available_seats == 0:
        slot.status = "Full"

    db.session.commit()
    clear_cache()

    return jsonify({
        "message": "Slot booked successfully"
    }), 201

@app.route('/api/student/bookings', methods=['GET'])
@jwt_required()
def student_get_bookings():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Student":
        return jsonify({"message": "Access denied"}), 403

    update_examination_statuses()

    all_bookings = Booking.query.filter_by(
        student_id=user.user_id
    ).order_by(Booking.booking_date.desc()).all()

    bookings = []
    today = date.today()
    now = datetime.now()

    for booking in all_bookings:

        slot = booking.slot
        exam = slot.examination

        examiner_user = db.session.get(
            User, slot.examiner.user_id
        )

        slot_start = datetime.combine(slot.date, slot.start_time)

        is_upcoming = (
            booking.status == "Booked"
            and slot_start > now
            and slot.status not in ["Cancelled", "Completed"]
            and exam.status != "Completed"
        )

        can_cancel = (
            is_upcoming
            and today <= exam.slot_booking_end_date
        )

        bookings.append({
            "booking_id": booking.booking_id,
            "exam_id": exam.exam_id,
            "exam_name": exam.exam_name,
            "course_name": exam.course.course_name,
            "examiner_name": examiner_user.name,
            "slot_date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
            "booking_date": booking.booking_date.isoformat(),
            "booking_deadline": exam.slot_booking_end_date.isoformat(),
            "booking_status": booking.status,
            "exam_status": exam.status,
            "is_upcoming": is_upcoming,
            "can_cancel": can_cancel
        })

    return jsonify(bookings), 200

@app.route('/api/student/bookings/<int:booking_id>/cancel', methods=['PUT'])
@jwt_required()
def student_cancel_booking(booking_id):

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Student":
        return jsonify({"message": "Access denied"}), 403

    booking = db.session.get(Booking, booking_id)

    if booking is None:
        return jsonify({"message": "Booking not found"}), 404

    if booking.student_id != user.user_id:
        return jsonify({"message": "Access denied"}), 403

    if booking.status != "Booked":
        return jsonify({"message": "Only active bookings can be cancelled"}), 409

    slot = booking.slot
    exam = slot.examination

    if date.today() > exam.slot_booking_end_date:
        return jsonify({"message": "Cancellation deadline has passed"}), 409

    if slot.status in ["Completed", "Cancelled"] or exam.status == "Completed":
        return jsonify({"message": "Booking cannot be cancelled"}), 409

    if datetime.combine(slot.date, slot.start_time) <= datetime.now():
        return jsonify({"message": "Examination slot has already started"}), 409

    if slot.available_seats >= slot.capacity:
        return jsonify({"message": "Invalid slot availability"}), 409

    booking.status = "Cancelled"

    slot.available_seats += 1

    if slot.status == "Full":
        slot.status = "Available"

    db.session.commit()
    clear_cache()

    return jsonify({
        "message": "Booking cancelled successfully"
    }), 200

@app.route('/api/student/results', methods=['GET'])
@jwt_required()
def student_results():

    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Student":
        return jsonify({"message": "Access denied"}), 403

    evaluations = Evaluation.query.join(Booking).filter(
        Evaluation.student_id == user.user_id,
        Booking.student_id == user.user_id,
        Booking.status != "Cancelled",
        Evaluation.status == "Published"
    ).all()

    results = []

    for evaluation in evaluations:

        booking = db.session.get(Booking, evaluation.booking_id)

        slot = booking.slot
        exam = slot.examination

        results.append({
            "evaluation_id": evaluation.evaluation_id,
            "exam_name": exam.exam_name,
            "course_name": exam.course.course_name,
            "exam_date": slot.date.isoformat(),
            "total_marks": evaluation.total_marks,
            "max_marks": exam.max_marks,
            "remarks": evaluation.remarks
        })

    return jsonify(results), 200

export_redis = Redis.from_url(
    "redis://127.0.0.1:6379/1",
    decode_responses=True
)

@app.route('/api/student/export', methods=['POST'])
@jwt_required()
def student_export():

    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Student":
        return jsonify({"message": "Access denied"}), 403

    task_id = str(uuid4())

    try:

        export_redis.setex(
            f"export_owner:{task_id}",
            86400,
            str(user_id)
        )

        export_exam_history.apply_async(
            args=[user_id],
            task_id=task_id
        )

    except Exception:

        app.logger.exception("Unable to queue CSV export")

        return jsonify({
            "message": "Unable to start export"
        }), 503

    return jsonify({
        "message": "Export started",
        "task_id": task_id
    }), 202


@app.route('/api/student/export/<task_id>', methods=['GET'])
@jwt_required()
def student_export_status(task_id):

    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)

    if user is None:
        return jsonify({"message": "User not found"}), 401

    if user.role != "Student":
        return jsonify({"message": "Access denied"}), 403

    try:

        owner = export_redis.get(
            f"export_owner:{task_id}"
        )

        if owner is None:
            return jsonify({
                "message": "Export not found or expired"
            }), 404

        if owner != str(user_id):
            return jsonify({
                "message": "Access denied"
            }), 403

        task = celery_app.AsyncResult(task_id)

        if task.state == "SUCCESS":

            response = jsonify({
                "status": "SUCCESS",
                "csv_data": task.result
            })

            response.headers["Cache-Control"] = "no-store"

            return response, 200

        if task.state in ["FAILURE", "REVOKED"]:
            return jsonify({
                "status": "FAILURE",
                "message": "CSV export failed"
            }), 200

        return jsonify({
            "status": task.state,
            "message": "Export in progress"
        }), 200

    except Exception:

        app.logger.exception("Unable to retrieve CSV export")

        return jsonify({
            "message": "Unable to retrieve export status"
        }), 503















