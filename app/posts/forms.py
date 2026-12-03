from datetime import datetime

from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    DateTimeLocalField,
    SelectField,
    SelectMultipleField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Length, ValidationError

from app import db
from app.users.models import User

from .models import CATEGORIES, Tag


class ChoiceSelectField(SelectField):
    """SelectField з українським повідомленням, якщо прийшло значення не зі списку."""

    def pre_validate(self, form):
        values = [value for value, _ in self.choices]
        if self.data not in values:
            raise ValidationError("Оберіть значення зі списку.")


class PostForm(FlaskForm):
    title = StringField(
        "Заголовок",
        validators=[
            DataRequired(message="Вкажіть заголовок."),
            Length(min=2, max=150, message="Заголовок має містити від 2 до 150 символів."),
        ],
    )
    content = TextAreaField(
        "Текст поста",
        render_kw={"rows": 5, "cols": 40},
        validators=[DataRequired(message="Напишіть текст поста.")],
    )
    is_active = BooleanField("Активний пост (показувати у списку)", default=True)
    publish_date = DateTimeLocalField(
        "Дата публікації",
        format="%Y-%m-%dT%H:%M",
        default=datetime.now,  # функція, а не datetime.now(): так дата береться в момент відкриття форми
        validators=[DataRequired(message="Вкажіть дату й час публікації.")],
    )
    category = ChoiceSelectField(
        "Категорія",
        choices=CATEGORIES,
        validators=[DataRequired(message="Оберіть категорію.")],
    )
    author_id = ChoiceSelectField("Автор", coerce=int, default=0)
    tags = SelectMultipleField("Теги", coerce=int)
    submit = SubmitField("Зберегти")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Список авторів береться з БД щоразу, коли створюється форма (синтаксис SQLAlchemy 2.0)
        users = db.session.scalars(db.select(User).order_by(User.id)).all()
        self.author_id.choices = [(0, "Anonymous")] + [(u.id, u.username) for u in users]

        tags = db.session.scalars(db.select(Tag).order_by(Tag.name)).all()
        self.tags.choices = [(t.id, t.name) for t in tags]


class DeletePostForm(FlaskForm):
    """Порожня форма: потрібна лише для CSRF-токена під час видалення."""
    submit = SubmitField("Так, видалити")
