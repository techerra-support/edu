import json
import random
import re
from datetime import datetime
from itertools import product
from pathlib import Path

from app.database import db
from app.models import AdvisorAssignment, Attendance, Course, CourseRegistration, Grade, Student, User


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEMO_DATA_PATH = PROJECT_ROOT / 'data' / 'demo_seed.json'
DEMO_EMAIL_DOMAIN = 'gmail.com'
DEMO_SEED = 20260619
DEMO_STUDENT_COUNT = 399
DEMO_LECTURER_COUNT = 40


def _slug(value):
    return re.sub(r'[^a-z0-9]+', '.', (value or '').lower()).strip('.')


def _load_demo_data():
    with DEMO_DATA_PATH.open('r', encoding='utf-8') as handle:
        return json.load(handle)


def _level_units(config, level, default=3):
    course_units = config.get('course_units', {})
    try:
        return int(course_units.get(level, default))
    except (TypeError, ValueError):
        return default


def seed_shared_courses():
    config = _load_demo_data()
    shared_courses = config.get('shared_courses', [])
    if not shared_courses:
        return 0

    lecturers_by_department = {}
    for lecturer in User.query.filter_by(role='lecturer').order_by(User.department.asc(), User.id.asc()).all():
        lecturers_by_department.setdefault(lecturer.department or '', []).append(lecturer)

    if not lecturers_by_department:
        return 0

    created = 0
    all_lecturers = [lecturer for group in lecturers_by_department.values() for lecturer in group]

    for shared_course in shared_courses:
        code = str(shared_course.get('course_code', '')).strip().upper()
        title = str(shared_course.get('title', '')).strip()
        level = str(shared_course.get('level', '')).strip()
        units = shared_course.get('units', _level_units(config, level, 3))
        departments = shared_course.get('departments', [])
        if not code or not title or not level or not departments:
            continue

        for department in departments:
            dept_name = str(department).strip()
            if not dept_name:
                continue
            lecturer_pool = lecturers_by_department.get(dept_name) or all_lecturers
            lecturer = lecturer_pool[0] if lecturer_pool else None
            existing = Course.query.filter_by(course_code=code, department=dept_name).first()
            if existing:
                existing.title = title
                existing.level = level
                existing.units = units
                if lecturer:
                    existing.lecturer_id = lecturer.id
                continue

            db.session.add(Course(
                course_code=code,
                title=title,
                department=dept_name,
                level=level,
                units=units,
                lecturer_id=lecturer.id if lecturer else None,
            ))
            created += 1

    if created:
        db.session.commit()
    return created


def _pick_name_pairs(first_names, last_names, total, rng):
    pairs = list(product(first_names, last_names))
    rng.shuffle(pairs)
    if total > len(pairs):
        raise ValueError('Not enough unique name combinations in demo data.')
    return pairs[:total]


def _distribute_evenly(total, buckets):
    base = total // buckets
    remainder = total % buckets
    counts = [base] * buckets
    for index in range(remainder):
        counts[index] += 1
    return counts


def _make_email(name, index):
    return f"{_slug(name)}.{index + 1}@{DEMO_EMAIL_DOMAIN}"


def _make_phone(rng, index):
    return f"080{rng.randint(10000000, 99999999):08d}"[:11]


def _make_matric_no(department_code, index):
    year = datetime.utcnow().strftime('%y')
    return f"{department_code}/{year}/{index + 1:03d}"


def _student_band(rng):
    return rng.choices(
        population=['well_doing', 'average', 'medium', 'risky'],
        weights=[0.3, 0.35, 0.2, 0.15],
        k=1,
    )[0]


def _grade_profile(band, rng):
    profiles = {
        'well_doing': {'score': (82, 95), 'attendance': (85, 98)},
        'average': {'score': (68, 81), 'attendance': (75, 90)},
        'medium': {'score': (54, 67), 'attendance': (62, 78)},
        'risky': {'score': (32, 53), 'attendance': (40, 68)},
    }
    profile = profiles[band]
    total_score = round(rng.uniform(*profile['score']), 1)
    attendance_pct = round(rng.uniform(*profile['attendance']), 1)
    assignment_score = round(min(10.0, max(4.0, total_score * 0.11 + rng.uniform(-1.0, 1.0))), 1)
    attendance_score = round(min(10.0, max(3.0, attendance_pct / 10.0)), 1)
    test_score = round(min(20.0, max(5.0, total_score * 0.18 + rng.uniform(-2.0, 2.0))), 1)
    exam_score = round(max(0.0, min(60.0, total_score - assignment_score - attendance_score - test_score)), 1)
    total_score = round(assignment_score + attendance_score + test_score + exam_score, 1)
    return assignment_score, attendance_score, test_score, exam_score, total_score, attendance_pct


def _is_demo_data_present():
    if User.query.filter(User.email.like(f"%@{DEMO_EMAIL_DOMAIN}")).first():
        return True
    return User.query.filter(User.role != 'admin').first() is not None or Course.query.first() is not None


def clear_demo_data():
    for model in (Attendance, Grade, CourseRegistration, AdvisorAssignment, Student, Course, User):
        db.session.query(model).delete(synchronize_session=False)
    db.session.commit()


def seed_demo_data(force=False):
    if not force and _is_demo_data_present():
        return {
            'users': 0,
            'lecturers': 0,
            'students': 0,
            'courses': 0,
            'registrations': 0,
            'grades': 0,
            'attendance': 0,
            'advisor_assignments': 0,
        }

    config = _load_demo_data()
    rng = random.Random(DEMO_SEED)

    first_names = config['name_pools']['first_names']
    last_names = config['name_pools']['last_names']
    lecturer_pairs = _pick_name_pairs(first_names, last_names, DEMO_LECTURER_COUNT, rng)
    student_pairs = _pick_name_pairs(first_names, last_names, DEMO_STUDENT_COUNT, rng)

    departments = config['departments']
    levels = ['100', '200', '300', '400']

    lecturers_by_department = {department['name']: [] for department in departments}
    student_band_by_user_id = {}
    student_sequence_by_department = {department['code']: 0 for department in departments}
    created = {
        'users': 0,
        'lecturers': 0,
        'students': 0,
        'courses': 0,
        'registrations': 0,
        'grades': 0,
        'attendance': 0,
        'advisor_assignments': 0,
    }

    lecturer_index = 0
    for department in departments:
        dept_name = department['name']
        for _ in range(8):
            first_name, last_name = lecturer_pairs[lecturer_index]
            lecturer_index += 1
            lecturer_name = f"{first_name} {last_name}"
            lecturer_email = _make_email(lecturer_name, lecturer_index)
            lecturer = User(
                name=lecturer_name,
                email=lecturer_email,
                role='lecturer',
                gender=rng.choice(['female', 'male', 'other']),
                department=dept_name,
            )
            lecturer.set_password('123456')
            db.session.add(lecturer)
            db.session.flush()
            lecturers_by_department[dept_name].append(lecturer)
            created['users'] += 1
            created['lecturers'] += 1

    student_index = 0
    cohort_counts = _distribute_evenly(DEMO_STUDENT_COUNT, len(departments) * len(levels))
    cohort_iter = iter(cohort_counts)
    for department in departments:
        dept_name = department['name']
        dept_code = department['code']
        for level in levels:
            cohort_size = next(cohort_iter)
            for _ in range(cohort_size):
                first_name, last_name = student_pairs[student_index]
                student_index += 1
                student_name = f"{first_name} {last_name}"
                student_email = _make_email(student_name, student_index)
                band = _student_band(rng)
                student = User(
                    name=student_name,
                    email=student_email,
                    role='student',
                    gender=rng.choice(['female', 'male', 'other']),
                )
                student.set_password('123456')
                db.session.add(student)
                db.session.flush()

                student_band_by_user_id[student.id] = band
                student_sequence_by_department[dept_code] += 1
                profile = Student(
                    user_id=student.id,
                    matric_no=_make_matric_no(dept_code, student_sequence_by_department[dept_code] - 1),
                    department=dept_name,
                    level=level,
                    phone=_make_phone(rng, student_index),
                )
                db.session.add(profile)
                created['users'] += 1
                created['students'] += 1

    db.session.flush()

    for department in departments:
        dept_name = department['name']
        dept_code = department['code']
        lecturer_cycle = lecturers_by_department[dept_name]
        lecturer_cursor = 0
        for level in levels:
            titles = department['courses'][level]
            units = _level_units(config, level, 3)
            for course_offset, title in enumerate(titles, start=1):
                lecturer = lecturer_cycle[lecturer_cursor % len(lecturer_cycle)]
                lecturer_cursor += 1
                course = Course(
                    course_code=f"{dept_code}{level[0]}{course_offset:02d}",
                    title=title,
                    department=dept_name,
                    level=level,
                    units=units,
                    lecturer_id=lecturer.id,
                )
                db.session.add(course)
                created['courses'] += 1

    db.session.flush()

    courses_by_department_level = {}
    for course in Course.query.all():
        courses_by_department_level.setdefault((course.department, course.level), []).append(course)

    students = Student.query.join(User, Student.user_id == User.id).order_by(User.name.asc()).all()

    for department in departments:
        dept_name = department['name']
        dept_code = department['code']
        advisor_pool = lecturers_by_department[dept_name]
        for level_index, level in enumerate(levels):
            advisor = advisor_pool[level_index % len(advisor_pool)]
            db.session.add(AdvisorAssignment(
                lecturer_id=advisor.id,
                department=dept_name,
                level=level,
            ))
            created['advisor_assignments'] += 1

    db.session.flush()

    students_by_cohort = {}
    for student in students:
        students_by_cohort.setdefault((student.department, student.level), []).append(student)

    for (dept_name, level), cohort_students in students_by_cohort.items():
        cohort_courses = courses_by_department_level.get((dept_name, level), [])
        if not cohort_courses:
            continue
        for student in cohort_students:
            band = student_band_by_user_id[student.user_id]
            selected_courses = cohort_courses[:4]
            for course in selected_courses:
                existing_registration = CourseRegistration.query.filter_by(student_id=student.id, course_id=course.id).first()
                if existing_registration:
                    continue
                db.session.add(CourseRegistration(student_id=student.id, course_id=course.id))
                created['registrations'] += 1

                assignment_score, attendance_score, test_score, exam_score, total_score, attendance_pct = _grade_profile(band, rng)
                db.session.add(Grade(
                    student_id=student.id,
                    course_id=course.id,
                    assignment_score=assignment_score,
                    attendance_score=attendance_score,
                    test_score=test_score,
                    exam_score=exam_score,
                    score=total_score,
                    session_name='2025/2026',
                    semester='First',
                ))
                db.session.add(Attendance(
                    student_id=student.id,
                    course_id=course.id,
                    percentage=attendance_pct,
                ))
                created['grades'] += 1
                created['attendance'] += 1

    db.session.commit()
    seed_shared_courses()
    return created
