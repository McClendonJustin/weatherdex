from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from expeditions_app.models import Expedition
from roster_app.models import Roster
from task_api.testing import APITestCase, PASSWORD
from teams_app.models import Team, TeamMember
from users_app.models import User

STRONG = "Tr4inerSecret!x"


def register(client, email, name, password=STRONG):
    return client.post(
        "/api/v1/auth/register/",
        {"email": email, "trainer_name": name, "password": password, "password_confirm": password},
        format="json",
    )


# Register, log in, log out, and the account rules (passwords, trainer names).
class RegistrationAndLoginTests(APITestCase):
    def test_register_then_login_by_email_and_by_trainer_name(self):
        anon = APIClient()
        self.assertEqual(register(anon, "ash@example.com", "AshKetchum").status_code, 201)
        for who in ("ash@example.com", "AshKetchum"):
            response = anon.post("/api/v1/auth/login/", {"username": who, "password": STRONG}, format="json")
            self.assertEqual(response.status_code, 200, who)
            self.assertIn("token", response.json())

    def test_wrong_password_is_rejected(self):
        anon = APIClient()
        register(anon, "ash@example.com", "AshKetchum")
        response = anon.post("/api/v1/auth/login/", {"username": "ash@example.com", "password": "nope"}, format="json")
        self.assertEqual(response.status_code, 401)

    def test_weak_passwords_are_rejected(self):
        anon = APIClient()
        for password in ("password123", "1234567890", "Ab1!", "hardtest99"):
            response = register(anon, "hardtest99@example.com", "HardUser", password)
            self.assertEqual(response.status_code, 400, password)
            self.assertIn("password", response.json())

    def test_trainer_name_is_unique_ignoring_case(self):
        anon = APIClient()
        self.assertEqual(register(anon, "a@example.com", "TakenName").status_code, 201)
        self.assertEqual(register(anon, "b@example.com", "takenname").status_code, 400)

    def test_email_is_unique_ignoring_case(self):
        anon = APIClient()
        self.assertEqual(register(anon, "a@example.com", "FirstName").status_code, 201)
        self.assertEqual(register(anon, "A@Example.com", "SecondName").status_code, 400)

    def test_logout_invalidates_the_token(self):
        _, client = self.make_user("a@example.com", "Trainer1")
        self.assertIn(client.post("/api/v1/auth/logout/").status_code, (200, 204))
        self.assertEqual(client.get("/api/v1/auth/me/").status_code, 401)


# Changing a password or trainer name through PATCH /api/v1/auth/me/.
class ProfileUpdateTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.user, self.client = self.make_user("a@example.com", "Trainer1")

    def test_weak_new_password_is_rejected(self):
        response = self.client.patch(
            "/api/v1/auth/me/", {"current_password": PASSWORD, "new_password": "12345678"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_a_failed_name_change_leaves_the_password_unchanged(self):
        self.make_user("b@example.com", "TakenName")
        response = self.client.patch(
            "/api/v1/auth/me/",
            {"current_password": PASSWORD, "new_password": "BrandNewS3cret!", "trainer_name": "takenname"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))
        self.assertEqual(self.user.trainer_name, "Trainer1")

    def test_password_and_name_change_together(self):
        response = self.client.patch(
            "/api/v1/auth/me/",
            {"current_password": PASSWORD, "new_password": "BrandNewS3cret!", "trainer_name": "Trainer2"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("BrandNewS3cret!"))
        self.assertEqual(self.user.trainer_name, "Trainer2")

    def test_password_change_rotates_the_token(self):
        old_key = Token.objects.get(user=self.user).key
        response = self.client.patch(
            "/api/v1/auth/me/", {"current_password": PASSWORD, "new_password": "BrandNewS3cret!"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        new_key = response.json()["token"]
        self.assertNotEqual(new_key, old_key)
        self.assertFalse(Token.objects.filter(key=old_key).exists())
        self.assertEqual(Token.objects.get(user=self.user).key, new_key)

        stale = APIClient()
        stale.credentials(HTTP_AUTHORIZATION=f"Token {old_key}")
        self.assertEqual(stale.get("/api/v1/auth/me/").status_code, 401)
        fresh = APIClient()
        fresh.credentials(HTTP_AUTHORIZATION=f"Token {new_key}")
        self.assertEqual(fresh.get("/api/v1/auth/me/").status_code, 200)

    def test_name_only_change_keeps_the_token(self):
        old_key = Token.objects.get(user=self.user).key
        response = self.client.patch("/api/v1/auth/me/", {"trainer_name": "Trainer2"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("token", response.json())
        self.assertEqual(Token.objects.get(user=self.user).key, old_key)

    def test_failed_password_change_keeps_the_token(self):
        old_key = Token.objects.get(user=self.user).key
        response = self.client.patch(
            "/api/v1/auth/me/", {"current_password": "wrong", "new_password": "BrandNewS3cret!"}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Token.objects.get(user=self.user).key, old_key)


# DELETE /api/v1/auth/me/ is a hard delete that needs the password.
class DeleteProfileTests(APITestCase):
    def setUp(self):
        super().setUp()
        self.user, self.client = self.make_user("a@example.com", "DeleteMe")
        self.other, _ = self.make_user("o@example.com", "KeepMe")
        for owner in (self.user, self.other):
            entry = self.add_roster(owner, 25, "electric", "electric")
            team = self.make_team(owner, [entry], favorite=True)
            self.make_expedition(owner, days=-1, team=team, source="favorite")

    def delete(self, body=None, client=None):
        return (client or self.client).delete("/api/v1/auth/me/", body, format="json")

    def test_wrong_missing_or_absent_password_keeps_the_account(self):
        for body in ({"password": "wrong"}, {}, None):
            self.assertEqual(self.delete(body).status_code, 400, body)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_correct_password_deletes_everything_the_user_owned(self):
        members_before = TeamMember.objects.count()
        self.assertEqual(self.delete({"password": PASSWORD}).status_code, 204)
        pk = self.user.pk
        self.assertFalse(User.objects.filter(pk=pk).exists())
        self.assertFalse(Roster.objects.filter(user_id=pk).exists())
        self.assertFalse(Team.objects.filter(user_id=pk).exists())
        self.assertFalse(Expedition.objects.filter(user_id=pk).exists())
        self.assertFalse(Token.objects.filter(user_id=pk).exists())
        self.assertEqual(TeamMember.objects.count(), members_before - 1)

    def test_the_old_token_stops_working(self):
        self.delete({"password": PASSWORD})
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 401)

    def test_other_users_data_is_untouched(self):
        self.delete({"password": PASSWORD})
        self.assertEqual(Roster.objects.filter(user=self.other).count(), 1)
        self.assertEqual(Team.objects.filter(user=self.other).count(), 1)
        self.assertEqual(Expedition.objects.filter(user=self.other).count(), 1)

    def test_email_and_trainer_name_can_be_registered_again(self):
        self.delete({"password": PASSWORD})
        self.assertEqual(register(APIClient(), "A@Example.com", "deleteme").status_code, 201)

    def test_staff_accounts_are_refused(self):
        boss, boss_client = self.make_user("s@example.com", "TheBoss", is_staff=True, is_superuser=True)
        self.assertEqual(self.delete({"password": PASSWORD}, boss_client).status_code, 403)
        self.assertTrue(User.objects.filter(pk=boss.pk).exists())

    def test_login_is_required(self):
        self.assertEqual(self.delete({"password": "x"}, APIClient()).status_code, 401)


# Which endpoints need a token and which are public.
class AccessTests(APITestCase):
    def test_private_endpoints_need_login(self):
        anon = APIClient()
        for path in ("/api/v1/roster/", "/api/v1/teams/", "/api/v1/expeditions/", "/api/v1/auth/me/"):
            self.assertEqual(anon.get(path).status_code, 401, path)

    def test_public_endpoints_stay_public(self):
        anon = APIClient()
        self.assertEqual(anon.get("/api/v1/pokemon/").status_code, 200)
        self.assertEqual(anon.get("/api/v1/expeditions/feed/").status_code, 200)

    def test_a_bad_token_does_not_break_public_endpoints(self):
        anon = APIClient()
        anon.credentials(HTTP_AUTHORIZATION="Token not-a-real-token")
        self.assertEqual(anon.get("/api/v1/pokemon/").status_code, 200)

    def test_responses_are_always_json(self):
        response = APIClient().get("/api/v1/pokemon/", HTTP_ACCEPT="text/html")
        self.assertTrue(response["Content-Type"].startswith("application/json"))
