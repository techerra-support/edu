from flask import Flask
from flask_login import LoginManager
from app.database import db
from app.models import User
import os


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'edu-secret-key-2024')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///education.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    login_manager = LoginManager(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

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
        _seed_admin()

    return app


def _seed_admin():
    from app.models import User
    from app.database import db
    admin = User.query.filter_by(email='admin@edu.com').first()
    if not admin:
        admin = User(name='Administrator', email='admin@edu.com', role='admin')
        admin.set_password('didi5566')
        db.session.add(admin)
        db.session.commit()
    else:
        admin.set_password('didi5566')
        db.session.commit()
