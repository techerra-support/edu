from flask import Flask
from flask_login import LoginManager
from app.database import db
from app.models import User, AcademicPeriod, StudentEditAccess
from sqlalchemy import inspect, text
from typing import cast
import os
from pathlib import Path


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'edu-secret-key-2024')
    app.config['SQLALCHEMY_DATABASE_URI'] = _get_database_uri(app)
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['TEMPLATES_AUTO_RELOAD'] = True
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True}
    app.config['SMTP_HOST'] = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
    app.config['SMTP_PORT'] = int(os.environ.get('SMTP_PORT', '587'))
    app.config['SMTP_USERNAME'] = os.environ.get('SMTP_USERNAME', 'favourome27@gmail.com')
    app.config['SMTP_PASSWORD'] = os.environ.get('SMTP_PASSWORD', 'fav27')
    app.config['SMTP_USE_TLS'] = os.environ.get('SMTP_USE_TLS', 'true').lower() not in ('0', 'false', 'no')
    app.config['EMAIL_FROM'] = os.environ.get('EMAIL_FROM', 'favourome27@gmail.com')
    app.config['EDIT_ACCESS_TOKEN_MAX_AGE'] = int(os.environ.get('EDIT_ACCESS_TOKEN_MAX_AGE', str(60 * 60 * 24 * 7)))
    app.config['SEED_DEMO_DATA'] = os.environ.get('SEED_DEMO_DATA', 'true').lower() not in ('0', 'false', 'no')
    app.config['RESET_AND_SEED_DEMO_DATA'] = os.environ.get('RESET_AND_SEED_DEMO_DATA', 'false').lower() in ('1', 'true', 'yes')
    app.config['DEFAULT_ADMIN_EMAIL'] = os.environ.get('DEFAULT_ADMIN_EMAIL', 'favourome27@gmail.com')
    app.config['DEFAULT_ADMIN_PASSWORD'] = os.environ.get('DEFAULT_ADMIN_PASSWORD', '123456')
    app.config['RESET_DEFAULT_ADMIN'] = os.environ.get('RESET_DEFAULT_ADMIN', 'false').lower() in ('1', 'true', 'yes')

    db.init_app(app)

    login_manager = LoginManager(app)
    setattr(login_manager, 'login_view', cast(str, 'auth.login'))
    login_manager.login_message_category = 'info'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.context_processor
    def inject_academic_period():
        return {
            'active_period': _get_or_create_academic_period(),
            **_get_notification_counts(),
        }

    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.student import student_bp
    from app.routes.lecturer import lecturer_bp
    from app.routes.admin import admin_bp
    from app.routes.chat import chat_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(lecturer_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(chat_bp)

    with app.app_context():
        db.create_all()
        _upgrade_schema()
        _seed_admin()
        if app.config['RESET_AND_SEED_DEMO_DATA']:
            _reset_and_seed_demo_dataset()
        elif app.config['SEED_DEMO_DATA']:
            _seed_demo_dataset()

    app.jinja_env.auto_reload = True
    return app


def _get_database_uri(app):
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        if database_url.startswith('postgres://'):
            return database_url.replace('postgres://', 'postgresql://', 1)
        if database_url.startswith('sqlite:///'):
            sqlite_target = database_url[len('sqlite:///'):]
            if sqlite_target and sqlite_target != ':memory:':
                sqlite_path = Path(sqlite_target)
                if not sqlite_path.is_absolute():
                    sqlite_path = Path.cwd() / sqlite_path
                sqlite_path.parent.mkdir(parents=True, exist_ok=True)
                return f"sqlite:///{sqlite_path.resolve().as_posix()}"
        return database_url

    os.makedirs(app.instance_path, exist_ok=True)
    database_path = Path(app.instance_path) / 'education.db'
    return f"sqlite:///{database_path.as_posix()}"


def _seed_admin():
    from app.models import User
    from app.database import db
    admin_email = os.environ.get('DEFAULT_ADMIN_EMAIL', 'favourome27@gmail.com')
    admin_password = os.environ.get('DEFAULT_ADMIN_PASSWORD', '123456')
    reset_default_admin = os.environ.get('RESET_DEFAULT_ADMIN', 'false').lower() in ('1', 'true', 'yes')

    admin = User.query.filter_by(email=admin_email).first()
    if not admin:
        admin = User(name='Administrator', email=admin_email, role='admin')
        admin.set_password(admin_password)
        db.session.add(admin)
        db.session.commit()
    elif reset_default_admin:
        admin.set_password(admin_password)
        db.session.commit()


def _seed_demo_dataset():
    from app.seeders.demo import seed_demo_data, seed_shared_courses

    summary = seed_demo_data()
    shared_courses = seed_shared_courses()
    if any(summary.values()) or shared_courses:
        print(
            "Seeded demo dataset: "
            f"{summary['students']} students, {summary['lecturers']} lecturers, "
            f"{summary['courses']} courses, {summary['grades']} grades"
            + (f", plus {shared_courses} shared course offering(s)." if shared_courses else ".")
        )


def _reset_and_seed_demo_dataset():
    from app.seeders.demo import clear_demo_data, seed_demo_data, seed_shared_courses

    clear_demo_data()
    _seed_admin()
    summary = seed_demo_data(force=True)
    shared_courses = seed_shared_courses()
    print(
        "Reset and seeded demo dataset: "
        f"{summary['students']} students, {summary['lecturers']} lecturers, "
        f"{summary['courses']} courses, {summary['grades']} grades"
        + (f", plus {shared_courses} shared course offering(s)." if shared_courses else ".")
    )


def _get_or_create_academic_period():
    period = AcademicPeriod.query.first()
    if not period:
        period = AcademicPeriod(session_name='2025/2026', semester_name='First')
        db.session.add(period)
        db.session.commit()
    return period


def _get_notification_counts():
    from flask_login import current_user

    counts = {'nav_badges': {'edit_access_requests': 0}}
    if not current_user.is_authenticated:
        return counts

    badge_count = 0
    if current_user.role == 'lecturer':
        badge_count = StudentEditAccess.query.filter_by(lecturer_id=current_user.id, student_approved=False).count()
    elif current_user.role == 'student' and current_user.student_profile:
        badge_count = StudentEditAccess.query.filter_by(student_id=current_user.student_profile.id, student_approved=False).count()
    elif current_user.role == 'admin':
        badge_count = StudentEditAccess.query.filter_by(student_approved=False).count()

    counts['nav_badges']['edit_access_requests'] = badge_count
    return counts


def _upgrade_schema():
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    if 'student' not in tables:
        return

    user_columns = {column['name'] for column in inspector.get_columns('user')}
    if 'department' not in user_columns:
        with db.engine.begin() as connection:
            connection.execute(text("ALTER TABLE user ADD COLUMN department VARCHAR(100)"))
    if 'gender' not in user_columns:
        with db.engine.begin() as connection:
            connection.execute(text("ALTER TABLE user ADD COLUMN gender VARCHAR(20)"))

    student_columns = {column['name'] for column in inspector.get_columns('student')}
    statements = []

    if 'matric_no' not in student_columns:
        statements.append("ALTER TABLE student ADD COLUMN matric_no VARCHAR(40)")
    if 'phone' not in student_columns:
        statements.append("ALTER TABLE student ADD COLUMN phone VARCHAR(30)")

    if statements:
        with db.engine.begin() as connection:
            for statement in statements:
                connection.execute(text(statement))

    if 'course' in tables:
        course_columns = {column['name'] for column in inspector.get_columns('course')}
        if 'level' not in course_columns:
            with db.engine.begin() as connection:
                connection.execute(text("ALTER TABLE course ADD COLUMN level VARCHAR(50)"))
        if 'units' not in course_columns:
            with db.engine.begin() as connection:
                connection.execute(text("ALTER TABLE course ADD COLUMN units INTEGER DEFAULT 3"))
                connection.execute(text("UPDATE course SET units = 3 WHERE units IS NULL"))
        _upgrade_course_units()
        _upgrade_course_table_for_shared_departments()

    grade_columns = {column['name'] for column in inspector.get_columns('grade')}
    grade_statements = []
    if 'assignment_score' not in grade_columns:
        grade_statements.append("ALTER TABLE grade ADD COLUMN assignment_score FLOAT DEFAULT 0")
    if 'attendance_score' not in grade_columns:
        grade_statements.append("ALTER TABLE grade ADD COLUMN attendance_score FLOAT DEFAULT 0")
    if 'test_score' not in grade_columns:
        grade_statements.append("ALTER TABLE grade ADD COLUMN test_score FLOAT DEFAULT 0")
    if 'exam_score' not in grade_columns:
        grade_statements.append("ALTER TABLE grade ADD COLUMN exam_score FLOAT DEFAULT 0")
    if grade_statements:
        with db.engine.begin() as connection:
            for statement in grade_statements:
                connection.execute(text(statement))

    if 'course_registration' not in tables:
        db.metadata.tables['course_registration'].create(db.engine)

    if 'academic_period' not in tables:
        db.metadata.tables['academic_period'].create(db.engine)

    if 'student_edit_access' not in tables:
        db.metadata.tables['student_edit_access'].create(db.engine)

    grade_columns = {column['name'] for column in inspector.get_columns('grade')}
    if 'session_name' not in grade_columns:
        with db.engine.begin() as connection:
            connection.execute(text("ALTER TABLE grade ADD COLUMN session_name VARCHAR(20) DEFAULT '2025/2026'"))


def _upgrade_course_table_for_shared_departments():
    if db.engine.dialect.name != 'sqlite':
        return

    with db.engine.connect() as connection:
        course_sql = connection.execute(
            text("SELECT sql FROM sqlite_master WHERE type='table' AND name='course'")
        ).scalar()

    if not course_sql:
        return

    normalized = ' '.join(course_sql.upper().split())
    if 'UNIQUE (COURSE_CODE)' not in normalized:
        return
    if 'COURSE_CODE, DEPARTMENT' in normalized or 'UQ_COURSE_CODE_DEPARTMENT' in normalized:
        return

    with db.engine.begin() as connection:
        connection.execute(text("PRAGMA foreign_keys=OFF"))
        connection.execute(text("ALTER TABLE course RENAME TO course_legacy"))
        db.metadata.tables['course'].create(connection)
        connection.execute(text("""
            INSERT INTO course (id, course_code, title, department, level, lecturer_id, created_at, units)
            SELECT id, course_code, title, COALESCE(department, 'General'), level, lecturer_id, created_at, COALESCE(units, 3)
            FROM course_legacy
        """))
        connection.execute(text("DROP TABLE course_legacy"))
        connection.execute(text("PRAGMA foreign_keys=ON"))


def _upgrade_course_units():
    if 'course' not in inspect(db.engine).get_table_names():
        return

    with db.engine.begin() as connection:
        connection.execute(text("""
            UPDATE course
            SET units = CASE
                WHEN level IN ('100', '200') THEN 2
                WHEN level IN ('300', '400') THEN 3
                WHEN level = '500' THEN 4
                ELSE COALESCE(units, 3)
            END
            WHERE units IS NULL OR units = 3
        """))
