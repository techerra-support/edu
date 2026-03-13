from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.database import db
from app.models import User, Student, Course, Grade, Attendance
from app.ml.features import compute_risk

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    users = User.query.all()
    courses = Course.query.all()
    students = Student.query.all()

    total_students = sum(1 for u in users if u.role == 'student')
    total_lecturers = sum(1 for u in users if u.role == 'lecturer')

    at_risk_count = 0
    for s in students:
        grades = Grade.query.filter_by(student_id=s.id).all()
        for g in grades:
            att = Attendance.query.filter_by(student_id=s.id, course_id=g.course_id).first()
            att_pct = att.percentage if att else 100.0
            risk, _ = compute_risk(g.score, att_pct)
            if risk == 'HIGH':
                at_risk_count += 1
                break

    return render_template('admin/dashboard.html',
                           users=users,
                           courses=courses,
                           total_students=total_students,
                           total_lecturers=total_lecturers,
                           at_risk_count=at_risk_count)


@admin_bp.route('/add-course', methods=['GET', 'POST'])
@login_required
@admin_required
def add_course():
    lecturers = User.query.filter_by(role='lecturer').all()
    if request.method == 'POST':
        code = request.form.get('course_code', '').strip().upper()
        title = request.form.get('title', '').strip()
        dept = request.form.get('department', '').strip()
        lecturer_id = request.form.get('lecturer_id') or None

        if not code or not title:
            flash('Course code and title are required.', 'danger')
            return render_template('admin/add_course.html', lecturers=lecturers)

        if Course.query.filter_by(course_code=code).first():
            flash('A course with that code already exists.', 'danger')
            return render_template('admin/add_course.html', lecturers=lecturers)

        course = Course(course_code=code, title=title, department=dept,
                        lecturer_id=int(lecturer_id) if lecturer_id else None)
        db.session.add(course)
        db.session.commit()
        flash(f'Course {code} added successfully.', 'success')
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/add_course.html', lecturers=lecturers)


@admin_bp.route('/delete-course/<int:course_id>', methods=['POST'])
@login_required
@admin_required
def delete_course(course_id):
    course = Course.query.get_or_404(course_id)
    Grade.query.filter_by(course_id=course_id).delete()
    Attendance.query.filter_by(course_id=course_id).delete()
    db.session.delete(course)
    db.session.commit()
    flash('Course deleted.', 'success')
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/users')
@login_required
@admin_required
def manage_users():
    users = User.query.all()
    return render_template('admin/users.html', users=users)


@admin_bp.route('/delete-user/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    if user_id == current_user.id:
        flash('Cannot delete your own account.', 'danger')
        return redirect(url_for('admin.manage_users'))
    user = User.query.get_or_404(user_id)
    if user.student_profile:
        Grade.query.filter_by(student_id=user.student_profile.id).delete()
        Attendance.query.filter_by(student_id=user.student_profile.id).delete()
        db.session.delete(user.student_profile)
    db.session.delete(user)
    db.session.commit()
    flash('User deleted.', 'success')
    return redirect(url_for('admin.manage_users'))


@admin_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
@admin_required
def change_password():
    if request.method == 'POST':
        current_pw = request.form.get('current_password', '')
        new_pw = request.form.get('new_password', '').strip()
        confirm_pw = request.form.get('confirm_password', '').strip()
        if not current_user.check_password(current_pw):
            flash('Current password is incorrect.', 'danger')
        elif new_pw != confirm_pw:
            flash('New passwords do not match.', 'danger')
        elif len(new_pw) < 4:
            flash('Password must be at least 4 characters.', 'danger')
        else:
            current_user.set_password(new_pw)
            db.session.commit()
            flash('Password changed successfully.', 'success')
        return redirect(url_for('admin.change_password'))
    return render_template('admin/change_password.html')


@admin_bp.route('/add-grade', methods=['GET', 'POST'])
@login_required
@admin_required
def add_grade():
    students = Student.query.all()
    courses = Course.query.all()
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        course_id = request.form.get('course_id')
        score = request.form.get('score')
        attendance = request.form.get('attendance')
        if not all([student_id, course_id, score, attendance]):
            flash('All fields are required.', 'danger')
            return render_template('admin/add_grade.html', students=students, courses=courses)
        try:
            score = float(score)
            attendance = float(attendance)
        except ValueError:
            flash('Score and attendance must be numbers.', 'danger')
            return render_template('admin/add_grade.html', students=students, courses=courses)

        existing_grade = Grade.query.filter_by(student_id=int(student_id), course_id=int(course_id)).first()
        if existing_grade:
            existing_grade.score = score
        else:
            db.session.add(Grade(student_id=int(student_id), course_id=int(course_id), score=score))

        existing_att = Attendance.query.filter_by(student_id=int(student_id), course_id=int(course_id)).first()
        if existing_att:
            existing_att.percentage = attendance
        else:
            db.session.add(Attendance(student_id=int(student_id), course_id=int(course_id), percentage=attendance))

        db.session.commit()
        flash('Grade and attendance recorded.', 'success')
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/add_grade.html', students=students, courses=courses)
