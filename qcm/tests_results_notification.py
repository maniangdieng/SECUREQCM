"""Publication des notes : e-mail aux étudiants et copie corrigée côté étudiant."""
from datetime import timedelta
from unittest import mock

from django.conf import settings
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import Attempt, AuditLog, Classroom, ClassroomMembership, Exam
from .tests_exam_lifecycle import make_class_exam, make_completed_attempt, make_question, make_user


class ResultsBase(TestCase):
    def setUp(self):
        self.teacher = make_user("notif_teacher", "TEACHER")
        self.student = make_user("notif_student", number="N-1")
        self.student.email = "etudiant@example.test"
        self.student.first_name = "Awa"
        self.student.save()
        self.other = make_user("notif_other", number="N-2")
        self.other.email = "autre@example.test"
        self.other.save()
        self.classroom = Classroom.objects.create(name="Classe Notif", owner=self.teacher)
        ClassroomMembership.objects.create(classroom=self.classroom, user=self.teacher, role=ClassroomMembership.TEACHER)
        for user in (self.student, self.other):
            ClassroomMembership.objects.create(classroom=self.classroom, user=user, role=ClassroomMembership.STUDENT)
        self.exam = make_class_exam(self.teacher, self.classroom, title="Devoir de probas")
        self.question = make_question(self.exam)
        self.attempt = make_completed_attempt(self.exam, self.student, self.question)

    def correction_url(self, attempt=None):
        return f"/student/attempts/{(attempt or self.attempt).id}/correction/"

    def publish(self, **data):
        self.client.force_login(self.teacher)
        return self.client.post(f"/teacher/exams/{self.exam.id}/results/publish/", data)


class StudentCorrectionTests(ResultsBase):
    def setUp(self):
        super().setUp()
        Exam.objects.filter(pk=self.exam.pk).update(closed_at=timezone.now())  # copie détaillée : examen fermé

    def test_correction_hidden_until_results_published(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.correction_url()).status_code, 404)

    def test_other_student_cannot_open_correction(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.correction_url()).status_code, 404)

    def test_attempt_in_progress_has_no_correction(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True)
        Attempt.objects.filter(pk=self.attempt.pk).update(status=Attempt.IN_PROGRESS)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.correction_url()).status_code, 404)

    def test_without_correction_student_sees_right_wrong_but_not_answers(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, show_correction=False)
        wrong = make_question(self.exam, text="3 + 3 ?", position=2)
        self.attempt.question_order = [self.question.id, wrong.id]
        self.attempt.save()
        self.attempt.responses.create(question=wrong, selected_option_ids=[wrong.options.get(is_correct=False).id])
        self.client.force_login(self.student)
        page = self.client.get(self.correction_url())
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "2 + 2 ?")
        self.assertContains(page, "Juste")
        self.assertContains(page, "Incorrect")
        self.assertNotContains(page, "bonne réponse")
        self.assertNotContains(page, 'class="correct"')

    def test_with_correction_student_sees_right_answers(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, show_correction=True)
        self.client.force_login(self.student)
        page = self.client.get(self.correction_url())
        self.assertContains(page, "bonne réponse")

    def test_correction_page_hides_security_log(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True)
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(self.correction_url()), "Journal de sécurité")

    def test_open_exam_shows_grade_but_no_detail(self):
        """Revue #59 : tant que d'autres peuvent composer, ni juste / faux ni bonnes réponses."""
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, show_correction=True, closed_at=None)
        self.client.force_login(self.student)
        page = self.client.get(self.correction_url())
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "/ 20")
        self.assertContains(page, "à la fermeture de l'examen")
        self.assertNotContains(page, "bonne réponse")
        self.assertNotContains(page, "Juste")
        self.assertNotContains(page, "2 + 2 ?")

    def test_correction_appears_when_scheduled_window_has_closed(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, show_correction=True, closed_at=None,
                                                    closes_at=timezone.now() - timedelta(minutes=1))
        self.client.force_login(self.student)
        self.assertContains(self.client.get(self.correction_url()), "bonne réponse")

    def _running_attempt(self, deadline):
        now = timezone.now()
        return Attempt.objects.create(exam=self.exam, student=self.other, question_order=[self.question.id],
                                      global_deadline=deadline, question_started_at=now, question_deadline=deadline)

    def test_detail_hidden_while_a_classmate_still_composes_after_closing(self):
        """Revue #59 (2) : une tentative commencée avant la clôture va au bout de sa durée."""
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, show_correction=True)
        self._running_attempt(timezone.now() + timedelta(minutes=20))
        self.client.force_login(self.student)
        page = self.client.get(self.correction_url())
        self.assertNotContains(page, "bonne réponse")
        self.assertContains(page, "toutes les copies sont remises")

    def test_expired_running_attempt_does_not_hide_detail(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, show_correction=True)
        self._running_attempt(timezone.now() - timedelta(minutes=1))
        self.client.force_login(self.student)
        self.assertContains(self.client.get(self.correction_url()), "bonne réponse")

    def test_detail_hidden_while_an_interrupted_classmate_can_get_time_back(self):
        """Revue #59 (3) : échéance passée, mais une copie sans nouvelles récupère son temps d'absence."""
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, show_correction=True)
        running = self._running_attempt(timezone.now() - timedelta(minutes=1))
        Attempt.objects.filter(pk=running.pk).update(last_seen_at=timezone.now() - timedelta(minutes=3))
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(self.correction_url()), "bonne réponse")

    def test_detail_shown_once_the_interruption_allowance_is_used_up(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, show_correction=True)
        running = self._running_attempt(timezone.now() - timedelta(minutes=1))
        Attempt.objects.filter(pk=running.pk).update(last_seen_at=timezone.now() - timedelta(minutes=3),
                                                     paused_seconds=settings.EXAM_PAUSE_LIMIT_MINUTES * 60)
        self.client.force_login(self.student)
        self.assertContains(self.client.get(self.correction_url()), "bonne réponse")

    def test_detail_hidden_while_the_exam_is_suspended_with_a_copy_running(self):
        """Revue #59 (3) : à la reprise, les copies en cours récupèrent la durée de la suspension."""
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, show_correction=True,
                                                    suspended_at=timezone.now() - timedelta(minutes=30))
        self._running_attempt(timezone.now() - timedelta(minutes=10))
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(self.correction_url()), "bonne réponse")

    def test_student_exam_page_links_to_correction_once_published(self):
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(f"/student/exams/{self.exam.id}/"), self.correction_url())
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True)
        self.assertContains(self.client.get(f"/student/exams/{self.exam.id}/"), self.correction_url())


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PublishNotificationTests(ResultsBase):
    def test_publishing_emails_each_student_who_handed_in(self):
        self.publish()
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["etudiant@example.test"])
        self.assertIn("Devoir de probas", message.subject)
        self.assertIn(self.correction_url(), message.body)
        self.assertNotIn("/ 20", message.body)
        self.assertNotIn("20,00", message.body)
        self.attempt.refresh_from_db()
        self.assertIsNotNone(self.attempt.results_notified_at)

    def test_title_with_apostrophe_is_not_html_escaped_in_subject_or_text(self):
        Exam.objects.filter(pk=self.exam.pk).update(title="Devoir d'algèbre & <probas>")
        self.publish()
        message = mail.outbox[0]
        self.assertIn("Devoir d'algèbre & <probas>", message.subject)
        self.assertIn("Devoir d'algèbre & <probas>", message.body)

    def test_sending_stops_after_time_budget_and_leaves_rest_pending(self):
        """Revue #59 : gunicorn coupe à 30 s ; au-delà du budget, les autres restent « Non prévenu »."""
        make_completed_attempt(self.exam, self.other, self.question)
        clock = iter([0, 0, 100, 100, 100])  # début, 1er envoi dans le budget, puis budget dépassé
        with mock.patch("qcm.notifications.time.monotonic", side_effect=lambda: next(clock)):
            page = self.publish()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(Attempt.objects.filter(exam=self.exam, results_notified_at__isnull=True).count(), 1)
        self.assertIn("1 restant", " ".join(str(m) for m in page.wsgi_request._messages))

    def test_publish_dialog_warns_correction_waits_for_closing(self):
        self.client.force_login(self.teacher)
        page = self.client.get(f"/teacher/exams/{self.exam.id}/results/")
        self.assertContains(page, "après la fermeture de l'examen")

    def test_email_does_not_promise_corrected_copy_while_exam_is_open(self):
        self.publish()
        body = mail.outbox[0].body
        self.assertNotIn("copie corrigée", body)
        self.assertIn("quand l'examen sera fermé", body)

    def test_email_offers_corrected_copy_once_exam_is_closed(self):
        Exam.objects.filter(pk=self.exam.pk).update(closed_at=timezone.now())
        self.publish()
        self.assertIn("copie corrigée", mail.outbox[0].body)

    def test_student_without_email_is_counted_not_failed(self):
        make_completed_attempt(self.exam, make_user("notif_noemail"), self.question)
        page = self.publish()
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("1 étudiant sans adresse", " ".join(str(m) for m in page.wsgi_request._messages))

    def test_two_finished_attempts_send_one_email(self):
        make_completed_attempt(self.exam, self.student, self.question)
        self.publish()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(Attempt.objects.filter(student=self.student, results_notified_at__isnull=False).count(), 2)

    def test_smtp_failure_keeps_results_published(self):
        with mock.patch("django.core.mail.backends.locmem.EmailBackend.send_messages", side_effect=OSError("smtp down")):
            page = self.publish()
        self.exam.refresh_from_db()
        self.assertTrue(self.exam.results_published)
        self.attempt.refresh_from_db()
        self.assertIsNone(self.attempt.results_notified_at)
        self.assertIn("échec", " ".join(str(m) for m in page.wsgi_request._messages))

    def test_publish_with_correction_box_turns_correction_on(self):
        self.publish(show_correction="on")
        self.exam.refresh_from_db()
        self.assertTrue(self.exam.show_correction)

    def test_publish_without_box_keeps_correction_hidden(self):
        self.publish()
        self.exam.refresh_from_db()
        self.assertFalse(self.exam.show_correction)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ResendAndToggleTests(ResultsBase):
    def test_resend_targets_only_students_not_yet_notified(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True)
        Attempt.objects.filter(pk=self.attempt.pk).update(results_notified_at=timezone.now() - timedelta(hours=1))
        make_completed_attempt(self.exam, self.other, self.question)
        self.client.force_login(self.teacher)
        self.client.post(f"/teacher/exams/{self.exam.id}/results/notify/")
        self.assertEqual([m.to for m in mail.outbox], [["autre@example.test"]])

    def test_resend_refused_before_publication(self):
        self.client.force_login(self.teacher)
        self.client.post(f"/teacher/exams/{self.exam.id}/results/notify/")
        self.assertEqual(mail.outbox, [])

    def test_results_page_offers_resend_when_someone_is_not_notified(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True)
        self.client.force_login(self.teacher)
        page = self.client.get(f"/teacher/exams/{self.exam.id}/results/")
        self.assertContains(page, "Renvoyer aux étudiants non prévenus (1)")

    def test_teacher_toggles_correction_and_it_is_journaled(self):
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True)
        self.client.force_login(self.teacher)
        self.client.post(f"/teacher/exams/{self.exam.id}/results/correction/", {"show_correction": "on"})
        self.exam.refresh_from_db()
        self.assertTrue(self.exam.show_correction)
        self.client.post(f"/teacher/exams/{self.exam.id}/results/correction/", {})
        self.exam.refresh_from_db()
        self.assertFalse(self.exam.show_correction)
        self.assertEqual(AuditLog.objects.filter(action__startswith="Corrigé").count(), 2)

    def test_resume_refused_once_copies_are_visible(self):
        """Revue #59 : rouvrir une tentative après la publication de la copie détaillée la rendrait inutile."""
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, closed_at=timezone.now())
        Attempt.objects.filter(pk=self.attempt.pk).update(status=Attempt.TERMINATED_SECURITY,
                                                          global_deadline=timezone.now() + timedelta(hours=1))
        self.client.force_login(self.teacher)
        self.client.post(f"/teacher/attempts/{self.attempt.id}/authorize-resume/", {"reason": "coupure"})
        self.attempt.refresh_from_db()
        self.assertEqual(self.attempt.status, Attempt.TERMINATED_SECURITY)

    def test_closing_date_cannot_reopen_exam_once_results_published(self):
        """Revue #59 (2), remarque : rouvrir un examen dont les copies ont pu être vues."""
        past = timezone.now() - timedelta(hours=1)
        Exam.objects.filter(pk=self.exam.pk).update(results_published=True, closes_at=past)
        future = timezone.localtime(timezone.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        self.client.force_login(self.teacher)
        self.client.post(f"/teacher/exams/{self.exam.id}/window/", {"opens_at": "", "closes_at": future})
        self.exam.refresh_from_db()
        self.assertEqual(self.exam.closes_at, past)

    def test_student_cannot_toggle_correction(self):
        self.client.force_login(self.student)
        response = self.client.post(f"/teacher/exams/{self.exam.id}/results/correction/", {"show_correction": "on"})
        self.assertEqual(response.status_code, 403)
        self.exam.refresh_from_db()
        self.assertFalse(self.exam.show_correction)
