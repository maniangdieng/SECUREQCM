"""
E-mails aux étudiants quand l'enseignant publie les notes d'un examen.

Envoi synchrone par le SMTP configuré (Brevo en production : smtp-relay.brevo.com, voir .env.example),
sur une seule connexion. Un échec n'est jamais levé : la publication des notes est déjà faite et
l'enseignant peut renvoyer aux étudiants non prévenus depuis la page Résultats.
La note n'est jamais écrite dans l'e-mail (donnée personnelle) : seulement un lien vers la copie.
"""
import logging
import time
from collections import namedtuple

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .models import Attempt

logger = logging.getLogger(__name__)

NotifyReport = namedtuple("NotifyReport", "sent failed no_email remaining", defaults=(0,))

# gunicorn coupe une requête à 30 s : on cesse d'envoyer après ce budget. Un envoi bloqué peut encore durer
# EMAIL_TIMEOUT (10 s), d'où une marge. Les étudiants restants gardent « Non prévenu » pour « Renvoyer ».
SEND_BUDGET_SECONDS = 18


def pending_notifications(exam):
    """Copies remises dont l'étudiant n'a pas encore été prévenu de la publication des notes."""
    return (Attempt.objects.filter(exam=exam, results_notified_at__isnull=True)
            .exclude(status=Attempt.IN_PROGRESS).select_related("student"))


def _message(exam, attempt, request, copies_visible):
    context = {
        "copies_visible": copies_visible,
        "student": attempt.student, "exam": exam, "classroom": exam.classroom,
        "url": request.build_absolute_uri(reverse("student_correction", args=[attempt.id])),
    }
    subject = " ".join(render_to_string("emails/results_published_subject.txt", context).split())
    message = EmailMultiAlternatives(subject, render_to_string("emails/results_published.txt", context),
                                     settings.DEFAULT_FROM_EMAIL, [attempt.student.email])
    message.attach_alternative(render_to_string("emails/results_published.html", context), "text/html")
    return message


def notify_results(exam, request, budget=SEND_BUDGET_SECONDS):
    """
    Prévient chaque étudiant non encore prévenu : un seul e-mail par étudiant (lien vers sa dernière
    copie), même s'il a plusieurs tentatives après une reprise. S'arrête après `budget` secondes.
    Retourne un NotifyReport.
    """
    started = time.monotonic()
    copies_visible = exam.copies_visible  # l'e-mail ne promet pas une copie corrigée encore cachée
    by_student = {}
    for attempt in pending_notifications(exam).order_by("started_at"):
        by_student.setdefault(attempt.student_id, []).append(attempt)

    sent = failed = no_email = remaining = 0
    connection = get_connection()
    try:
        connection.open()
    except Exception:  # serveur injoignable : tous les envois échouent, rien n'est levé
        logger.exception("Connexion SMTP impossible pour l'examen %s", exam.pk)
        connection = None
    try:
        for attempts in by_student.values():
            latest = attempts[-1]
            if remaining or time.monotonic() - started >= budget:
                remaining += 1 if latest.student.email else 0
                no_email += 0 if latest.student.email else 1
                continue
            if not latest.student.email:
                no_email += 1
                continue
            if connection is None:
                failed += 1
                continue
            try:
                connection.send_messages([_message(exam, latest, request, copies_visible)])
            except Exception:
                failed += 1
                logger.exception("E-mail de notes non envoyé (examen %s, étudiant %s)", exam.pk, latest.student_id)
                continue
            Attempt.objects.filter(pk__in=[a.pk for a in attempts]).update(results_notified_at=timezone.now())
            sent += 1
    finally:
        if connection is not None:
            connection.close()
    return NotifyReport(sent, failed, no_email, remaining)


def report_message(report):
    """Bilan lisible pour l'enseignant, ex. « 24 e-mails envoyés, 2 échecs, 1 étudiant sans adresse »."""
    parts = [f"{report.sent} e-mail{'s' if report.sent > 1 else ''} envoyé{'s' if report.sent > 1 else ''}"]
    if report.failed:
        parts.append(f"{report.failed} échec{'s' if report.failed > 1 else ''}")
    if report.remaining:
        parts.append(f"{report.remaining} restant{'s' if report.remaining > 1 else ''} (envoi trop long)")
    if report.no_email:
        parts.append(f"{report.no_email} étudiant{'s' if report.no_email > 1 else ''} sans adresse")
    return ", ".join(parts)
