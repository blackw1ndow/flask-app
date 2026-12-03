from flask import Blueprint

users_bp = Blueprint("users", __name__, template_folder="templates")

from . import models, views  # noqa: E402,F401  models — для Flask-Migrate
