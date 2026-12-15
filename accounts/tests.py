from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse


User = get_user_model()


class AuthenticationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.password = "DemoTestPassword123!"

        cls.user = User.objects.create_user(
            username="teststudent",
            password=cls.password,
        )

    # AUTH-01
    def test_valid_login(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": self.user.username,
                "password": self.password,
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:home"),
        )

        self.assertIn(
            "_auth_user_id",
            self.client.session,
        )

    # AUTH-02
    def test_invalid_password(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": self.user.username,
                "password": "wrongpassword",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].errors
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

    # AUTH-03
    def test_unknown_username(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "unknownuser",
                "password": self.password,
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

    # AUTH-04
    def test_inactive_account(self):
        self.user.is_active = False
        self.user.save()

        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": self.user.username,
                "password": self.password,
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

    # AUTH-05
    def test_unauthenticated_access(self):
        response = self.client.get(
            reverse("accounts:home")
        )

        expected_url = (
            reverse("accounts:login")
            + "?next="
            + reverse("accounts:home")
        )

        self.assertRedirects(response, expected_url)

    # AUTH-06
    def test_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("accounts:logout")
        )

        self.assertRedirects(
            response,
            reverse("accounts:login"),
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

    # AUTH-07
    def test_logout_using_get(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("accounts:logout")
        )

        self.assertEqual(response.status_code, 405)

        self.assertIn(
            "_auth_user_id",
            self.client.session,
        )

    # AUTH-08
    def test_logout_without_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        response = client.post(
            reverse("accounts:logout")
        )

        self.assertEqual(response.status_code, 403)

        self.assertIn(
            "_auth_user_id",
            client.session,
        )

from django.contrib.auth.models import Group


class RoleAccessTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_user(
            username="testadmin"
        )

        cls.student = User.objects.create_user(
            username="rolestudent"
        )

        cls.librarian = User.objects.create_user(
            username="testlibrarian"
        )

        cls.unassigned = User.objects.create_user(
            username="norole"
        )

        cls.admin.groups.add(
            Group.objects.get(name="Administrator")
        )

        cls.student.groups.add(
            Group.objects.get(name="Student")
        )

        cls.librarian.groups.add(
            Group.objects.get(name="Librarian")
        )

    def test_administrator_access(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("accounts:admin_tools")
        )

        self.assertEqual(response.status_code, 200)

    def test_student_access_denied(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("accounts:admin_tools")
        )

        self.assertEqual(response.status_code, 403)

    def test_librarian_access_denied(self):
        self.client.force_login(self.librarian)

        response = self.client.get(
            reverse("accounts:admin_tools")
        )

        self.assertEqual(response.status_code, 403)

    def test_unassigned_user_access_denied(self):
        self.client.force_login(self.unassigned)

        response = self.client.get(
            reverse("accounts:admin_tools")
        )

        self.assertEqual(response.status_code, 403)

    def test_anonymous_access_redirected(self):
        response = self.client.get(
            reverse("accounts:admin_tools")
        )

        expected_url = (
            reverse("accounts:login")
            + "?next="
            + reverse("accounts:admin_tools")
        )

        self.assertRedirects(response, expected_url)