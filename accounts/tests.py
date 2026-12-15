from decimal import Decimal
from django.db import IntegrityError, transaction
from .models import LibraryPolicy, get_policy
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

class AccountManagementTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.password = "AccountTestPassword927!"

        cls.admin = User.objects.create_user(
            username="managementadmin",
            password=cls.password,
        )

        cls.student = User.objects.create_user(
            username="managedstudent",
            password=cls.password,
        )

        cls.librarian = User.objects.create_user(
            username="managedlibrarian",
            password=cls.password,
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

    def setUp(self):
        self.client.force_login(self.admin)

    def account_data(self, **overrides):
        data = {
            "username": "newuser",
            "first_name": "Demo",
            "last_name": "User",
            "email": "demo@example.com",
            "role": "Student",
            "password1": self.password,
            "password2": self.password,
        }

        data.update(overrides)

        return data

    # ACC-01
    def test_user_list(self):

        response = self.client.get(
            reverse("accounts:user_list")
        )

        self.assertEqual(response.status_code, 200)

        users = list(response.context["users"])

        self.assertIn(self.student, users)
        self.assertIn(self.librarian, users)
        self.assertNotIn(self.admin, users)

    # ACC-02
    def test_create_accounts(self):

        for role in ["Student", "Librarian"]:

            with self.subTest(role=role):

                username = f"new_{role.lower()}"

                response = self.client.post(
                    reverse("accounts:create_account"),
                    self.account_data(
                        username=username,
                        role=role,
                    ),
                )

                self.assertRedirects(
                    response,
                    reverse("accounts:user_list"),
                )

                user = User.objects.get(
                    username=username
                )

                self.assertTrue(
                    user.groups.filter(
                        name=role
                    ).exists()
                )

                self.assertTrue(
                    user.check_password(self.password)
                )

                self.assertNotEqual(
                    user.password,
                    self.password,
                )

    # ACC-03
    def test_duplicate_username(self):

        response = self.client.post(
            reverse("accounts:create_account"),
            self.account_data(
                username=self.student.username
            ),
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "username",
            response.context["form"].errors,
        )

        self.assertEqual(
            User.objects.filter(
                username=self.student.username
            ).count(),
            1,
        )

    # ACC-04
    def test_mismatching_passwords(self):

        response = self.client.post(
            reverse("accounts:create_account"),
            self.account_data(
                password2="DifferentPassword123!"
            ),
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "password2",
            response.context["form"].errors,
        )

        self.assertFalse(
            User.objects.filter(
                username="newuser"
            ).exists()
        )

    # ACC-05
    def test_invalid_role(self):

        response = self.client.post(
            reverse("accounts:create_account"),
            self.account_data(
                role="Administrator"
            ),
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "role",
            response.context["form"].errors,
        )

        self.assertFalse(
            User.objects.filter(
                username="newuser"
            ).exists()
        )

    # ACC-06
    def test_privilege_escalation_prevention(self):

        response = self.client.post(
            reverse("accounts:create_account"),
            self.account_data(
                is_superuser=True,
                is_staff=True,
            ),
        )

        self.assertRedirects(
            response,
            reverse("accounts:user_list"),
        )

        user = User.objects.get(username="newuser")

        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)

    # ACC-07
    def test_edit_and_deactivate_account(self):

        response = self.client.post(
            reverse(
                "accounts:edit_account",
                args=[self.student.id],
            ),
            {
                "username": self.student.username,
                "first_name": "Updated",
                "last_name": "Student",
                "email": "updated@example.com",
                "role": "Librarian",
                "is_active": False,
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:user_list"),
        )

        self.student.refresh_from_db()

        self.assertEqual(
            self.student.first_name,
            "Updated",
        )

        self.assertEqual(
            self.student.email,
            "updated@example.com",
        )

        self.assertFalse(self.student.is_active)

        self.assertTrue(
            self.student.groups.filter(
                name="Librarian"
            ).exists()
        )

        self.assertFalse(
            self.student.groups.filter(
                name="Student"
            ).exists()
        )

    # ACC-08
    def test_invalid_account_edit(self):

        response = self.client.post(
            reverse(
                "accounts:edit_account",
                args=[self.student.id],
            ),
            {
                "username": self.librarian.username,
                "email": "changed@example.com",
                "role": "Student",
                "is_active": True,
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "username",
            response.context["form"].errors,
        )

        self.student.refresh_from_db()

        self.assertEqual(
            self.student.username,
            "managedstudent",
        )

    # ACC-09
    def test_protected_administrator_account(self):

        url = reverse(
            "accounts:edit_account",
            args=[self.admin.id],
        )

        self.assertEqual(
            self.client.get(url).status_code,
            404,
        )

        self.assertEqual(
            self.client.post(url, {
                "username": "changedadmin",
                "role": "Student",
            }).status_code,
            404,
        )

        self.admin.refresh_from_db()

        self.assertEqual(
            self.admin.username,
            "managementadmin",
        )

    # ACC-10
    def test_unauthorised_account_management(self):

        urls = [
            reverse("accounts:user_list"),
            reverse("accounts:create_account"),
            reverse(
                "accounts:edit_account",
                args=[self.student.id],
            ),
        ]

        for user in [self.student, self.librarian]:

            self.client.force_login(user)

            for url in urls:

                with self.subTest(
                    username=user.username,
                    url=url,
                ):

                    self.assertEqual(
                        self.client.get(url).status_code,
                        403,
                    )

                    self.assertEqual(
                        self.client.post(
                            url,
                            self.account_data(),
                        ).status_code,
                        403,
                    )

        self.assertFalse(
            User.objects.filter(
                username="newuser"
            ).exists()
        )

    # ACC-11
    def test_reactivate_account(self):

        self.student.is_active = False
        self.student.save()

        response = self.client.post(
            reverse(
                "accounts:edit_account",
                args=[self.student.id],
            ),
            {
                "username": self.student.username,
                "role": "Student",
                "is_active": True,
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:user_list"),
        )

        self.student.refresh_from_db()

        self.assertTrue(self.student.is_active)

        # ACC-12
    def test_create_account_page(self):

        response = self.client.get(
            reverse("accounts:create_account")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Create Account",
        )

        form = response.context["form"]

        self.assertFalse(form.is_bound)

        self.assertIn("username", form.fields)
        self.assertIn("password1", form.fields)
        self.assertIn("role", form.fields)

    # ACC-13
    def test_edit_account_page(self):

        for user, role in [
            (self.student, "Student"),
            (self.librarian, "Librarian"),
        ]:

            with self.subTest(role=role):

                response = self.client.get(
                    reverse(
                        "accounts:edit_account",
                        args=[user.id],
                    )
                )

                self.assertEqual(
                    response.status_code, 200
                )

                self.assertContains(
                    response,
                    "Edit Account",
                )

                form = response.context["form"]

                self.assertEqual(
                    form.instance.pk,
                    user.pk,
                )

                self.assertEqual(
                    form.initial["role"],
                    role,
                )


class LibraryPolicyTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_user(
            username="policyadmin"
        )

        cls.student = User.objects.create_user(
            username="policystudent"
        )

        cls.librarian = User.objects.create_user(
            username="policylibrarian"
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

    def setUp(self):

        self.client.force_login(self.admin)

        self.policy = get_policy()

        self.url = reverse(
            "accounts:policy_settings"
        )

    # POL-01
    def test_default_policy(self):

        self.assertEqual(
            self.policy.borrowing_days, 14
        )

        self.assertEqual(
            self.policy.daily_fine_rate,
            Decimal("1.00"),
        )

        self.assertEqual(
            get_policy().pk,
            self.policy.pk,
        )

        self.assertEqual(
            LibraryPolicy.objects.count(), 1
        )

        self.assertEqual(
            str(self.policy),
            "Library Policy",
        )

    # POL-02
    def test_administrator_policy_access(self):

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code, 200
        )

        self.assertContains(
            response, "Library Settings"
        )

    # POL-03
    def test_valid_borrowing_days(self):

        for days in [1, 2, 14, 364, 365]:

            with self.subTest(days=days):

                response = self.client.post(
                    self.url,
                    {
                        "borrowing_days": days,
                        "daily_fine_rate": "1.00",
                    },
                )

                self.assertRedirects(
                    response, self.url
                )

                self.policy.refresh_from_db()

                self.assertEqual(
                    self.policy.borrowing_days,
                    days,
                )

    # POL-04
    def test_invalid_borrowing_days(self):

        for days in [-1, 0, 366, "abc", "", "1.5"]:

            with self.subTest(days=days):

                response = self.client.post(
                    self.url,
                    {
                        "borrowing_days": days,
                        "daily_fine_rate": "2.00",
                    },
                )

                self.assertEqual(
                    response.status_code, 200
                )

                self.assertIn(
                    "borrowing_days",
                    response.context["form"].errors,
                )

                self.policy.refresh_from_db()

                self.assertEqual(
                    self.policy.borrowing_days, 14
                )

                self.assertEqual(
                    self.policy.daily_fine_rate,
                    Decimal("1.00"),
                )

    # POL-05
    def test_valid_fine_rates(self):

        rates = [
            "0.00",
            "0.01",
            "1.00",
            "999.99",
            "1000.00",
        ]

        for rate in rates:

            with self.subTest(rate=rate):

                response = self.client.post(
                    self.url,
                    {
                        "borrowing_days": 14,
                        "daily_fine_rate": rate,
                    },
                )

                self.assertRedirects(
                    response, self.url
                )

                self.policy.refresh_from_db()

                self.assertEqual(
                    self.policy.daily_fine_rate,
                    Decimal(rate),
                )

    # POL-06
    def test_invalid_fine_rates(self):

        rates = [
            "-0.01",
            "1000.01",
            "1.001",
            "abc",
            "",
        ]

        for rate in rates:

            with self.subTest(rate=rate):

                response = self.client.post(
                    self.url,
                    {
                        "borrowing_days": 21,
                        "daily_fine_rate": rate,
                    },
                )

                self.assertEqual(
                    response.status_code, 200
                )

                self.assertIn(
                    "daily_fine_rate",
                    response.context["form"].errors,
                )

                self.policy.refresh_from_db()

                self.assertEqual(
                    self.policy.daily_fine_rate,
                    Decimal("1.00"),
                )

                self.assertEqual(
                    self.policy.borrowing_days, 14
                )

    # POL-07
    def test_unauthorised_policy_access(self):

        for user in [self.student, self.librarian]:

            with self.subTest(user=user.username):

                self.client.force_login(user)

                self.assertEqual(
                    self.client.get(
                        self.url
                    ).status_code,
                    403,
                )

                response = self.client.post(
                    self.url,
                    {
                        "borrowing_days": 30,
                        "daily_fine_rate": "5.00",
                    },
                )

                self.assertEqual(
                    response.status_code, 403
                )

        self.policy.refresh_from_db()

        self.assertEqual(
            self.policy.borrowing_days, 14
        )

        self.assertEqual(
            self.policy.daily_fine_rate,
            Decimal("1.00"),
        )

    # POL-08
    def test_unauthenticated_policy_access(self):

        self.client.logout()

        expected_url = (
            reverse("accounts:login")
            + "?next="
            + self.url
        )

        response = self.client.get(self.url)

        self.assertRedirects(
            response, expected_url
        )

        response = self.client.post(
            self.url,
            {
                "borrowing_days": 30,
                "daily_fine_rate": "5.00",
            },
        )

        self.assertRedirects(
            response, expected_url
        )

        self.policy.refresh_from_db()

        self.assertEqual(
            self.policy.borrowing_days, 14
        )

    # POL-09
    def test_database_constraints(self):

        invalid_values = [
            {"borrowing_days": 0},
            {"borrowing_days": 366},
            {"daily_fine_rate": Decimal("-0.01")},
            {"daily_fine_rate": Decimal("1000.01")},
        ]

        for values in invalid_values:

            with self.subTest(values=values):

                with self.assertRaises(
                    IntegrityError
                ):

                    with transaction.atomic():

                        LibraryPolicy.objects.filter(
                            pk=self.policy.pk
                        ).update(**values)

        self.policy.refresh_from_db()

        self.assertEqual(
            self.policy.borrowing_days, 14
        )

        self.assertEqual(
            self.policy.daily_fine_rate,
            Decimal("1.00"),
        )

    # POL-10
    def test_single_policy_constraint(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                LibraryPolicy.objects.create(
                    pk=2,
                    borrowing_days=30,
                    daily_fine_rate=Decimal("2.00"),
                )

        self.assertEqual(
            LibraryPolicy.objects.count(), 1
        )

    # POL-11
    def test_policy_csrf_protection(self):

        client = Client(
            enforce_csrf_checks=True
        )

        client.force_login(self.admin)

        response = client.post(
            self.url,
            {
                "borrowing_days": 30,
                "daily_fine_rate": "5.00",
            },
        )

        self.assertEqual(
            response.status_code, 403
        )

        self.policy.refresh_from_db()

        self.assertEqual(
            self.policy.borrowing_days, 14
        )