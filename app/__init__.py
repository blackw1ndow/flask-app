import logging
import os

from flask import Flask, render_template
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

from .config import config


class Base(DeclarativeBase):
    # Єдиний стиль імен обмежень: Alembic генерує передбачувані імена,
    # і міграції з зовнішніми ключами в SQLite не треба правити вручну
    metadata = MetaData(naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    })


db = SQLAlchemy(model_class=Base)
migrate = Migrate()
bcrypt = Bcrypt()
login_manager = LoginManager()


def setup_contact_logger(path):
    """Пише дані з форми контактів у окремий лог-файл."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    logger = logging.getLogger("contacts")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    # Якщо логер уже пише в інший файл (наприклад, у тестах), замінюємо обробник
    for handler in list(logger.handlers):
        if getattr(handler, "baseFilename", None) != os.path.abspath(path):
            logger.removeHandler(handler)
            handler.close()
    if not logger.handlers:
        handler = logging.FileHandler(path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        logger.addHandler(handler)


def create_app(config_name=None):
    """Application factory: створює застосунок під потрібний режим."""
    config_name = config_name or os.environ.get("FLASK_CONFIG", "default")

    app = Flask(__name__)
    app.config.from_object(config[config_name])

    db.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    login_manager.init_app(app)

    # Куди перенаправляти неавторизованих користувачів і з яким повідомленням
    login_manager.login_view = "users.login"
    login_manager.login_message = "Будь ласка, увійдіть, щоб відкрити цю сторінку."
    login_manager.login_message_category = "warning"
    setup_contact_logger(app.config["CONTACT_LOG_FILE"])

    from .views import main_bp
    from .users import users_bp
    from .products import products_bp
    from .posts import post_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(users_bp, url_prefix="/users")
    app.register_blueprint(products_bp, url_prefix="/product")
    app.register_blueprint(post_bp, url_prefix="/post")

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html", title="Сторінку не знайдено"), 404

    return app
