from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)

    bookings = db.relationship('Booking', backref='student')

class ExaminerProfile(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False, unique=True)
    examiner_id = db.Column(db.Integer, primary_key=True)
    contact_details = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(100), nullable=False)

    slots = db.relationship('ExaminationSlot', backref='examiner')
    examinations = db.relationship('Examination', backref='examiner')

class Course(db.Model):
    course_id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), nullable=False, unique=True)
    course_name = db.Column(db.String(100), nullable=False, unique=True )
    description = db.Column(db.String(200))
    status = db.Column(db.String(20), nullable=False, default="Active")

    examinations = db.relationship('Examination', backref='course')

class Examination(db.Model):
    exam_id = db.Column(db.Integer, primary_key=True)
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner_profile.examiner_id'), nullable=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.course_id'), nullable=False)
    exam_name = db.Column(db.String(100), nullable=False )
    exam_type = db.Column(db.String(30), nullable=False)
    duration = db.Column(db.Integer, nullable=False)
    max_marks = db.Column(db.Integer, nullable=False)
    slot_creation_start_date = db.Column(db.Date, nullable=False)
    slot_creation_end_date = db.Column(db.Date, nullable=False)
    slot_booking_start_date = db.Column(db.Date, nullable=False)
    slot_booking_end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Draft")

    rubrics = db.relationship('ExaminationRubric', backref='examination')
    slots = db.relationship('ExaminationSlot', backref='examination')

class ExaminationRubric(db.Model):
    rubric_id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('examination.exam_id'), nullable=False)
    criterion_name = db.Column(db.String(100), nullable=False )
    weightage = db.Column(db.Integer, nullable=False)
    max_marks = db.Column(db.Integer, nullable=False)
    description = db.Column(db.String(200))

    evaluation_scores = db.relationship('EvaluationScore', backref='rubric')

class ExaminationSlot(db.Model):
    slot_id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('examination.exam_id'), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner_profile.examiner_id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    available_seats = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Available")
    meeting_link = db.Column(db.String(300))

    bookings = db.relationship('Booking', backref='slot')

class Booking(db.Model):
    booking_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey('examination_slot.slot_id'), nullable=False)
    booking_date = db.Column(db.DateTime, nullable=False )
    status = db.Column(db.String(20), nullable=False, default='Booked')

class Evaluation(db.Model):
    evaluation_id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.booking_id'), nullable=False, unique=True)
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner_profile.examiner_id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    total_marks = db.Column(db.Integer, nullable=False)
    remarks = db.Column(db.String(100))
    evaluation_date = db.Column(db.DateTime, nullable=False )
    status = db.Column(db.String(20), nullable=False)

    scores = db.relationship('EvaluationScore', backref='evaluation')

class EvaluationScore(db.Model):
    score_id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey('evaluation.evaluation_id'), nullable=False)
    rubric_id = db.Column(db.Integer, db.ForeignKey('examination_rubric.rubric_id'), nullable=False)
    marks_obtained = db.Column(db.Integer, nullable=False)

    __table_args__ = (db.UniqueConstraint('evaluation_id','rubric_id',),)

    


