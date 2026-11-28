import threading
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone

from .models import AuditLog

OLD_PASSWORD = "Ancien-Mot-2026!"
NEW_PASSWORD = "Nouveau-Mot-2026!"


class ProfileTests(TestCase):
    def make_user(self, username, role_value, **profile):
        user = User.objects.create_user(username=username, password=OLD_PASSWORD,
                                        first_name="Awa", last_name="Ndiaye", email="ancien@example.com")
        user.profile.role = role_value
        for field, value in profile.items():
            setattr(user.profile, field, value)
        user.profile.save()
        self.client.force_login(user)
        return user

    def test_profile_shows_identity_and_links_to_password_change(self):
        self.make_user("etudiant", "STUDENT", student_number="MAT-001")
        response = self.client.get(reverse("profile"))
        self.assertContains(response, "Awa Ndiaye")
        self.assertContains(response, "MAT-001")
        self.assertContains(response, reverse("password_change"))
        self.assertContains(response, f'href="{reverse("profile")}"')  # lien dans le menu

    def test_student_and_teacher_can_change_email(self):
        for role_value in ("STUDENT", "TEACHER"):
            with self.subTest(role_value):
                user = self.make_user(f"mail_{role_value}", role_value)
                response = self.client.post(reverse("profile"), {"email": "nouveau@example.com",
                                                                  "password": OLD_PASSWORD})
                self.assertRedirects(response, reverse("profile"))
                user.refresh_from_db()
                self.assertEqual(user.email, "nouveau@example.com")

    def test_invalid_email_is_refused(self):
        user = self.make_user("etudiant", "STUDENT")
        response = self.client.post(reverse("profile"), {"email": "pas-une-adresse", "password": OLD_PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        user.refresh_from_db()
        self.assertEqual(user.email, "ancien@example.com")

    def test_changing_email_requires_current_password(self):
        # Sinon un poste resté ouvert suffit à détourner le compte (nouvel e-mail puis « mot de passe oublié »).
        user = self.make_user("etudiant", "STUDENT")
        for password in ("", "faux"):
            with self.subTest(password=password):
                response = self.client.post(reverse("profile"), {"email": "voleur@example.com", "password": password})
                self.assertContains(response, 'class="alert error"')
                user.refresh_from_db()
                self.assertEqual(user.email, "ancien@example.com")

    def change_email(self, password):
        return self.client.post(reverse("profile"), {"email": "nouveau@example.com", "password": password})

    def change_password(self, old_password, url=None):
        return self.client.post(url or reverse("password_change"), {
            "old_password": old_password, "new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD})

    def use_up_password_attempts(self):
        for _ in range(settings.AXES_FAILURE_LIMIT):
            self.assertContains(self.change_email("faux"), "Mot de passe actuel incorrect")

    def test_wrong_passwords_are_limited(self):
        user = self.make_user("etudiant", "STUDENT")
        self.use_up_password_attempts()
        self.assertContains(self.change_email(OLD_PASSWORD), "Trop de mots de passe incorrects")
        user.refresh_from_db()
        self.assertEqual(user.email, "ancien@example.com")
        # Chaque erreur est au journal ; les envois refusés ensuite n'y ajoutent rien.
        self.assertEqual(AuditLog.objects.filter(actor=user).count(), settings.AXES_FAILURE_LIMIT)

    def test_right_password_resets_the_count(self):
        """Comme à la connexion : un bon mot de passe efface les erreurs qui le précèdent."""
        user = self.make_user("etudiant", "STUDENT")
        for _ in range(2):
            for _ in range(settings.AXES_FAILURE_LIMIT - 1):
                self.assertContains(self.change_email("faux"), "Mot de passe actuel incorrect")
            self.assertRedirects(self.change_email(OLD_PASSWORD), reverse("profile"))
        # La limite vaut toujours ensuite, et le journal garde chaque erreur.
        self.use_up_password_attempts()
        self.assertContains(self.change_email(OLD_PASSWORD), "Trop de mots de passe incorrects")
        self.assertEqual(AuditLog.objects.filter(actor=user, action="Mot de passe actuel incorrect").count(),
                         3 * settings.AXES_FAILURE_LIMIT - 2)

    def test_limit_ends_after_the_delay(self):
        user = self.make_user("etudiant", "STUDENT")
        self.use_up_password_attempts()
        AuditLog.objects.filter(actor=user).update(created_at=timezone.now() - timedelta(minutes=16))
        self.assertRedirects(self.change_email(OLD_PASSWORD), reverse("profile"))

    def test_limit_does_not_block_sign_in_or_other_accounts(self):
        self.make_user("etudiant", "STUDENT")
        self.use_up_password_attempts()
        self.client.logout()
        response = self.client.post(reverse("login"), {"username": "etudiant", "password": OLD_PASSWORD})
        self.assertRedirects(response, "/dashboard/student/", fetch_redirect_response=False)
        self.make_user("voisin", "STUDENT")
        self.assertRedirects(self.change_email(OLD_PASSWORD), reverse("profile"))

    @override_settings(AXES_ENABLED=False)
    def test_limit_holds_when_sign_in_blocking_is_off(self):
        self.make_user("etudiant", "STUDENT")
        self.use_up_password_attempts()
        self.assertContains(self.change_email(OLD_PASSWORD), "Trop de mots de passe incorrects")

    def test_password_change_attempts_are_limited(self):
        user = self.make_user("etudiant", "STUDENT")
        for _ in range(settings.AXES_FAILURE_LIMIT):
            self.assertContains(self.change_password("faux"), "Mot de passe actuel incorrect")
        self.assertContains(self.change_password(OLD_PASSWORD), "Trop de mots de passe incorrects")
        user.refresh_from_db()
        self.assertTrue(user.check_password(OLD_PASSWORD))

    def test_technical_admin_password_change_leads_to_the_limited_page(self):
        user = self.make_user("technique", "ADMIN")
        user.is_staff = True
        user.save(update_fields=["is_staff"])
        url = reverse("admin:password_change")
        self.assertRedirects(self.client.get(url), reverse("password_change"))
        response = self.change_password(OLD_PASSWORD, url)
        self.assertRedirects(response, reverse("password_change"), fetch_redirect_response=False)
        user.refresh_from_db()
        self.assertTrue(user.check_password(OLD_PASSWORD))

    def test_only_email_can_be_modified(self):
        user = self.make_user("etudiant", "STUDENT", student_number="MAT-001")
        self.client.post(reverse("profile"), {
            "email": "nouveau@example.com", "password": OLD_PASSWORD, "first_name": "Autre", "username": "pirate",
            "role": "ADMIN", "student_number": "MAT-999", "is_superuser": "on",
        })
        user.refresh_from_db()
        self.assertEqual((user.first_name, user.username, user.is_superuser), ("Awa", "etudiant", False))
        self.assertEqual((user.profile.role, user.profile.student_number), ("STUDENT", "MAT-001"))

    def test_profile_requires_login(self):
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_student_and_teacher_can_change_password(self):
        for role_value in ("STUDENT", "TEACHER"):
            with self.subTest(role_value):
                user = self.make_user(f"mdp_{role_value}", role_value)
                page = self.client.get(reverse("password_change"))
                self.assertTemplateUsed(page, "registration/password_change_form.html")
                self.assertTemplateUsed(page, "base.html")
                self.assertContains(page, "Secure QCM")
                self.assertNotContains(page, "admin/css/")
                response = self.client.post(reverse("password_change"), {
                    "old_password": OLD_PASSWORD,
                    "new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD,
                }, follow=True)
                self.assertTemplateUsed(response, "registration/password_change_done.html")
                self.assertTemplateUsed(response, "base.html")
                user.refresh_from_db()
                self.assertTrue(user.check_password(NEW_PASSWORD))
                self.assertIn("_auth_user_id", self.client.session)  # reste connecté

    def test_wrong_old_password_shows_error(self):
        user = self.make_user("etudiant", "STUDENT")
        response = self.client.post(reverse("password_change"), {
            "old_password": "faux", "new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD,
        })
        self.assertContains(response, 'class="alert error"')
        user.refresh_from_db()
        self.assertTrue(user.check_password(OLD_PASSWORD))


@skipUnlessDBFeature("has_select_for_update")
class PasswordLimitConcurrencyTests(TransactionTestCase):
    def test_simultaneous_attempts_stay_within_the_limit(self):
        user = User.objects.create_user(username="etudiant", password=OLD_PASSWORD)
        clients = [Client() for _ in range(settings.AXES_FAILURE_LIMIT * 2)]
        for client in clients:
            client.force_login(user)

        def attempt(client):
            try:
                client.post(reverse("profile"), {"email": "voleur@example.com", "password": "faux"})
            finally:
                connection.close()

        threads = [threading.Thread(target=attempt, args=(client,), daemon=True) for client in clients]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(60)
        self.assertEqual(AuditLog.objects.filter(actor=user).count(), settings.AXES_FAILURE_LIMIT)
