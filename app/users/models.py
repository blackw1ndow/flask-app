from flask_login import UserMixin
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash as werkzeug_check

from app import bcrypt, db, login_manager


@login_manager.user_loader
def load_user(user_id):
    """Flask-Login зберігає в сесії id як рядок, тому перетворюємо на int."""
    return db.session.get(User, int(user_id))


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)  # тут зберігається хеш пароля

    # Один користувач — багато постів; разом із користувачем видаляються і його пости
    posts: Mapped[list["Post"]] = relationship(back_populates="user", cascade="all, delete-orphan")

    def set_password(self, raw_password):
        """Хешує пароль через Flask-Bcrypt і зберігає хеш (сам пароль не зберігається)."""
        self.password = bcrypt.generate_password_hash(raw_password).decode("utf-8")

    def check_password(self, raw_password):
        """Порівнює введений пароль із хешем у БД."""
        if self.has_legacy_hash:
            # Користувачі, створені в lab8, мають хеш werkzeug (pbkdf2/scrypt), а не bcrypt
            return werkzeug_check(self.password, raw_password)
        return bcrypt.check_password_hash(self.password, raw_password)

    @property
    def has_legacy_hash(self):
        """True, якщо пароль захешовано не bcrypt (хеші bcrypt починаються з $2)."""
        return not self.password.startswith("$2")

    def __repr__(self):
        return f"<User(id={self.id}, username={self.username!r})>"
