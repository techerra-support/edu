from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from app.database import db
from app.models import User, Student, Course, Grade, Attendance, AdvisorAssignment, AcademicPeriod, StudentEditAccess
from app.ml.features import compute_risk
from datetime import datetime
from collections import defaultdict
from sqlalchemy.exc import IntegrityError
import re
from app.utils.edit_access import send_email

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')
ALLOWED_LEVELS = {'100', '200', '300', '400'}
ALLOWED_UNITS = {1, 2, 3, 4, 5, 6}


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def _department_code(department):
    cleaned = re.sub(r'[^A-Za-z0-9 ]+', ' ', (department or '').upper()).strip()
    parts = [part for part in cleaned.split() if part]
    if not parts:
        return 'GEN'
    if len(parts) == 1:
        return parts[0][:4]
    return ''.join(part[0] for part in parts)[:4]


def _generate_matric_no(department):
    prefix = f"{_department_code(department)}/{datetime.utcnow().strftime('%y')}/"
    highest = 0
    existing_students = Student.query.filter(Student.matric_no.like(f'{prefix}%')).all()
    for student in existing_students:
        if not student.matric_no:
            continue
        try:
            highest = max(highest, int(student.matric_no.split('/')[-1]))
        except (TypeError, ValueError):
            continue
    return f'{prefix}{highest + 1:03d}'


def _clean(value):
    return (value or '').strip()


def _normalize_department(value):
    return _clean(value).casefold()


def _level_sort_key(value):
    cleaned = _clean(value)
    return (0, int(cleaned)) if cleaned.isdigit() else (1, cleaned.lower())


def _collect_departments():
    departments = set()

    for department in db.session.query(Student.department).filter(Student.department.isnot(None), Student.department != '').distinct():
        departments.add(_clean(department[0]))

    for department in db.session.query(User.department).filter(User.department.isnot(None), User.department != '').distinct():
        departments.add(_clean(department[0]))

    for department in db.session.query(Course.department).filter(Course.department.isnot(None), Course.department != '').distinct():
        departments.add(_clean(department[0]))

    for department in db.session.query(AdvisorAssignment.department).filter(AdvisorAssignment.department.isnot(None), AdvisorAssignment.department != '').distinct():
        departments.add(_clean(department[0]))

    return sorted((department for department in departments if department), key=str.casefold)


def _student_levels_for_department(department):
    levels = {
        _clean(level)
        for (level,) in db.session.query(Student.level)
        .filter(
            db.func.lower(Student.department) == _normalize_department(department),
            Student.level.isnot(None),
            Student.level != '',
        )
        .distinct()
    }
    return sorted(levels, key=_level_sort_key)


def _lecturer_courses_for_department(department):
    return Course.query.filter(
        db.func.lower(Course.department) == _normalize_department(department),
        Course.lecturer_id.isnot(None),
    ).all()


def _lecturer_levels_for_department(department):
    levels = {
        _clean(course.level)
        for course in _lecturer_courses_for_department(department)
        if _clean(course.level)
    }
    return sorted(levels, key=_level_sort_key)


def _lecturer_matches_department(lecturer, department):
    lecturer_department = _clean(getattr(lecturer, 'department', ''))
    return _normalize_department(lecturer_department) == _normalize_department(department)


def _lecturer_matches_level(lecturer, department, level):
    if not level:
        return True
    return Course.query.filter(
        Course.lecturer_id == lecturer.id,
        db.func.lower(Course.department) == _normalize_department(department),
        db.func.lower(Course.level) == _normalize_department(level),
    ).first() is not None


def _student_matches_search(student, query):
    if not query:
        return True
    query = query.lower()
    return (
        query in (student.user.name or '').lower()
        or query in student.user.email.lower()
        or query in (student.matric_no or '').lower()
    )


def _lecturer_matches_search(lecturer, query):
    if not query:
        return True
    query = query.lower()
    return query in (lecturer.name or '').lower() or query in lecturer.email.lower()


def _build_department_sections(lecturers, students):
    sections = []
    for department in _collect_departments():
        sections.append({
            'name': department,
            'students': sum(1 for student in students if _normalize_department(student.department) == _normalize_department(department)),
            'lecturers': sum(1 for lecturer in lecturers if _lecturer_matches_department(lecturer, department)),
        })
    return sections


def _count_lecturers_for_department_level(department, level):
    if not department or not level:
        return 0

    lecturer_ids = {
        course.lecturer_id
        for course in Course.query.filter(
            db.func.lower(Course.department) == _normalize_department(department),
            Course.level == level,
            Course.lecturer_id.isnot(None),
        ).all()
    }
    return len(lecturer_ids)


def _is_allowed_level(level):
    return _clean(level) in ALLOWED_LEVELS


def _is_allowed_units(value):
    try:
        units = int(value)
    except (TypeError, ValueError):
        return False
    return units in ALLOWED_UNITS


def _student_performance_rows(students):
    rows = []
    for student in students:
        grades = Grade.query.filter_by(student_id=student.id).all()
        if not grades:
            continue

        attendance_map = {
            attendance.course_id: attendance.percentage
            for attendance in Attendance.query.filter_by(student_id=student.id).all()
        }

        total_score = 0.0
        total_attendance = 0.0
        total_units = 0
        for grade in grades:
            att_pct = attendance_map.get(grade.course_id, 100.0)
            course_units = max(int(getattr(grade.course, 'units', 1) or 1), 1)
            total_score += float(grade.score or 0) * course_units
            total_attendance += float(att_pct) * course_units
            total_units += course_units

        average_score = round(total_score / total_units, 1) if total_units else 0
        average_attendance = round(total_attendance / total_units, 1) if total_units else 0
        risk_level, risk_probability = compute_risk(average_score, average_attendance)
        rows.append({
            'student': student,
            'name': student.user.name or student.user.email,
            'email': student.user.email,
            'average_score': average_score,
            'average_attendance': average_attendance,
            'risk_level': risk_level,
            'risk_probability': risk_probability,
            'department': _clean(student.department),
            'level': _clean(student.level),
            'course_count': len(grades),
            'unit_count': total_units,
        })

    rows.sort(key=lambda row: (-row['average_score'], -row['average_attendance'], (row['student'].user.name or '').casefold()))
    return rows


def _bucket_student(row):
    score = row['average_score']
    if row['risk_level'] == 'HIGH' or score < 50:
        return 'risk'
    if score >= 80:
        return 'top'
    if score >= 65:
        return 'average'
    return 'medium'


def _summarize_student_rows(rows):
    def _compact(row):
        return {
            'name': row['name'],
            'email': row['email'],
            'average_score': row['average_score'],
            'average_attendance': row['average_attendance'],
            'risk_level': row['risk_level'],
        'course_count': row['course_count'],
        'unit_count': row['unit_count'],
        }

    if not rows:
        return {
            'total_students': 0,
            'avg_score': 0,
            'avg_attendance': 0,
            'top_students': [],
            'average_students': [],
            'medium_students': [],
            'risk_students': [],
            'top_count': 0,
            'average_count': 0,
            'medium_count': 0,
            'risk_count': 0,
            'at_risk_count': 0,
        }

    total_students = len(rows)
    avg_score = round(sum(row['average_score'] for row in rows) / total_students, 1)
    avg_attendance = round(sum(row['average_attendance'] for row in rows) / total_students, 1)

    buckets = defaultdict(list)
    for row in rows:
        buckets[_bucket_student(row)].append(row)

    return {
        'total_students': total_students,
        'avg_score': avg_score,
        'avg_attendance': avg_attendance,
        'top_students': [_compact(row) for row in buckets['top'][:5]],
        'average_students': [_compact(row) for row in buckets['average'][:5]],
        'medium_students': [_compact(row) for row in buckets['medium'][:5]],
        'risk_students': [_compact(row) for row in buckets['risk'][:5]],
        'top_count': len(buckets['top']),
        'average_count': len(buckets['average']),
        'medium_count': len(buckets['medium']),
        'risk_count': len(buckets['risk']),
        'at_risk_count': len(buckets['risk']) + len(buckets['medium']),
    }


def _build_admin_user_context(selected_department='', selected_role='', selected_level='', search_query=''):
    users = User.query.all()
    lecturers = User.query.filter_by(role='lecturer').order_by(User.name.asc()).all()
    students = Student.query.join(User, Student.user_id == User.id).order_by(User.name.asc()).all()
    advisor_assignments = AdvisorAssignment.query.order_by(AdvisorAssignment.department.asc(), AdvisorAssignment.level.asc()).all()
    edit_requests = StudentEditAccess.query.order_by(StudentEditAccess.created_at.desc()).all()

    selected_department = _clean(selected_department)
    selected_role = _clean(selected_role).lower()
    selected_level = _clean(selected_level)
    search_query = _clean(search_query)

    departments = _collect_departments()
    department_sections = _build_department_sections(lecturers, students)
    student_levels = _student_levels_for_department(selected_department) if selected_department else []
    lecturer_levels = _lecturer_levels_for_department(selected_department) if selected_department else []
    department_student_count = sum(
        1 for student in students
        if _normalize_department(student.department) == _normalize_department(selected_department)
    ) if selected_department else 0
    department_lecturer_count = sum(1 for lecturer in lecturers if _lecturer_matches_department(lecturer, selected_department)) if selected_department else 0
    level_student_count = (
        sum(1 for student in students if _normalize_department(student.department) == _normalize_department(selected_department) and _clean(student.level) == selected_level)
        if selected_department and selected_level
        else 0
    )
    level_lecturer_count = _count_lecturers_for_department_level(selected_department, selected_level) if selected_department and selected_level else 0
    student_rows = _student_performance_rows(students)
    selected_department_rows = [
        row for row in student_rows
        if _normalize_department(row['department']) == _normalize_department(selected_department)
    ] if selected_department else []
    selected_level_rows = [
        row for row in selected_department_rows
        if selected_level and row['level'] == selected_level
    ] if selected_department and selected_level else []
    selected_department_analytics = _summarize_student_rows(selected_department_rows) if selected_department else _summarize_student_rows([])
    selected_level_analytics = _summarize_student_rows(selected_level_rows) if selected_department and selected_level else _summarize_student_rows([])

    selected_department_students = []
    selected_department_lecturers = []
    if selected_department:
        selected_department_students = [
            {
                'id': student.user.id,
                'name': student.user.name,
                'email': student.user.email,
                'gender': student.user.gender,
                'role': 'student',
                'department': student.department,
                'level': student.level,
                'matric_no': student.matric_no,
                'created_at': student.user.created_at,
            }
            for student in students
            if _normalize_department(student.department) == _normalize_department(selected_department)
        ]

        department_courses = _lecturer_courses_for_department(selected_department)
        course_map = {}
        for course in department_courses:
            course_map.setdefault(course.lecturer_id, []).append(course)

        selected_department_lecturers = [
            {
                'id': lecturer.id,
                'name': lecturer.name,
                'email': lecturer.email,
                'gender': lecturer.gender,
                'role': 'lecturer',
                'department': lecturer.department or selected_department,
                'level': ', '.join(sorted({_clean(course.level) for course in course_map.get(lecturer.id, []) if _clean(course.level)}, key=lambda value: int(value) if value.isdigit() else value)) or '-',
                'courses': course_map.get(lecturer.id, []),
                'created_at': lecturer.created_at,
            }
            for lecturer in lecturers
            if _lecturer_matches_department(lecturer, selected_department)
        ]

    filtered_users = []
    if selected_department and selected_role == 'student':
        filtered_users = [
            {
                'id': student.user.id,
                'name': student.user.name,
                'email': student.user.email,
                'gender': student.user.gender,
                'role': 'student',
                'department': student.department,
                'level': student.level,
                'matric_no': student.matric_no,
                'created_at': student.user.created_at,
            }
            for student in students
            if _normalize_department(student.department) == _normalize_department(selected_department)
            and (not selected_level or _clean(student.level) == selected_level)
            and _student_matches_search(student, search_query)
        ]
    elif selected_department and selected_role == 'lecturer':
        lecturers_in_department = [
            lecturer
            for lecturer in lecturers
            if _lecturer_matches_department(lecturer, selected_department)
            and _lecturer_matches_level(lecturer, selected_department, selected_level)
            and _lecturer_matches_search(lecturer, search_query)
        ]
        lecturers_in_department.sort(key=lambda lecturer: (lecturer.name or '', lecturer.email))

        department_courses = _lecturer_courses_for_department(selected_department)
        course_map = {}
        for course in department_courses:
            course_map.setdefault(course.lecturer_id, []).append(course)

        filtered_users = [
            {
                'id': lecturer.id,
                'name': lecturer.name,
                'email': lecturer.email,
                'gender': lecturer.gender,
                'role': 'lecturer',
                'department': lecturer.department or selected_department,
                'level': ', '.join(sorted({_clean(course.level) for course in course_map.get(lecturer.id, []) if _clean(course.level)}, key=lambda value: int(value) if value.isdigit() else value)) or '-',
                'courses': course_map.get(lecturer.id, []),
                'created_at': lecturer.created_at,
            }
            for lecturer in lecturers_in_department
        ]

    return {
        'users': users,
        'lecturers': lecturers,
        'students': students,
        'advisor_assignments': advisor_assignments,
        'edit_requests': edit_requests,
        'departments': departments,
        'department_sections': department_sections,
        'selected_department': selected_department,
        'selected_role': selected_role,
        'selected_level': selected_level,
        'search_query': search_query,
        'student_levels': student_levels,
        'lecturer_levels': lecturer_levels,
        'filtered_users': filtered_users,
        'selected_department_students': selected_department_students,
        'selected_department_lecturers': selected_department_lecturers,
        'department_student_count': department_student_count,
        'department_lecturer_count': department_lecturer_count,
        'level_student_count': level_student_count,
        'level_lecturer_count': level_lecturer_count,
        'selected_department_analytics': selected_department_analytics,
        'selected_level_analytics': selected_level_analytics,
    }


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    users = User.query.all()
    courses = Course.query.all()
    students = Student.query.all()
    advisor_assignments = AdvisorAssignment.query.all()
    edit_requests = StudentEditAccess.query.order_by(StudentEditAccess.created_at.desc()).all()
    student_rows = _student_performance_rows(students)

    total_students = sum(1 for u in users if u.role == 'student')
    total_lecturers = sum(1 for u in users if u.role == 'lecturer')

    at_risk_count = sum(1 for row in student_rows if row['risk_level'] in ('MEDIUM', 'HIGH'))

    department_analytics = []
    students_by_department = defaultdict(list)
    students_by_department_level = defaultdict(list)
    for row in student_rows:
        students_by_department[row['department']].append(row)
        students_by_department_level[(row['department'], row['level'])].append(row)

    for department in _collect_departments():
        dept_rows = students_by_department.get(department, [])
        level_rows = []
        for level in sorted({row['level'] for row in dept_rows if row['level']}, key=_level_sort_key):
            rows = students_by_department_level.get((department, level), [])
            level_rows.append({
                'level': level,
                'summary': _summarize_student_rows(rows),
            })

        department_analytics.append({
            'department': department,
            'summary': _summarize_student_rows(dept_rows),
            'levels': level_rows,
        })

    return render_template('admin/dashboard.html',
                           users=users,
                           courses=courses,
                           total_students=total_students,
                           total_lecturers=total_lecturers,
                           at_risk_count=at_risk_count,
                           advisor_assignments=advisor_assignments,
                           edit_requests=edit_requests,
                           department_analytics=department_analytics)


@admin_bp.route('/academic-period', methods=['POST'])
@login_required
@admin_required
def update_academic_period():
    session_name = request.form.get('session_name', '').strip()
    semester_name = request.form.get('semester_name', '').strip()

    if not session_name or not semester_name:
        flash('Session and semester are required.', 'danger')
        return redirect(url_for('admin.dashboard'))

    period = AcademicPeriod.query.first()
    if not period:
        period = AcademicPeriod()
        db.session.add(period)

    period.session_name = session_name
    period.semester_name = semester_name
    db.session.commit()
    flash('Academic session and semester updated.', 'success')
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/add-course', methods=['GET', 'POST'])
@login_required
@admin_required
def add_course():
    lecturers = User.query.filter_by(role='lecturer').all()
    departments = _collect_departments()
    form_data = {
        'course_code': '',
        'title': '',
        'level': '',
        'lecturer_id': '',
        'selected_departments': [],
        'shared_course': False,
        'units': '3',
    }
    if request.method == 'POST':
        code = request.form.get('course_code', '').strip().upper()
        title = request.form.get('title', '').strip()
        level = request.form.get('level', '').strip()
        units = request.form.get('units', '3').strip() or '3'
        lecturer_id = request.form.get('lecturer_id') or None
        selected_departments = [
            department.strip()
            for department in request.form.getlist('departments')
            if department and department.strip()
        ]
        manual_department = request.form.get('department', '').strip()
        is_shared = request.form.get('shared_course') == 'on'
        form_data.update({
            'course_code': code,
            'title': title,
            'level': level,
            'lecturer_id': lecturer_id or '',
            'selected_departments': selected_departments,
            'shared_course': is_shared,
            'units': units,
        })

        if is_shared:
            selected_departments = departments[:]
            form_data['selected_departments'] = selected_departments
        elif not selected_departments and manual_department:
            selected_departments = [manual_department]
            form_data['selected_departments'] = selected_departments

        if not code or not title:
            flash('Course code and title are required.', 'danger')
            return render_template('admin/add_course.html', lecturers=lecturers, departments=departments, **form_data)

        if not selected_departments:
            flash('Select at least one department offering the course.', 'danger')
            return render_template('admin/add_course.html', lecturers=lecturers, departments=departments, **form_data)

        if not level:
            flash('Course level is required.', 'danger')
            return render_template('admin/add_course.html', lecturers=lecturers, departments=departments, **form_data)
        if not _is_allowed_level(level):
            flash('Course level must be between 100 and 400.', 'danger')
            return render_template('admin/add_course.html', lecturers=lecturers, departments=departments, **form_data)
        if not _is_allowed_units(units):
            flash('Course units must be between 1 and 6.', 'danger')
            return render_template('admin/add_course.html', lecturers=lecturers, departments=departments, **form_data)

        units = int(units)

        created_departments = []
        skipped_departments = []
        for department in selected_departments:
            if Course.query.filter_by(course_code=code, department=department).first():
                skipped_departments.append(department)
                continue
            db.session.add(Course(
                course_code=code,
                title=title,
                department=department,
                level=level,
                units=units,
                lecturer_id=int(lecturer_id) if lecturer_id else None,
            ))
            created_departments.append(department)

        if not created_departments:
            flash('That course already exists for every selected department.', 'danger')
            return render_template('admin/add_course.html', lecturers=lecturers, departments=departments, **form_data)

        db.session.commit()

        if len(created_departments) == 1:
            flash(f'Course {code} added for {created_departments[0]}.', 'success')
        else:
            flash(f'Course {code} added for {len(created_departments)} department(s).', 'success')
        if skipped_departments:
            flash(
                f'Skipped {len(skipped_departments)} existing department offering(s): {", ".join(skipped_departments)}.',
                'warning',
            )
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/add_course.html', lecturers=lecturers, departments=departments, **form_data)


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
    context = _build_admin_user_context(
        request.args.get('department'),
        request.args.get('role'),
        request.args.get('level'),
        request.args.get('q'),
    )
    return render_template('admin/users.html', **context)


@admin_bp.route('/departments')
@login_required
@admin_required
def manage_departments():
    context = _build_admin_user_context(
        request.args.get('department'),
        request.args.get('role'),
        request.args.get('level'),
        request.args.get('q'),
    )
    return render_template('admin/departments.html', **context)


@admin_bp.route('/users/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    user = User.query.get_or_404(user_id)

    if user.role not in ('student', 'lecturer'):
        flash('Only student and lecturer accounts can be edited here.', 'danger')
        return redirect(url_for('admin.manage_users'))

    if user.role == 'student':
        flash('Student details are handled by the assigned advisor.', 'info')
        return redirect(url_for('admin.manage_users'))

    profile = user.student_profile if user.role == 'student' else None
    original_student_department = profile.department if profile else ''
    original_student_matric_no = profile.matric_no if profile else ''
    departments = _collect_departments()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        gender = request.form.get('gender', '').strip()
        new_password = request.form.get('password', '').strip()

        if not name or not email:
            flash('Name and email are required.', 'danger')
            return render_template('admin/edit_user.html', user=user, profile=profile, departments=departments)

        if User.query.filter(User.email == email, User.id != user.id).first():
            flash('A user with that email already exists.', 'danger')
            return render_template('admin/edit_user.html', user=user, profile=profile, departments=departments)

        user.name = name
        user.email = email
        user.gender = gender or None

        if new_password:
            if len(new_password) < 4:
                flash('Password must be at least 4 characters.', 'danger')
                return render_template('admin/edit_user.html', user=user, profile=profile, departments=departments)
            user.set_password(new_password)

        if user.role == 'student':
            if not profile:
                profile = Student(user_id=user.id)
                db.session.add(profile)

            department = request.form.get('student_department', '').strip()
            level = request.form.get('level', '').strip()
            phone = request.form.get('phone', '').strip()
            matric_no = request.form.get('matric_no', '').strip()

            if not department or not level:
                flash('Student department and level are required.', 'danger')
                return render_template('admin/edit_user.html', user=user, profile=profile, departments=departments)
            if not _is_allowed_level(level):
                flash('Student level must be between 100 and 400.', 'danger')
                return render_template('admin/edit_user.html', user=user, profile=profile, departments=departments)

            profile.department = department
            profile.level = level
            profile.phone = phone
            if matric_no:
                profile.matric_no = matric_no
            elif department != original_student_department or not original_student_matric_no:
                profile.matric_no = _generate_matric_no(department)
            else:
                profile.matric_no = original_student_matric_no
        else:
            lecturer_department = request.form.get('lecturer_department', '').strip()
            if not lecturer_department:
                flash('Lecturer department is required.', 'danger')
                return render_template('admin/edit_user.html', user=user, profile=profile, departments=departments)
            user.department = lecturer_department

        db.session.commit()
        flash('User details updated successfully.', 'success')
        return redirect(url_for('admin.manage_users', department=profile.department if user.role == 'student' else user.department, role=user.role))

    return render_template('admin/edit_user.html', user=user, profile=profile, departments=departments)


@admin_bp.route('/users/create', methods=['POST'])
@login_required
@admin_required
def create_user():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    role = request.form.get('role', 'student')
    gender = request.form.get('gender', '').strip()
    student_department = request.form.get('student_department', '').strip() or request.form.get('department', '').strip()
    lecturer_department = request.form.get('lecturer_department', '').strip() or request.form.get('department', '').strip()
    level = request.form.get('level', '').strip()
    phone = request.form.get('phone', '').strip()

    if not name or not email or not password:
        flash('Name, email, and password are required.', 'danger')
        return redirect(url_for('admin.manage_users'))

    if role not in ('student', 'lecturer'):
        flash('Only student and lecturer accounts can be created here.', 'danger')
        return redirect(url_for('admin.manage_users'))

    if not gender:
        flash('Gender is required.', 'danger')
        return redirect(url_for('admin.manage_users'))

    if role == 'student':
        missing_fields = []
        if not student_department:
            missing_fields.append('department')
        if not level:
            missing_fields.append('level')
        if not phone:
            missing_fields.append('phone')
        if missing_fields:
            flash(f"Student {', '.join(missing_fields)} required for registration.", 'danger')
            return redirect(url_for('admin.manage_users'))
        if not _is_allowed_level(level):
            flash('Student level must be between 100 and 400.', 'danger')
            return redirect(url_for('admin.manage_users'))

    if role == 'lecturer' and not lecturer_department:
        flash('Department is required for lecturer registration.', 'danger')
        return redirect(url_for('admin.manage_users'))

    if User.query.filter_by(email=email).first():
        flash('A user with that email already exists.', 'danger')
        return redirect(url_for('admin.manage_users'))

    try:
        user = User(
            name=name,
            email=email,
            role=role,
            gender=gender,
            department=lecturer_department if role == 'lecturer' else None,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        if role == 'student':
            db.session.add(Student(
                user_id=user.id,
                department=student_department,
                level=level,
                phone=phone,
                matric_no=_generate_matric_no(student_department),
            ))

        db.session.commit()

        welcome_text = (
            f"Hello {name},\n\n"
            f"Your EduAnalytics account has been created.\n"
            f"Role: {role.title()}\n"
            f"Email: {email}\n\n"
            "Use your assigned password to sign in and update your profile after login.\n"
        )
        welcome_html = f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #0a1931; line-height: 1.6;">
            <h2>Welcome to EduAnalytics</h2>
            <p>Hello {name},</p>
            <p>Your EduAnalytics account has been created.</p>
            <p><strong>Role:</strong> {role.title()}<br><strong>Email:</strong> {email}</p>
            <p>Use your assigned password to sign in and update your profile after login.</p>
          </body>
        </html>
        """
        try:
            send_email('Your EduAnalytics account is ready', email, welcome_text, welcome_html)
        except Exception as email_error:
            current_app.logger.warning('Account email could not be sent: %s', email_error)
            flash('Account created, but the welcome email could not be sent.', 'warning')
    except IntegrityError:
        db.session.rollback()
        flash('A user with that email already exists.', 'danger')
        return redirect(url_for('admin.manage_users'))

    flash(f'{role.title()} account created successfully.', 'success')
    return redirect(url_for('admin.manage_users'))


@admin_bp.route('/advisors/create', methods=['POST'])
@login_required
@admin_required
def create_advisor_assignment():
    lecturer_id = request.form.get('lecturer_id')
    department = request.form.get('department', '').strip()
    level = request.form.get('level', '').strip()
    redirect_to = request.form.get('redirect_to', '').strip()
    if not redirect_to.startswith('/admin'):
        redirect_to = ''

    if not lecturer_id or not department or not level:
        flash('Lecturer, department, and level are required for advisor assignment.', 'danger')
        return redirect(redirect_to if redirect_to.startswith('/') else url_for('admin.manage_departments'))
    if not _is_allowed_level(level):
        flash('Advisor assignment level must be between 100 and 400.', 'danger')
        return redirect(redirect_to if redirect_to.startswith('/') else url_for('admin.manage_departments'))

    lecturer = User.query.filter_by(id=int(lecturer_id), role='lecturer').first()
    if not lecturer:
        flash('Selected lecturer was not found.', 'danger')
        return redirect(redirect_to if redirect_to.startswith('/') else url_for('admin.manage_departments'))

    assignment = AdvisorAssignment.query.filter_by(department=department, level=level).first()
    if assignment:
        assignment.lecturer_id = lecturer.id
        flash('Course advisor updated successfully.', 'success')
    else:
        db.session.add(AdvisorAssignment(lecturer_id=lecturer.id, department=department, level=level))
        flash('Course advisor assigned successfully.', 'success')

    db.session.commit()
    return redirect(redirect_to if redirect_to.startswith('/') else url_for('admin.manage_departments', department=department, level=level, role='lecturer'))


@admin_bp.route('/advisors/delete/<int:assignment_id>', methods=['POST'])
@login_required
@admin_required
def delete_advisor_assignment(assignment_id):
    assignment = AdvisorAssignment.query.get_or_404(assignment_id)
    redirect_to = request.form.get('redirect_to', '').strip()
    if not redirect_to.startswith('/admin'):
        redirect_to = ''
    db.session.delete(assignment)
    db.session.commit()
    flash('Course advisor assignment removed.', 'success')
    return redirect(redirect_to if redirect_to.startswith('/') else url_for('admin.manage_departments', department=assignment.department, level=assignment.level, role='lecturer'))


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
    flash('Grades are now recorded by the lecturer assigned to each course.', 'info')
    return redirect(url_for('admin.dashboard'))
