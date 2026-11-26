import unittest

from app import create_app, db
from app.users.models import User


class RegistrationLoginTestCase(unittest.TestCase):
    """Lab9: реєстрація, вхід за хешем пароля, Flask-Login, профіль, список користувачів."""

    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    # ---------- допоміжні ----------

    def add_user(self, username="oscar", email="oscar@gmail.com", password="secret1"):
        with self.app.app_context():
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            return user.id

    def register(self, **kwargs):
        data = {"username": "oscar", "email": "oscar@gmail.com",
                "password": "secret1", "confirm_password": "secret1"}
        data.update(kwargs)
        return self.client.post("/users/register", data=data)

    def login(self, email="oscar@gmail.com", password="secret1", remember=False):
        data = {"email": email, "password": password}
        if remember:
            data["remember"] = "y"
        return self.client.post("/users/login", data=data)

    def get_user(self, username):
        with self.app.app_context():
            return db.session.scalar(db.select(User).filter_by(username=username))

    # ---------- Views: сторінки відкриваються ----------

    def test_register_page_loads(self):
        response = self.client.get("/users/register")
        self.assertEqual(response.status_code, 200)
        text = response.get_data(as_text=True)
        for field in ('name="username"', 'name="email"', 'name="password"', 'name="confirm_password"'):
            self.assertIn(field, text)

    def test_login_page_loads(self):
        response = self.client.get("/users/login")
        self.assertEqual(response.status_code, 200)
        text = response.get_data(as_text=True)
        for field in ('name="email"', 'name="password"', 'name="remember"'):
            self.assertIn(field, text)

    # ---------- Хешування ----------

    def test_password_is_hashed_with_bcrypt(self):
        self.add_user()
        user = self.get_user("oscar")
        self.assertNotEqual(user.password, "secret1")
        self.assertTrue(user.password.startswith("$2b$"))   # формат bcrypt
        with self.app.app_context():
            self.assertTrue(user.check_password("secret1"))
            self.assertFalse(user.check_password("wrong"))

    # ---------- Реєстрація ----------

    def test_register_saves_user(self):
        response = self.register()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/users/login")
        user = self.get_user("oscar")
        self.assertIsNotNone(user)
        self.assertEqual(user.email, "oscar@gmail.com")
        self.assertTrue(user.password.startswith("$2b$"))
        page = self.client.get("/users/login")
        self.assertIn("Акаунт oscar створено".encode(), page.data)

    def test_register_existing_user(self):
        self.add_user()
        response = self.register()
        self.assertEqual(response.status_code, 200)
        text = response.get_data(as_text=True)
        self.assertIn("Таке ім&#39;я вже зайняте", text)
        self.assertIn("Цей email уже зареєстровано", text)
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count()).select_from(User)), 1)

    def test_register_email_case_insensitive(self):
        self.add_user()
        response = self.register(username="oscar2", email="OSCAR@Gmail.com")
        self.assertIn("Цей email уже зареєстровано".encode(), response.data)

    def test_register_validation_errors(self):
        response = self.register(username="1x", email="bad", password="123", confirm_password="456")
        text = response.get_data(as_text=True)
        self.assertIn("від 4 до 14 символів", text)
        self.assertIn("Неправильний формат email", text)
        self.assertIn("щонайменше 6 символів", text)
        self.assertIn("Паролі не збігаються", text)
        self.assertIsNone(self.get_user("1x"))

    # ---------- Вхід ----------

    def test_login_success(self):
        self.add_user()
        response = self.login()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/users/account")
        page = self.client.get("/users/account")
        text = page.get_data(as_text=True)
        self.assertIn("Вхід успішний", text)
        self.assertIn("Вітаємо, oscar!", text)
        self.assertIn("oscar@gmail.com", text)

    def test_login_user_puts_id_in_session(self):
        user_id = self.add_user()
        self.login()
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["_user_id"], str(user_id))   # login_user зберігає id рядком

    def test_remember_me_sets_cookie(self):
        self.add_user()
        self.login(remember=True)
        self.assertIsNotNone(self.client.get_cookie("remember_token"))

    def test_login_redirects_to_next(self):
        self.add_user()
        response = self.client.post("/users/login?next=/users/all",
                                    data={"email": "oscar@gmail.com", "password": "secret1"})
        self.assertEqual(response.headers["Location"], "/users/all")

    def test_login_ignores_external_next(self):
        self.add_user()
        response = self.client.post("/users/login?next=https://evil.example.com/",
                                    data={"email": "oscar@gmail.com", "password": "secret1"})
        self.assertEqual(response.headers["Location"], "/users/account")

    def test_login_wrong_password(self):
        self.add_user()
        response = self.login(password="wrong")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Неправильний email або пароль".encode(), response.data)
        self.assertEqual(self.client.get("/users/account").status_code, 302)

    def test_login_unknown_email(self):
        response = self.login(email="nobody@example.com")
        self.assertIn("Неправильний email або пароль".encode(), response.data)

    def test_login_with_legacy_lab8_hash(self):
        """Користувач з lab8 (хеш werkzeug) входить, і хеш переводиться на bcrypt."""
        from werkzeug.security import generate_password_hash
        with self.app.app_context():
            db.session.add(User(username="user1", email="user1@example.com",
                                password=generate_password_hash("qwerty")))
            db.session.commit()
        response = self.login(email="user1@example.com", password="qwerty")
        self.assertEqual(response.headers["Location"], "/users/account")
        self.assertTrue(self.get_user("user1").password.startswith("$2b$"))

    # ---------- Вихід ----------

    def test_logout(self):
        self.add_user()
        self.login()
        response = self.client.post("/users/logout", follow_redirects=True)
        self.assertEqual(response.request.path, "/users/login")
        self.assertIn("Ви вийшли".encode(), response.data)
        with self.client.session_transaction() as sess:
            self.assertNotIn("_user_id", sess)                    # logout_user очистив сесію
        self.assertEqual(self.client.get("/users/account").status_code, 302)

    # ---------- Меню ----------

    def test_menu_for_guest_and_user(self):
        guest = self.client.get("/homepage").get_data(as_text=True)
        self.assertIn("Реєстрація", guest)
        self.assertIn('href="/users/login"', guest)
        self.assertNotIn("Вихід", guest)
        self.add_user()
        self.login()
        user = self.client.get("/homepage").get_data(as_text=True)
        self.assertNotIn("Реєстрація", user)
        self.assertIn("Профіль", user)
        self.assertIn("Вихід", user)

    # ---------- Список користувачів ----------

    def test_users_list(self):
        self.add_user()
        self.add_user("viktoria_20", "viktoria_20@gmail.com")
        self.login()
        text = self.client.get("/users/all").get_data(as_text=True)
        self.assertIn("Список користувачів (2)", text)
        self.assertIn("viktoria_20@gmail.com", text)

    def test_users_list_empty_message(self):
        """Шаблон списку показує повідомлення, коли користувачів немає."""
        from flask import render_template
        with self.app.test_request_context("/users/all"):
            html = render_template("users/users_list.html", title="Користувачі", users=[])
        self.assertIn("Список користувачів (0)", html)
        self.assertIn("Користувачів ще немає", html)

    # ---------- Захист сторінок @login_required ----------

    def test_protected_pages_redirect_to_login(self):
        for url in ("/users/account", "/users/all", "/users/profile"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.headers["Location"].startswith("/users/login?next="), url)
        page = self.client.get("/users/all", follow_redirects=True)
        self.assertIn("Будь ласка, увійдіть".encode(), page.data)

    def test_register_redirects_logged_in_user(self):
        self.add_user()
        self.login()
        response = self.client.get("/users/register")
        self.assertEqual(response.headers["Location"], "/users/account")


if __name__ == "__main__":
    unittest.main()
