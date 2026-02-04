from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User


class LoginViewTest(TestCase):

    def test_login_view_status_code(self):
        url = reverse("accounts:login-view")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_login_user(self):
        User.objects.create_user(username="myfriend", password="1234")
        login = self.client.login(username="myfriend", password="1234")
        self.assertTrue(login)


class RegisterViewTest(TestCase):

    def test_register_view_status_code(self):
        url = reverse("accounts:register-view")
        response = self.client.get(url)
        self.assertEqual(response.status_code,200)

    def test_register_view (self):
        url = reverse("accounts:register-view")
        response = self.client.post(url,{
            "username":"MD",
            "password":"123",
            "confirmpassword":"123",
            "first-name":"mphatso",
            "last-name":"mbwewe",
            "email":"test@email",
            "gender":"M",

        })
        self.assertTrue(
            User.objects.filter(username="MD").exists()
        )

        # ✅ check optional redirect after register
        self.assertEqual(response.status_code, 302)


# Create your tests here.
