import unittest

from app import create_app, db
from app.users.models import User


class AuthAndCookiesTestCase(unittest.TestCase):
    """Налаштування профілю (кукі й тема) з lab4 — тепер для користувача з БД."""

    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            user = User(username="user1", email="user1@example.com")
            user.set_password("qwerty")
            db.session.add(user)
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    def login(self, email="user1@example.com", password="qwerty"):
        return self.client.post(
            "/users/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    # ---------- Сторінка налаштувань ----------

    def test_settings_require_login(self):
        response = self.client.get("/users/profile", follow_redirects=True)
        self.assertEqual(response.request.path, "/users/login")

    def test_settings_page(self):
        self.login()
        response = self.client.get("/users/profile")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Кукі й тема".encode(), response.data)

    # ---------- Кукі ----------

    def test_add_cookie(self):
        self.login()
        response = self.client.post(
            "/users/cookies/add",
            data={"key": "lang", "value": "uk", "max_age": "3600"},
            follow_redirects=True,
        )
        self.assertIn("Кукі «lang» додано".encode(), response.data)
        self.assertEqual(self.client.get_cookie("lang").value, "uk")

    def test_add_cookie_requires_login(self):
        response = self.client.post("/users/cookies/add", data={"key": "a", "value": "b"})
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(self.client.get_cookie("a"))

    def test_add_cookie_invalid_key(self):
        self.login()
        response = self.client.post(
            "/users/cookies/add", data={"key": "bad key", "value": "x"}, follow_redirects=True
        )
        self.assertIn("Ключ кукі може містити".encode(), response.data)

    def test_delete_cookie_by_key(self):
        self.login()
        self.client.post("/users/cookies/add", data={"key": "lang", "value": "uk"})
        response = self.client.post("/users/cookies/delete", data={"key": "lang"}, follow_redirects=True)
        self.assertIn("Кукі «lang» видалено".encode(), response.data)
        self.assertIsNone(self.client.get_cookie("lang"))

    def test_delete_missing_cookie(self):
        self.login()
        response = self.client.post("/users/cookies/delete", data={"key": "nope"}, follow_redirects=True)
        self.assertIn("не знайдено".encode(), response.data)

    def test_clear_cookies_keeps_session(self):
        self.login()
        self.client.post("/users/cookies/add", data={"key": "a", "value": "1"})
        self.client.post("/users/cookies/add", data={"key": "b", "value": "2"})
        response = self.client.post("/users/cookies/clear", follow_redirects=True)
        self.assertIn("Видалено всі кукі".encode(), response.data)
        self.assertIsNone(self.client.get_cookie("a"))
        self.assertIsNone(self.client.get_cookie("b"))
        self.assertIsNotNone(self.client.get_cookie("session"))

    def test_cookies_table_shows_values(self):
        self.login()
        self.client.post("/users/cookies/add", data={"key": "color", "value": "green"})
        response = self.client.get("/users/profile")
        self.assertIn(b"color", response.data)
        self.assertIn(b"green", response.data)

    # ---------- Тема ----------

    def test_set_dark_theme(self):
        self.login()
        response = self.client.get("/users/theme/dark", follow_redirects=True)
        self.assertEqual(response.request.path, "/users/profile")
        self.assertIn(b'class="theme-dark"', response.data)
        self.assertEqual(self.client.get_cookie("theme").value, "dark")

    def test_theme_persists_after_relogin(self):
        self.login()
        self.client.get("/users/theme/dark")
        self.client.post("/users/logout")
        self.login()
        response = self.client.get("/users/profile")
        self.assertIn(b'class="theme-dark"', response.data)

    def test_unknown_theme(self):
        self.login()
        response = self.client.get("/users/theme/pink", follow_redirects=True)
        self.assertIn("Невідома кольорова схема".encode(), response.data)
        self.assertIsNone(self.client.get_cookie("theme"))


if __name__ == "__main__":
    unittest.main()
