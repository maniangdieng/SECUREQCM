# Notification des notes et copie corrigée : plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** prévenir chaque étudiant par e-mail (SMTP Brevo) à la publication des notes, et lui montrer sa copie corrigée (bonnes réponses au choix de l'enseignant).

**Architecture:** deux champs (`Exam.show_correction`, `Attempt.results_notified_at`), un module `qcm/notifications.py` appelé après la transaction de `publish_results`, une vue étudiante `student_correction` qui partage avec `attempt_result_detail` une fonction `correction_details(attempt)` de `services.py`.

**Tech Stack:** Django 5.2, SMTP Django (`get_connection`, `EmailMultiAlternatives`), tests `django.test` + backend `locmem`.

**Spec:** `docs/superpowers/specs/2026-12-09-notification-notes-corrige-design.md`

## Global Constraints

- Aucune nouvelle dépendance ; Brevo = variables `DJANGO_EMAIL_*` existantes.
- La note n'apparaît jamais dans l'e-mail.
- Un échec d'envoi ne lève jamais d'exception et n'annule jamais la publication.
- Commits sans mention de Claude (règle CI `Attribution des commits`).
- Textes en français, style des gabarits existants.

## Review Focus

- Étudiant avec deux tentatives terminées (reprise) → un seul e-mail ; la copie corrigée montrée est celle de la tentative demandée.
- Étudiant sans adresse e-mail → compté « sans adresse », pas d'erreur.
- Tentative encore `IN_PROGRESS` d'un autre étudiant → pas d'accès à sa correction (404).
- Renvoi alors que tout le monde est prévenu → 0 envoi, message clair.
- `show_correction` désactivé → aucune bonne réponse dans le HTML de la page étudiant (ni classe `correct`).

---

### Task 1: Modèle et migration

**Files:** Modify `qcm/models.py` ; Create `qcm/migrations/0012_results_notification.py`

- [ ] `Exam.show_correction = BooleanField("Corrigé visible par les étudiants", default=False)`
- [ ] `Attempt.results_notified_at = DateTimeField("Étudiant prévenu des notes", null=True, blank=True)`
- [ ] `makemigrations qcm --name results_notification`, `manage.py test qcm` vert.

### Task 2: Copie corrigée côté étudiant

**Files:** Modify `qcm/services.py`, `qcm/views/results.py`, `qcm/views/student.py`, `qcm/views/__init__.py`, `qcm/urls.py`, `templates/qcm/finished.html`, `templates/qcm/student_exam.html` ; Create `templates/qcm/student_correction.html`, `templates/qcm/_correction_questions.html` ; Test `qcm/tests_results_notification.py`

**Interfaces:**
- Produces: `services.correction_details(attempt, grading=None) -> list[dict]` (clés `question, options, selected, correct, response, is_right`) ; URL nommée `student_correction` (`student/attempts/<int:attempt_id>/correction/`).

- [ ] Tests : 404 avant publication ; 404 pour un autre étudiant ; 404 si tentative en cours ; `show_correction=False` → pas de « bonne réponse » dans la page mais ✓/✗ présents ; `show_correction=True` → « bonne réponse » présent ; lien vers la correction dans `student_exam` une fois publié.
- [ ] Extraire `correction_details` depuis `attempt_result_detail` ; vue `student_correction` (propriétaire, `status != IN_PROGRESS`, `exam.results_published`, sinon `Http404`).
- [ ] Commit.

### Task 3: Envoi des e-mails à la publication

**Files:** Create `qcm/notifications.py`, `templates/emails/results_published_subject.txt`, `templates/emails/results_published.txt`, `templates/emails/results_published.html` ; Modify `qcm/views/results.py`, `templates/qcm/exam_results.html` ; Test `qcm/tests_results_notification.py`

**Interfaces:**
- Produces: `notify_results(exam, request) -> NotifyReport` (namedtuple `sent, failed, no_email`) ; `pending_notifications(exam) -> QuerySet[Attempt]`.

- [ ] Tests : un e-mail par étudiant ayant remis, note absente du corps, lien `/student/attempts/<id>/correction/` présent, `results_notified_at` rempli ; copie en cours → pas d'e-mail ; sans adresse → `no_email=1` ; deux tentatives → un e-mail ; SMTP en panne → notes publiées, `failed>0`, aucun `results_notified_at` ; case « show_correction » cochée à la publication → `exam.show_correction` vrai.
- [ ] Implémenter ; message bilan à l'enseignant.
- [ ] Commit.

### Task 4: Renvoi et bascule du corrigé (page Résultats)

**Files:** Modify `qcm/views/results.py`, `qcm/views/__init__.py`, `qcm/urls.py`, `templates/qcm/exam_results.html` ; Test `qcm/tests_results_notification.py`

**Interfaces:**
- Produces: vues POST `resend_results_notifications` (`teacher/exams/<id>/results/notify/`) et `toggle_correction` (`teacher/exams/<id>/results/correction/`).

- [ ] Tests : renvoi ne cible que les non-prévenus ; renvoi refusé si notes non publiées ; bascule réservée à l'enseignant (403 pour étudiant) et journalisée ; pastille « Prévenu ».
- [ ] Implémenter ; commit.

### Task 5: Configuration et documentation

**Files:** Modify `.env.example`, `docs/DOCUMENTATION_TECHNIQUE.md`, `docs/GUIDE_ENSEIGNANT.md`, `docs/GUIDE_ETUDIANT.md`, `README.md`

- [ ] Réglages Brevo (`smtp-relay.brevo.com`, 587, TLS, identifiant SMTP, clé SMTP, expéditeur vérifié) ; nouvelles fonctions dans les guides.
- [ ] Suite complète verte ; commit.
