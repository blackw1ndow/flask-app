from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp, ValidationError

from app import db

from .models import User


class RegistrationForm(FlaskForm):
    username = StringField(
        "Ім'я користувача",
        validators=[
            DataRequired(message="Вкажіть ім'я користувача."),
            Length(min=4, max=14, message="Ім'я має містити від 4 до 14 символів."),
            Regexp(
                r"^[A-Za-z][A-Za-z0-9_.]*$",
                message="Ім'я має починатися з літери й містити лише латинські літери, цифри, крапки або «_».",
            ),
        ],
    )
    email = EmailField(
        "Email",
        validators=[
            DataRequired(message="Вкажіть email."),
            Email(message="Неправильний формат email."),
        ],
    )
    password = PasswordField(
        "Пароль",
        validators=[
            DataRequired(message="Вкажіть пароль."),
            Length(min=6, message="Пароль має містити щонайменше 6 символів."),
        ],
    )
    confirm_password = PasswordField(
        "Повторіть пароль",
        validators=[
            DataRequired(message="Повторіть пароль."),
            EqualTo("password", message="Паролі не збігаються."),
        ],
    )
    submit = SubmitField("Зареєструватися")

    # Методи validate_<поле> WTForms викликає автоматично після звичайних валідаторів
    def validate_username(self, field):
        if db.session.scalar(db.select(User).filter_by(username=field.data)):
            raise ValidationError("Таке ім'я вже зайняте. Оберіть інше.")

    def validate_email(self, field):
        if db.session.scalar(db.select(User).filter_by(email=field.data.strip().lower())):
            raise ValidationError("Цей email уже зареєстровано.")


class LoginForm(FlaskForm):
    email = EmailField(
        "Email",
        validators=[
            DataRequired(message="Вкажіть email."),
            Email(message="Неправильний формат email."),
        ],
    )
    password = PasswordField("Пароль", validators=[DataRequired(message="Вкажіть пароль.")])
    remember = BooleanField("Запам'ятати мене")
    submit = SubmitField("Увійти")
