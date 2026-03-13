from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from app.database import db
from app.models import Course, Grade, Attendance, Student
from app.ml.features import compute_risk

lecturer_bp = Blueprint('lecturer', __name__, url_prefix='/lecturer')


@lecturer_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role not in ('lecturer', 'admin'):
        return redirect(url_for('main.home'))

    if current_user.role == 'lecturer':
        courses = Course.query.filter_by(lecturer_id=current_user.id).all()
    else:
        courses = Course.query.all()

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

    return render_template('lecturer/dashboard.html', course_stats=course_stats)
