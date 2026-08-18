# Prefer Flask-WTF's FlaskForm; fall back to WTForms.Form if Flask-WTF isn't installed
try:
    from flask_wtf import FlaskForm
except Exception:
    from wtforms.form import Form as FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SubmitField, SelectField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Regexp, ValidationError
from ..models import User
# Optional package: email_validator. Provide a small fallback to avoid breaking app when it's missing.
try:
    from email_validator import validate_email, EmailNotValidError
except Exception:
    import re as _re

    class EmailNotValidError(ValueError):
        pass

    def validate_email(email, check_deliverability=False):
        if not _re.match(r"[^@]+@[^@]+\.[^@]+", email):
            raise EmailNotValidError("Invalid email address")
        return {"email": email}

import re

# Allowed talukas (in lowercase) for Solapur district. Update this list to match your allowed talukas.
ALLOWED_SOLAPUR_TALUKAS = {
    'north solapur', 'south solapur', 'solapur', 'akkalkot', 'barshi', 'karmala', 'madha', 'malshiras', 'mangalwedha', 'mohol', 'pandharpur', 'sangola'
}

# Produce choices for SelectField (value, label). Use Title case for option values to match user-visible labels.
TALUKA_CHOICES = [(t.title(), t.title()) for t in sorted(ALLOWED_SOLAPUR_TALUKAS)]

# Optional mapping of taluka -> allowed villages (lowercase). Leave empty sets to accept any village for that taluka.
ALLOWED_SOLAPUR_VILLAGES = {
    # 'akkalkot': {'village1', 'village2'},
}

class FarmerRegistrationForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    phone = StringField('Phone', validators=[Length(max=10), Regexp(r'^\d{10}$', message='Enter a 10-digit phone number')])
    address = TextAreaField('Address', validators=[Length(max=500)])

    def validate_phone(self, field):
        # If provided, phone must be exactly 10 digits (Indian mobile number format)
        if field.data:
            phone = field.data.strip()
            if not phone.isdigit() or len(phone) != 10:
                raise ValidationError('Phone number must be exactly 10 digits.')
    village = StringField('Village', validators=[DataRequired(), Length(max=120)])
    taluka = SelectField('Taluka', choices=TALUKA_CHOICES, validators=[DataRequired()])
    district = SelectField('District', choices=[('Solapur','Solapur')], validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password', message='Passwords must match')])
    submit = SubmitField('Create Farmer Account')


class TraderRegistrationForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    phone = StringField('Phone', validators=[Length(max=10), Regexp(r'^\d{10}$', message='Enter a 10-digit phone number')])
    address = TextAreaField('Business Address', validators=[Length(max=500)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password', message='Passwords must match')])
    submit = SubmitField('Create Trader Account')

    def validate_email(self, field):
        # Validate syntax only; skip deliverability checks to avoid DNS/MX lookup failures in dev/tests
        try:
            validate_email(field.data.strip(), check_deliverability=False)
        except EmailNotValidError:
            raise ValidationError('Please enter a valid email address.')
        if User.query.filter_by(email=field.data.strip().lower()).first():
            raise ValidationError('Email already registered.')

    def validate_password(self, field):
        pwd = field.data or ''
        if len(pwd) < 6 or not re.search(r'[A-Za-z]', pwd) or not re.search(r'\d', pwd):
            raise ValidationError('Password must be at least 6 characters and include letters and numbers.')

