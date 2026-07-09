from email.message import EmailMessage
import smtplib

from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired


EDIT_ACCESS_SALT = 'student-edit-access'


def _serializer():
    secret_key = current_app.config['SECRET_KEY']
    return URLSafeTimedSerializer(secret_key, salt=EDIT_ACCESS_SALT)


def build_edit_access_token(request_id, student_id, lecturer_id):
    payload = {
        'request_id': request_id,
        'student_id': student_id,
        'lecturer_id': lecturer_id,
    }
    return _serializer().dumps(payload)


def verify_edit_access_token(token, max_age=None):
    serializer = _serializer()
    token_max_age = max_age or current_app.config.get('EDIT_ACCESS_TOKEN_MAX_AGE', 60 * 60 * 24 * 7)
    try:
        return serializer.loads(token, max_age=token_max_age)
    except (BadSignature, SignatureExpired):
        return None


def _smtp_settings():
    smtp_host = current_app.config.get('SMTP_HOST') or 'smtp.gmail.com'
    smtp_port = int(current_app.config.get('SMTP_PORT') or 587)
    smtp_username = current_app.config.get('SMTP_USERNAME') or current_app.config.get('EMAIL_FROM') or 'favourome27@gmail.com'
    smtp_password = current_app.config.get('SMTP_PASSWORD') or 'fav27'
    smtp_use_tls = bool(current_app.config.get('SMTP_USE_TLS', True))
    from_email = current_app.config.get('EMAIL_FROM') or smtp_username
    return smtp_host, smtp_port, smtp_username, smtp_password, smtp_use_tls, from_email


def send_email(subject, to_email, text_body, html_body=None):
    smtp_host, smtp_port, smtp_username, smtp_password, smtp_use_tls, from_email = _smtp_settings()

    message = EmailMessage()
    message['Subject'] = subject
    message['From'] = from_email
    message['To'] = to_email
    message.set_content(text_body)
    if html_body:
        message.add_alternative(html_body, subtype='html')

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as smtp:
            if smtp_use_tls:
                smtp.starttls()
            if smtp_username and smtp_password:
                smtp.login(smtp_username, smtp_password)
            smtp.send_message(message)
        return True
    except Exception as exc:
        current_app.logger.warning('Email could not be sent: %s', exc)
        return False


def send_student_edit_access_email(student_email, student_name, lecturer_name, consent_url):
    smtp_host = current_app.config.get('SMTP_HOST') or 'smtp.gmail.com'
    if not smtp_host:
        current_app.logger.warning('SMTP host is not configured. Skipping student edit access email.')
        return False

    _, _, _, _, _, from_email = _smtp_settings()

    text_body = (
        f"Hello {student_name or 'student'},\n\n"
        f"{lecturer_name or 'Your advisor'} requested permission to update your student details.\n"
        f"To review and approve the request, open this link:\n{consent_url}\n\n"
        "If you did not expect this request, you can ignore this email.\n"
        "The link expires automatically for your security.\n"
    )
    html_body = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #0a1931; line-height: 1.6;">
        <h2>Approve advisor access</h2>
        <p>Hello {student_name or 'student'},</p>
        <p>{lecturer_name or 'Your advisor'} requested permission to update your student details.</p>
        <p>
          <a href="{consent_url}" style="display:inline-block;padding:12px 18px;border-radius:10px;background:#1a3d63;color:#ffffff;text-decoration:none;font-weight:700;">
            Review and Approve
          </a>
        </p>
        <p>If you did not expect this request, you can ignore this email. The link expires automatically for your security.</p>
      </body>
    </html>
    """

    return send_email(
        'Approve advisor access to your student details',
        student_email,
        text_body,
        html_body,
    )
