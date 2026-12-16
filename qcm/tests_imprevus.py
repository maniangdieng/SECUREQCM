"""Imprévus pendant un examen : coupure (courant, réseau, panne), suspension par l'enseignant, temps accordé."""
from contextlib import contextmanager
from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Attempt, ExamEnrollment, SecurityEvent
from .services import (INTERRUPTION_EVENT, SUSPENSION_EVENT, TIME_GRANTED_EVENT, close_expired_attempts,
                       effective_minutes)
from .tests_examen_securite import ExamFixture, make_user


@contextmanager
def at(moment):
    """Fige l'heure du serveur (échéances, journal, dernier contact)."""
    with mock.patch("django.utils.timezone.now", return_value=moment):
        yield


class InterruptionFixture(ExamFixture):
    def setUp(self):
        super().setUp()
        self.t0 = self.attempt.last_seen_at
        self.global_deadline = self.attempt.global_deadline
        self.question_deadline = self.attempt.question_deadline
        self.base = f"/attempt/{self.attempt.id}/"

    def later(self, seconds):
        return at(self.t0 + timedelta(seconds=seconds))

    def ping(self):
        return self.client.post(self.base + "ping.json").json()

    def shift(self, same_question=True):
        """Temps rendu à la copie depuis le début du test (la question en cours garde le même décalage)."""
        self.attempt.refresh_from_db()
        moved = self.attempt.global_deadline - self.global_deadline
        if same_question:
            self.assertEqual(self.attempt.question_deadline - self.question_deadline, moved)
        return int(moved.total_seconds())


class InterruptionTests(InterruptionFixture):
    def test_new_copy_records_its_first_contact(self):
        self.assertIsNotNone(self.t0)

    def test_regular_contact_and_short_blips_are_not_interruptions(self):
        for seconds in (10, 20, 45):  # au plus 25 s sans contact
            with self.later(seconds):
                state = self.ping()
        self.assertEqual((self.shift(), self.attempt.paused_seconds), (0, 0))
        self.assertIsNone(state["interruption"])
        self.assertFalse(SecurityEvent.objects.filter(event_type=INTERRUPTION_EVENT).exists())

    def test_time_without_contact_is_given_back_when_the_student_comes_back(self):
        with self.later(120):  # coupure de courant : la page est rouverte deux minutes plus tard
            page = self.client.get(self.base)
        self.assertEqual(self.shift(), 120)
        self.assertEqual(self.attempt.paused_seconds, 120)
        self.assertEqual(page.context["state"]["interruption"], {"seconds": 120, "credited": 120})
        self.assertEqual(page.context["state"]["question_remaining"],
                         int((self.question_deadline - self.t0).total_seconds()))
        event = SecurityEvent.objects.get(event_type=INTERRUPTION_EVENT)
        self.assertEqual((event.details["seconds"], event.details["credited"]), (120, 120))
        self.assertIsNone(self.attempt.interrupted_at)

    def test_time_is_never_given_back_twice(self):
        with self.later(100):
            close_expired_attempts(Attempt.objects.filter(pk=self.attempt.pk))  # n'agit qu'après l'échéance
            self.client.get(f"/teacher/exams/{self.exam.id}/results/")
        self.client.force_login(self.student)
        with self.later(100):
            self.ping()
        with self.later(110):
            self.ping()
        self.assertEqual(self.shift(), 100)

    @override_settings(EXAM_PAUSE_LIMIT_MINUTES=1)
    def test_time_given_back_is_capped_for_the_copy(self):
        with self.later(300):  # 4 min non rendues : la première question (200 s) est écoulée
            state = self.ping()
        self.assertEqual(self.shift(same_question=False), 60)
        self.assertEqual((state["index"], state["interruption"]), (2, {"seconds": 300, "credited": 60}))
        self.assertEqual(state["pause_left"], 0)
        with self.later(400):  # nouvelle coupure : plus rien à rendre
            self.ping()
        self.assertEqual(self.shift(same_question=False), 60)

    def test_absent_student_keeps_the_copy_open_within_the_limit(self):
        remaining = int((self.global_deadline - self.t0).total_seconds())  # 10 min
        with self.later(remaining + 120):  # l'échéance est passée pendant la coupure
            close_expired_attempts()
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.IN_PROGRESS)
        self.assertIsNotNone(self.attempt.interrupted_at)
        with self.later(remaining + 180):
            state = self.ping()
        self.assertEqual(self.shift(), remaining + 180)
        self.assertEqual(state["question_remaining"], int((self.question_deadline - self.t0).total_seconds()))

    def test_beyond_the_limit_the_time_runs_again_and_the_copy_closes(self):
        remaining = int((self.global_deadline - self.t0).total_seconds())
        with self.later(remaining + 15 * 60 + 5):
            close_expired_attempts()
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.TIME_EXPIRED)
        self.assertEqual(self.attempt.paused_seconds, 15 * 60)
        self.assertEqual(self.attempt.ended_at, self.global_deadline + timedelta(minutes=15))

    def test_effective_duration_leaves_out_the_time_given_back(self):
        with self.later(120):
            self.ping()
        with self.later(150):
            for _ in range(self.question_count):
                self.answer_json()
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.COMPLETED)
        self.assertEqual(effective_minutes(self.attempt), round(
            (self.attempt.ended_at - self.attempt.started_at - timedelta(seconds=120)).total_seconds() / 60, 2))

    def offline_violation(self, event="TAB_SWITCH"):
        return self.client.post(self.base + "event/", {"event": event, "offline": "1"}).json()

    def test_violation_during_the_offline_pause_is_logged_without_counting(self):
        with self.later(120):
            self.ping()  # fin de la coupure
        with self.later(125):  # la page envoie ce qu'elle a gardé pendant la pause
            self.offline_violation()
            self.offline_violation()
        self.assertFalse(SecurityEvent.objects.filter(event_type="TAB_SWITCH").exists())
        ignored = SecurityEvent.objects.get(event_type="VIOLATION_IGNORED")  # une ligne par geste
        self.assertEqual(ignored.details["reason"], "coupure réseau")
        self.client.force_login(self.teacher)
        page = self.client.get(reverse("attempt_result_detail", args=[self.attempt.id]))
        self.assertContains(page, "pendant une coupure réseau (question masquée), non comptée")

    def test_offline_mark_without_a_recent_interruption_counts_as_usual(self):
        with self.later(5):
            self.assertTrue(self.offline_violation()["warning"])  # aucune coupure : violation ordinaire
        with self.later(120):
            self.ping()
        for seconds in range(140, 281, 20):  # la page donne signe de vie normalement
            with self.later(seconds):
                self.ping()
        with self.later(280):  # coupure terminée depuis plus de deux minutes
            self.assertEqual(self.offline_violation()["status"], "TERMINATED_SECURITY")

    def test_teacher_sees_a_disconnected_copy(self):
        self.client.force_login(self.teacher)
        url = f"/teacher/exams/{self.exam.id}/results/"
        with self.later(10):
            self.assertNotContains(self.client.get(url), ">Déconnecté<")
        with self.later(60):
            self.assertContains(self.client.get(url), ">Déconnecté<")

    def test_exam_page_sends_a_heartbeat_and_announces_the_rule(self):
        page = self.client.get(self.base)
        self.assertContains(page, 'id="pausePanel"')
        self.assertContains(page, f"{self.base}ping.json")
        self.assertContains(page, "jusqu'à 15 minutes au total")

    def test_heartbeat_belongs_to_the_student_of_the_copy(self):
        self.client.force_login(make_user("x_other"))
        self.assertEqual(self.client.post(self.base + "ping.json").status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.post(self.base + "ping.json").status_code, 401)


class SuspensionTests(InterruptionFixture):
    def suspend(self, seconds):
        self.client.force_login(self.teacher)
        with self.later(seconds):
            self.client.post(f"/teacher/exams/{self.exam.id}/suspend/")
        self.client.force_login(self.student)

    def resume(self, seconds):
        self.client.force_login(self.teacher)
        with self.later(seconds):
            self.client.post(f"/teacher/exams/{self.exam.id}/resume/", {"next": "results"})
        self.client.force_login(self.student)

    def test_suspension_stops_the_time_of_every_copy_without_using_the_limit(self):
        self.suspend(5)
        question = self.current_question()
        with self.later(200):
            state = self.ping()
            self.assertTrue(state["suspended"])
            self.assertNotIn("question", state)  # la page la masque, le serveur ne l'envoie pas
            self.assertNotIn("question", self.client.get(self.base).context["state"])
            self.assertEqual(self.answer_json(question).status_code, 409)  # rien n'est enregistré
            self.assertEqual(self.violation()["status"], "IN_PROGRESS")  # ni compté
        self.attempt.refresh_from_db()
        self.assertEqual((self.attempt.current_index, self.attempt.responses.count()), (0, 0))
        self.assertFalse(SecurityEvent.objects.filter(event_type="TAB_SWITCH").exists())
        ignored = SecurityEvent.objects.get(event_type="VIOLATION_IGNORED")  # mais visible au journal
        self.assertEqual((ignored.details["event"], ignored.details["reason"]), ("TAB_SWITCH", "examen suspendu"))
        self.resume(605)
        self.assertEqual(self.shift(), 600)
        self.assertEqual((self.attempt.suspended_seconds, self.attempt.paused_seconds), (600, 0))
        self.assertEqual(SecurityEvent.objects.get(event_type=SUSPENSION_EVENT).details["seconds"], 600)
        with self.later(615):  # l'étudiant reprend : la suspension n'est pas une interruption
            self.assertFalse(self.ping()["suspended"])
        self.assertEqual((self.shift(), self.attempt.paused_seconds), (600, 0))

    def test_suspension_logs_each_gesture_once(self):
        self.suspend(5)
        with self.later(10):
            for _ in range(5):
                self.violation()
        self.assertEqual(SecurityEvent.objects.filter(event_type="VIOLATION_IGNORED").count(), 1)

    def test_no_copy_is_reopened_while_the_exam_is_suspended(self):
        # À la reprise, la copie rouverte recevrait toute la durée de la suspension en plus.
        for status, url, data in ((Attempt.TIME_EXPIRED, "grant-time", {"minutes": 5, "reason": "Coupure"}),
                                  (Attempt.TERMINATED_SECURITY, "authorize-resume", {"reason": "Contestée"})):
            Attempt.objects.filter(pk=self.attempt.pk).update(status=status, ended_at=timezone.now())
            self.suspend(5)
            self.client.force_login(self.teacher)
            with self.later(20):
                response = self.client.post(f"/teacher/attempts/{self.attempt.id}/{url}/", data, follow=True)
            self.assertContains(response, "reprenez l&#x27;examen avant de rouvrir")
            self.attempt.refresh_from_db()
            self.assertEqual(self.attempt.status, status)
            self.resume(30)

    def test_copy_does_not_expire_while_the_exam_is_suspended(self):
        self.suspend(5)
        with self.later(3600):
            close_expired_attempts()
            self.ping()
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.IN_PROGRESS)

    def test_no_copy_starts_while_the_exam_is_suspended(self):
        other = make_user("x_late")
        ExamEnrollment.objects.create(exam=self.exam, student=other, code_verified=True)
        self.suspend(5)
        self.client.force_login(other)
        self.client.post(f"/student/exams/{self.exam.id}/start/", {"confirm": "on"})
        self.assertFalse(Attempt.objects.filter(student=other).exists())

    def test_only_the_teacher_of_the_exam_suspends_it(self):
        for user in (self.student, make_user("x_teacher", "TEACHER")):
            self.client.force_login(user)
            self.assertEqual(self.client.post(f"/teacher/exams/{self.exam.id}/suspend/").status_code, 403)
        self.exam.refresh_from_db()
        self.assertIsNone(self.exam.suspended_at)


class GrantTimeTests(InterruptionFixture):
    def grant(self, minutes=5, reason="Coupure de courant de 25 minutes"):
        self.client.force_login(self.teacher)
        return self.client.post(f"/teacher/attempts/{self.attempt.id}/grant-time/",
                                {"minutes": minutes, "reason": reason})

    def test_time_is_added_to_a_copy_in_progress(self):
        self.grant(5)
        self.assertEqual(self.shift(), 300)
        event = SecurityEvent.objects.get(event_type=TIME_GRANTED_EVENT)
        self.assertEqual((event.details["minutes"], event.details["reopened"]), (5, False))

    def test_copy_closed_for_time_is_reopened_where_it_stopped(self):
        self.answer_json()
        Attempt.objects.filter(pk=self.attempt.pk).update(status=Attempt.TIME_EXPIRED, ended_at=timezone.now())
        self.grant(7)
        self.attempt.refresh_from_db()
        self.assertEqual((self.attempt.status, self.attempt.current_index), (Attempt.IN_PROGRESS, 1))
        self.assertIsNone(self.attempt.ended_at)
        left = (self.attempt.global_deadline - timezone.now()).total_seconds()
        self.assertTrue(400 < left <= 420, left)
        self.assertEqual(self.attempt.responses.count(), 1)  # réponses conservées
        # L'attente avant le retour de l'étudiant n'est pas une interruption.
        self.client.force_login(self.student)
        with at(timezone.now() + timedelta(minutes=3)):
            self.assertIsNone(self.ping()["interruption"])
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.paused_seconds, 0)

    def test_time_granted_after_the_deadline_reopens_the_copy(self):
        # L'échéance passe entre l'affichage de la copie et l'envoi du formulaire.
        with self.later(3600):
            self.grant(3)
            now = timezone.now()
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.IN_PROGRESS)
        self.assertEqual(self.attempt.global_deadline, now + timedelta(minutes=3))
        self.assertTrue(SecurityEvent.objects.get(event_type=TIME_GRANTED_EVENT).details["reopened"])

    def test_copy_is_not_reopened_once_detailed_copies_are_visible(self):
        """Revue #59 : un étudiant qui a vu le corrigé ne doit pas pouvoir recomposer."""
        Attempt.objects.filter(pk=self.attempt.pk).update(status=Attempt.TIME_EXPIRED, ended_at=timezone.now())
        self.exam.results_published = True
        self.exam.closed_at = timezone.now()
        self.exam.save(update_fields=["results_published", "closed_at"])
        self.grant(5)
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.TIME_EXPIRED)
        self.assertFalse(SecurityEvent.objects.filter(event_type=TIME_GRANTED_EVENT).exists())

    def test_effective_duration_leaves_out_the_time_closed_before_a_reopening(self):
        Attempt.objects.filter(pk=self.attempt.pk).update(
            status=Attempt.TIME_EXPIRED, ended_at=self.attempt.started_at + timedelta(minutes=10))
        with self.later(7200):  # rouverte deux heures après le début
            self.grant(5)
        self.client.force_login(self.student)
        with self.later(7260):
            for _ in range(self.question_count):
                self.answer_json()
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.COMPLETED)
        self.assertEqual(effective_minutes(self.attempt), 11)  # 10 min, puis 1 min après la réouverture

    def test_reason_and_minutes_are_required(self):
        for minutes, reason in ((5, ""), (0, "Motif"), (241, "Motif"), ("x", "Motif")):
            self.grant(minutes, reason)
        self.assertEqual(self.shift(), 0)
        self.assertFalse(SecurityEvent.objects.filter(event_type=TIME_GRANTED_EVENT).exists())

    def test_finished_or_security_closed_copies_get_no_time(self):
        for status in (Attempt.COMPLETED, Attempt.TERMINATED_SECURITY):
            Attempt.objects.filter(pk=self.attempt.pk).update(status=status, ended_at=timezone.now())
            self.grant(5)
            self.attempt.refresh_from_db()
            self.assertEqual(self.attempt.status, status)

    def test_only_the_teacher_of_the_exam_grants_time(self):
        for user in (self.student, make_user("x_teacher", "TEACHER")):
            self.client.force_login(user)
            response = self.client.post(f"/teacher/attempts/{self.attempt.id}/grant-time/",
                                        {"minutes": 5, "reason": "Motif"})
            self.assertEqual(response.status_code, 403)
        self.assertEqual(self.shift(), 0)

    def test_resume_after_security_closure_does_not_count_the_wait_as_an_interruption(self):
        self.violation()
        with self.later(5):
            self.violation()
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.TERMINATED_SECURITY)
        self.client.force_login(self.teacher)
        with self.later(120):
            self.client.post(f"/teacher/attempts/{self.attempt.id}/authorize-resume/", {"reason": "Contestée"})
        self.client.force_login(self.student)
        with self.later(400):
            self.assertIsNone(self.ping()["interruption"])
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.paused_seconds, 0)


class ResumePanelTests(InterruptionFixture):
    """Revue #56 : après une coupure ou une suspension, la question reste masquée jusqu'au clic sur « Reprendre »."""
    suspend = SuspensionTests.suspend
    resume = SuspensionTests.resume

    def masked_violation(self, event="TAB_SWITCH", report=""):
        return self.client.post(self.base + "event/", {"event": event, "masked": "1", "report": report}).json()

    def assertLoggedNotCounted(self):
        self.assertFalse(SecurityEvent.objects.filter(event_type="TAB_SWITCH").exists())
        ignored = SecurityEvent.objects.get(event_type="VIOLATION_IGNORED")
        self.assertEqual((ignored.details["event"], ignored.details["reason"]), ("TAB_SWITCH", "question masquée"))

    def test_gesture_on_the_resume_panel_after_a_long_cut_is_not_counted(self):
        with self.later(120):
            self.ping()  # fin de la coupure : la page affiche « Reprendre »
        for seconds in range(140, 301, 20):  # l'étudiant tarde à cliquer, la page donne signe de vie
            with self.later(seconds):
                self.ping()
        with self.later(301):
            self.assertEqual(self.masked_violation()["status"], "IN_PROGRESS")
        self.assertLoggedNotCounted()

    def test_gesture_on_the_resume_panel_after_a_suspension_is_not_counted(self):
        self.suspend(5)
        self.resume(60)
        with self.later(62):
            self.ping()
        with self.later(70):
            self.assertEqual(self.masked_violation()["status"], "IN_PROGRESS")
        self.assertLoggedNotCounted()
        self.client.force_login(self.teacher)
        page = self.client.get(reverse("attempt_result_detail", args=[self.attempt.id]))
        self.assertContains(page, "pendant l'écran de reprise (question masquée), non comptée")

    def test_masked_mark_without_any_pause_counts_as_usual(self):
        with self.later(5):
            self.assertTrue(self.masked_violation()["warning"])

    def test_masked_mark_after_answering_again_counts_as_usual(self):
        with self.later(120):
            self.ping()
        with self.later(130):
            self.answer_json()  # la question est de nouveau affichée : plus d'écran de reprise
        with self.later(140):
            self.assertTrue(self.masked_violation()["warning"])

    def test_violation_sent_again_after_a_lost_reply_counts_once(self):
        with self.later(5):
            first = self.masked_violation(report="r-1")  # pas de pause : compte normalement
        with self.later(40):  # la réponse s'est perdue, la page renvoie le même geste
            again = self.masked_violation(report="r-1")
        self.assertEqual((first["count"], again["count"]), (1, 1))
        self.assertTrue(again["duplicate"])
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.IN_PROGRESS)
        self.assertEqual(SecurityEvent.objects.filter(event_type="TAB_SWITCH").count(), 1)
