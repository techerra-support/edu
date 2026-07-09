from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app.database import db
from app.models import Course, Grade, Attendance, Student, User, AdvisorAssignment, CourseRegistration, AcademicPeriod, StudentEditAccess
from app.ml.features import compute_risk
from app.utils.edit_access import build_edit_access_token, send_student_edit_access_email

lecturer_bp = Blueprint('lecturer', __name__, url_prefix='/lecturer')

MAX_ASSIGNMENT_SCORE = 10.0
MAX_ATTENDANCE_SCORE = 10.0
MAX_TEST_SCORE = 20.0
MAX_EXAM_SCORE = 60.0
MAX_TOTAL_SCORE = MAX_ASSIGNMENT_SCORE + MAX_ATTENDANCE_SCORE + MAX_TEST_SCORE + MAX_EXAM_SCORE
ALLOWED_LEVELS = {'100', '200', '300', '400'}


def _clean(value):
    return (value or '').strip()


def _same_department(left, right):
    return _clean(left).casefold() == _clean(right).casefold()


def _is_assigned_advisor(lecturer_id, student):
    return AdvisorAssignment.query.filter(
        AdvisorAssignment.lecturer_id == lecturer_id,
        db.func.lower(AdvisorAssignment.department) == _clean(student.department).casefold(),
        db.func.lower(AdvisorAssignment.level) == _clean(student.level).casefold(),
    ).first() is not None


def _get_edit_access(student_id, lecturer_id):
    return StudentEditAccess.query.filter_by(student_id=student_id, lecturer_id=lecturer_id).first()


def lecturer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'lecturer':
            flash('Lecturer access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@lecturer_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role not in ('lecturer', 'admin'):
        return redirect(url_for('main.home'))

    if current_user.role == 'lecturer':
        courses = Course.query.filter_by(lecturer_id=current_user.id).all()
        advisor_assignments = AdvisorAssignment.query.filter_by(lecturer_id=current_user.id).all()
    else:
        courses = Course.query.all()
        advisor_assignments = AdvisorAssignment.query.all()

    course_stats = []
    for course in courses:
        grades = Grade.query.filter_by(course_id=course.id).all()
        if not grades:
            continue
        student_rows = []
        for g in grades:
            att = Attendance.query.filter_by(student_id=g.student_id, course_id=course.id).first()
            att_pct = att.percentage if att else 100.0
            risk_level, _ = compute_risk(g.score, att_pct)
            student = Student.query.get(g.student_id)
            student_rows.append({
                'student_id': g.student_id,
                'name': student.user.name if student else 'Unknown',
                'score': g.score,
                'assignment_score': g.assignment_score or 0,
                'attendance_score': g.attendance_score or 0,
                'test_score': g.test_score or 0,
                'exam_score': g.exam_score or 0,
                'attendance': att_pct,
                'risk_level': risk_level,
            })
        scores = [r['score'] for r in student_rows]
        atts = [r['attendance'] for r in student_rows]
        at_risk = [r for r in student_rows if r['risk_level'] == 'HIGH']
        course_stats.append({
            'course': course,
            'students': student_rows,
            'avg_score': round(sum(scores) / len(scores), 1) if scores else 0,
            'avg_attendance': round(sum(atts) / len(atts), 1) if atts else 0,
            'at_risk': at_risk,
            'total': len(student_rows),
        })

    advised_students = []
    seen_student_ids = set()
    for assignment in advisor_assignments:
        students = Student.query.join(User, Student.user_id == User.id).filter(
            Student.department == assignment.department,
            Student.level == assignment.level,
        ).order_by(User.name.asc()).all()
        rows = []
        for student in students:
            if student.id not in seen_student_ids:
                seen_student_ids.add(student.id)
            rows.append({
                'student': student,
                'edit_access': _get_edit_access(student.id, current_user.id),
                'advisor_assigned': True,
            })
        advised_students.append({
            'assignment': assignment,
            'students': rows,
            'total': len(rows),
        })

    edit_requests = StudentEditAccess.query.filter_by(lecturer_id=current_user.id).order_by(StudentEditAccess.created_at.desc()).all()
    return render_template(
        'lecturer/dashboard.html',
        course_stats=course_stats,
        advised_students=advised_students,
        edit_requests=edit_requests,
    )


@lecturer_bp.route('/students/<int:student_id>/request-edit', methods=['POST'])
@login_required
@lecturer_required
def request_student_edit_access(student_id):
    student = Student.query.get_or_404(student_id)

    if not _is_assigned_advisor(current_user.id, student):
        flash('You can only request edit access for students assigned to you as advisor.', 'danger')
        return redirect(url_for('lecturer.dashboard'))

    access = _get_edit_access(student.id, current_user.id)
    if not access:
        access = StudentEditAccess(student_id=student.id, lecturer_id=current_user.id)
        db.session.add(access)
        db.session.commit()
        flash('Edit access request sent to the student.', 'success')
    elif access.student_approved:
        flash('Edit access is already approved for this student.', 'info')
        return redirect(url_for('lecturer.dashboard'))
    else:
        flash('An edit access request is already pending.', 'info')

    consent_token = build_edit_access_token(access.id, access.student_id, access.lecturer_id)
    consent_url = url_for('student.consent_edit_access', request_id=access.id, token=consent_token, _external=True)
    email_sent = send_student_edit_access_email(
        student_email=student.user.email,
        student_name=student.user.name,
        lecturer_name=current_user.name,
        consent_url=consent_url,
    )
    if email_sent:
        flash('A consent email has been sent to the student.', 'success')
    else:
        flash('Could not send the consent email. The student can still approve from their dashboard.', 'warning')

    return redirect(url_for('lecturer.dashboard'))


@lecturer_bp.route('/students/<int:student_id>/edit', methods=['GET', 'POST'])
@login_required
@lecturer_required
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)

    if not _is_assigned_advisor(current_user.id, student):
        flash('You can only edit students assigned to you as advisor.', 'danger')
        return redirect(url_for('lecturer.dashboard'))

    access = _get_edit_access(student.id, current_user.id)
    if not access or not access.student_approved:
        flash('This student edit is waiting for student approval.', 'info')
        return redirect(url_for('lecturer.dashboard'))

    if request.method == 'POST':
        name = _clean(request.form.get('name'))
        gender = _clean(request.form.get('gender'))
        department = _clean(request.form.get('department'))
        level = _clean(request.form.get('level'))
        phone = _clean(request.form.get('phone'))
        matric_no = _clean(request.form.get('matric_no'))

        if not name or not department or not level:
            flash('Name, department, and level are required.', 'danger')
            return render_template('lecturer/edit_student.html', student=student, access=access)
        if level not in ALLOWED_LEVELS:
            flash('Level must be between 100 and 400.', 'danger')
            return render_template('lecturer/edit_student.html', student=student, access=access)

        student.user.name = name
        student.user.gender = gender or None
        student.department = department
        student.level = level
        student.phone = phone
        if matric_no:
            student.matric_no = matric_no

        db.session.commit()
        flash('Student details updated by the assigned advisor.', 'success')
        return redirect(url_for('lecturer.dashboard'))

    return render_template('lecturer/edit_student.html', student=student, access=access)


@lecturer_bp.route('/add-grade', methods=['GET', 'POST'])
@login_required
@lecturer_required
def add_grade():
    courses = Course.query.filter_by(lecturer_id=current_user.id).order_by(Course.course_code.asc()).all()
    course_ids = [course.id for course in courses]
    students = Student.query.join(User, Student.user_id == User.id).order_by(User.name.asc()).all()

    if request.method == 'POST':
        student_id = request.form.get('student_id')
        course_id = request.form.get('course_id')
        assignment_score = request.form.get('assignment_score')
        attendance_score = request.form.get('attendance_score')
        test_score = request.form.get('test_score')
        exam_score = request.form.get('exam_score')

        if not all([student_id, course_id, assignment_score, attendance_score, test_score, exam_score]):
            flash('All fields are required.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        try:
            student_id = int(student_id)
            course_id = int(course_id)
            assignment_score = float(assignment_score)
            attendance_score = float(attendance_score)
            test_score = float(test_score)
            exam_score = float(exam_score)
        except ValueError:
            flash('All grading fields must be valid numbers.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        if course_id not in course_ids:
            flash('You can only record grades for courses assigned to you.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        student = Student.query.get(student_id)
        course = Course.query.get(course_id)

        if not student:
            flash('Selected student was not found.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        if not course:
            flash('Selected course was not found.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        registration = CourseRegistration.query.filter_by(student_id=student.id, course_id=course.id).first()
        if not registration:
            flash('The selected student has not registered this course.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        if course.department and student.department != course.department:
            flash('You can only enter results for students in the course department.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        if course.level and student.level != course.level:
            flash('You can only enter results for students in the course level.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        if not (0 <= assignment_score <= MAX_ASSIGNMENT_SCORE):
            flash(f'Assignment score cannot exceed {MAX_ASSIGNMENT_SCORE:.0f}.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        if not (0 <= attendance_score <= MAX_ATTENDANCE_SCORE):
            flash(f'Attendance score cannot exceed {MAX_ATTENDANCE_SCORE:.0f}.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        if not (0 <= test_score <= MAX_TEST_SCORE):
            flash(f'Test score cannot exceed {MAX_TEST_SCORE:.0f}.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        if not (0 <= exam_score <= MAX_EXAM_SCORE):
            flash(f'Exam score cannot exceed {MAX_EXAM_SCORE:.0f}.', 'danger')
            return render_template(
                'lecturer/add_grade.html',
                students=students,
                courses=courses,
                max_assignment_score=MAX_ASSIGNMENT_SCORE,
                max_attendance_score=MAX_ATTENDANCE_SCORE,
                max_test_score=MAX_TEST_SCORE,
                max_exam_score=MAX_EXAM_SCORE,
            )

        total_score = assignment_score + attendance_score + test_score + exam_score
        attendance_percentage = (attendance_score / MAX_ATTENDANCE_SCORE) * 100 if MAX_ATTENDANCE_SCORE else 0
        active_period = AcademicPeriod.query.first()
        session_name = active_period.session_name if active_period else '2025/2026'
        semester_name = active_period.semester_name if active_period else 'First'

        existing_grade = Grade.query.filter_by(student_id=student_id, course_id=course_id).first()
        if existing_grade:
            existing_grade.assignment_score = assignment_score
            existing_grade.attendance_score = attendance_score
            existing_grade.test_score = test_score
            existing_grade.exam_score = exam_score
            existing_grade.score = total_score
            existing_grade.session_name = session_name
            existing_grade.semester = semester_name
        else:
            db.session.add(Grade(
                student_id=student_id,
                course_id=course_id,
                assignment_score=assignment_score,
                attendance_score=attendance_score,
                test_score=test_score,
                exam_score=exam_score,
                score=total_score,
                session_name=session_name,
                semester=semester_name,
            ))

        existing_attendance = Attendance.query.filter_by(student_id=student_id, course_id=course_id).first()
        if existing_attendance:
            existing_attendance.percentage = attendance_percentage
        else:
            db.session.add(Attendance(student_id=student_id, course_id=course_id, percentage=attendance_percentage))

        db.session.commit()
        flash('Grade and attendance recorded for your course.', 'success')
        return redirect(url_for('lecturer.dashboard'))

    return render_template(
        'lecturer/add_grade.html',
        students=students,
        courses=courses,
        max_assignment_score=MAX_ASSIGNMENT_SCORE,
        max_attendance_score=MAX_ATTENDANCE_SCORE,
        max_test_score=MAX_TEST_SCORE,
        max_exam_score=MAX_EXAM_SCORE,
    )
