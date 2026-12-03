from django.test import TestCase

from .models import User


class AuthFlowTests(TestCase):
    def register(self, username="Ayşe_1", email="ayse@example.com", password="Sifre-12345x"):
        return self.client.post(
            "/register/",
            {"username": username, "email": email, "password1": password, "password2": password},
        )

    def test_register_logs_in_and_redirects_home(self):
        response = self.register()
        self.assertRedirects(response, "/")
        self.assertEqual(self.client.get("/").context["user"].username, "Ayşe_1")

    def test_duplicate_email_and_username_rejected(self):
        self.register()
        self.client.post("/logout/")
        self.assertEqual(self.register(username="baska", email="AYSE@example.com").status_code, 200)
        self.assertEqual(self.register(username="AYŞE_1", email="x@example.com").status_code, 200)
        self.assertEqual(User.objects.count(), 1)

    def test_turkish_i_variants_are_same_username(self):
        self.register(username="Ilker")
        self.client.post("/logout/")
        self.assertEqual(self.register(username="ılker", email="b@example.com").status_code, 200)
        self.assertEqual(self.register(username="İLKER", email="c@example.com").status_code, 200)
        self.assertEqual(User.objects.count(), 1)

    def test_invalid_username_rejected(self):
        self.assertEqual(self.register(username="a b").status_code, 200)
        self.assertEqual(self.register(username="ab").status_code, 200)
        self.assertEqual(User.objects.count(), 0)

    def test_login_with_username_or_email_and_logout(self):
        self.register()
        self.client.post("/logout/")
        for ident in ("ayşe_1", "AYSE@example.com"):
            response = self.client.post("/login/", {"username": ident, "password": "Sifre-12345x"})
            self.assertRedirects(response, "/")
            self.client.post("/logout/")
        self.assertFalse(self.client.get("/").context["user"].is_authenticated)

    def test_wrong_password_rejected(self):
        self.register()
        self.client.post("/logout/")
        response = self.client.post("/login/", {"username": "Ayşe_1", "password": "yanlis"})
        self.assertContains(response, "hatalı")
