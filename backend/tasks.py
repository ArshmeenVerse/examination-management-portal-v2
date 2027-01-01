
from celery_config import celery_app
from datetime import datetime, timedelta, date
from email_utils import send_email
from html import escape

@celery_app.task
def test_task():
    return "Celery is working successfully"

@celery_app.task
def test_database():

    from app import app
    from models import User

    with app.app_context():
        return User.query.count()











@celery_app.task
def daily_exam_reminder():

    from app import app
    from models import Booking, User
    from zoneinfo import ZoneInfo

    with app.app_context():

        now = datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).replace(tzinfo=None)

        bookings = Booking.query.filter_by(
            status="Booked"
        ).all()

        student_reminders = {}

        for booking in bookings:

            slot = booking.slot
            exam = slot.examination

            slot_start = datetime.combine(
                slot.date, slot.start_time
            )

            if slot_start <= now:
                continue

            if slot.status in ["Cancelled", "Completed"]:
                continue

            if exam.status in ["Cancelled", "Completed"]:
                continue

            student_id = booking.student_id

            if student_id not in student_reminders:
                student_reminders[student_id] = []

            student_reminders[student_id].append(booking)

        emails_sent = 0
        emails_failed = 0

        for student_id, student_bookings in student_reminders.items():

            student = student_bookings[0].student

            student_bookings.sort(
                key=lambda booking: (
                    booking.slot.date,
                    booking.slot.start_time
                )
            )

            body = f"""Dear {student.name},

This is your daily reminder for all your upcoming examinations.

Total Upcoming Examinations: {len(student_bookings)}

"""

            for index, booking in enumerate(student_bookings, start=1):

                slot = booking.slot
                exam = slot.examination

                examiner = User.query.get(
                    slot.examiner.user_id
                )

                body += f"""
Examination {index}
----------------------------------------
Examination Name: {exam.exam_name}
Course: {exam.course.course_name}
Date: {slot.date.strftime("%d %B %Y")}
Time: {slot.start_time.strftime("%I:%M %p")} - {slot.end_time.strftime("%I:%M %p")}
Assigned Examiner: {examiner.name if examiner else "Not assigned"}
Meeting Link: {slot.meeting_link or "Not provided"}

"""

            body += """
Examination Instructions:

1. Join the examination 5 minutes before the scheduled time.
2. Keep the required documents and materials ready.
3. Follow the examiner's instructions.

Regards,
Examination Management Portal
"""

            try:

                send_email(
                    student.email,
                    "Daily Reminder - Upcoming Examinations",
                    body
                )

                emails_sent += 1

            except Exception:

                emails_failed += 1

                app.logger.warning(
                    "Reminder email failed for student %s",
                    student_id
                )

        return {
            "students_with_upcoming_examinations": len(student_reminders),
            "emails_sent": emails_sent,
            "emails_failed": emails_failed
        }










@celery_app.task
def monthly_exam_report(report_date=None):

    from app import app
    from models import User, ExaminationSlot, Evaluation, ExaminerProfile

    with app.app_context():

        today = date.fromisoformat(report_date) if report_date else date.today()

        current_month_start = today.replace(day=1)

        previous_month_end = current_month_start - timedelta(days=1)

        previous_month_start = previous_month_end.replace(day=1)

        slots = ExaminationSlot.query.filter(
            ExaminationSlot.date >= previous_month_start,
            ExaminationSlot.date < current_month_start,
            ExaminationSlot.status == "Completed"
        ).all()

        examinations = set()
        participants = set()
        evaluated_students = set()
        examiners = set()

        completed_bookings = 0
        pending_evaluations = 0

        examiner_activity = {}

        for slot in slots:

            examinations.add(slot.exam_id)
            examiners.add(slot.examiner_id)

            for booking in slot.bookings:

                if booking.status == "Cancelled":
                    continue

                participants.add(booking.student_id)

                if booking.status == "Completed":
                    completed_bookings += 1

                evaluation = Evaluation.query.filter(
                    Evaluation.booking_id == booking.booking_id,
                    Evaluation.status.in_(["Completed", "Published"])
                ).first()

                if evaluation is None:

                    pending_evaluations += 1

                else:

                    evaluated_students.add(booking.student_id)

                    examiner_id = evaluation.examiner_id

                    examiner_activity[examiner_id] = (
                        examiner_activity.get(examiner_id, 0) + 1
                    )

        active_examiners = ""

        sorted_examiners = sorted(
            examiner_activity.items(),
            key=lambda item: item[1],
            reverse=True
        )

        for examiner_id, count in sorted_examiners:

            profile = ExaminerProfile.query.get(examiner_id)
            examiner = User.query.get(profile.user_id)

            active_examiners += f"<li>{escape(examiner.name)} - {count} evaluations</li>"

        if not active_examiners:
            active_examiners = "<li>No evaluations recorded</li>"

        body = f"""
        <html>
        <body>

            <h2>Monthly Examination Report</h2>

            <p>Dear Admin,</p>

            <p>Reporting Period:
            {previous_month_start} to {previous_month_end}</p>

            <table border="1" cellpadding="8">

                <tr>
                    <th>Statistic</th>
                    <th>Count</th>
                </tr>

                <tr>
                    <td>Examinations Conducted</td>
                    <td>{len(examinations)}</td>
                </tr>

                <tr>
                    <td>Participants</td>
                    <td>{len(participants)}</td>
                </tr>

                <tr>
                    <td>Students Evaluated</td>
                    <td>{len(evaluated_students)}</td>
                </tr>

                <tr>
                    <td>Completed Bookings</td>
                    <td>{completed_bookings}</td>
                </tr>

                <tr>
                    <td>Pending Evaluations</td>
                    <td>{pending_evaluations}</td>
                </tr>

                <tr>
                    <td>Examiners Involved</td>
                    <td>{len(examiners)}</td>
                </tr>

            </table>

            <h3>Most Active Examiners</h3>

            <ol>
                {active_examiners}
            </ol>

            <p>Regards,<br>
            Examination Management Portal</p>

        </body>
        </html>
        """

        admin = User.query.filter_by(role="Admin").first()

        if admin is None:
            raise ValueError("Admin account not found")

        send_email(
            admin.email,
            "Monthly Examination Report",
            body,
            subtype="html"
        )

        return "Monthly report sent successfully"



@celery_app.task
def export_exam_history(student_id):

    import csv
    from io import StringIO
    from app import app
    from models import db, Booking, Evaluation, User

    def safe_text(value):

        value = str(value or "")

        if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
            return "'" + value

        return value

    with app.app_context():

        student = db.session.get(User, student_id)

        if student is None or student.role != "Student":
            raise ValueError("Invalid student")

        bookings = Booking.query.filter_by(
            student_id=student_id
        ).order_by(Booking.booking_date.desc()).all()

        output = StringIO(newline="")
        writer = csv.writer(output)

        writer.writerow([
            "Student ID",
            "Examination Name",
            "Course",
            "Examination Date",
            "Examiner",
            "Marks Obtained",
            "Booking Status"
        ])

        for booking in bookings:

            slot = booking.slot
            exam = slot.examination

            examiner = db.session.get(
                User, slot.examiner.user_id
            )

            evaluation = Evaluation.query.filter_by(
                booking_id=booking.booking_id,
                student_id=student_id,
                status="Published"
            ).first()

            marks = ""

            if evaluation and booking.status != "Cancelled":
                marks = evaluation.total_marks

            writer.writerow([
                student_id,
                safe_text(exam.exam_name),
                safe_text(exam.course.course_name),
                slot.date.isoformat(),
                safe_text(examiner.name if examiner else ""),
                marks,
                booking.status
            ])

        csv_data = output.getvalue()

        body = f"""Dear {student.name},

Your examination history CSV file has been generated successfully.

You can download your CSV file from the Examination Management Portal.

Regards,
Examination Management Portal
"""

        try:

            send_email(
                student.email,
                "Examination History CSV Export Successful",
                body
            )

        except Exception:

            app.logger.warning(
                "CSV export email notification failed for student %s",
                student_id
            )

        return csv_data
