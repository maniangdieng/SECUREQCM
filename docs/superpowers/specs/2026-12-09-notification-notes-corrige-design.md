# Publication des notes : e-mail aux étudiants et copie corrigée

Date : 2026-12-09 · Statut : à valider

## Intention

Aujourd'hui l'enseignant publie les notes d'un examen (toute la classe d'un coup, irréversible,
`publish_results`), mais l'étudiant ne le sait que s'il revient sur le site, et il ne voit que sa note,
pas ce qu'il a faux. On veut :

1. **Prévenir chaque étudiant par e-mail** (via Brevo) quand les notes sont publiées.
2. **Montrer à l'étudiant sa copie corrigée** : ce qu'il a coché, juste ou faux par question, et la
   bonne réponse **seulement si l'enseignant le choisit**.

## Objectifs / non-objectifs

- Objectif : publication toujours globale (toute la classe), comme aujourd'hui.
- Objectif : un e-mail raté ne bloque jamais la publication et peut être renvoyé.
- Objectif : l'enseignant décide d'afficher ou non le corrigé (il peut vouloir réutiliser son sujet via
  « Dupliquer »).
- Non-objectif : publication étudiant par étudiant.
- Non-objectif : statistiques d'ouverture d'e-mail, file d'attente asynchrone.
- Anti-objectif : la note n'apparaît **pas** dans l'e-mail (donnée personnelle) ; un étudiant ne doit
  jamais voir la copie d'un autre ni une copie avant publication ; les événements de surveillance ne sont
  pas montrés à l'étudiant.

## Approches considérées

- **A. SMTP Brevo, envoi synchrone pendant la publication — choisie.** Aucune dépendance : on renseigne
  les variables `DJANGO_EMAIL_*` existantes (`smtp-relay.brevo.com:587`, identifiant et clé SMTP Brevo).
  Une seule connexion SMTP pour tous les messages. Quelques secondes pour une grosse classe : acceptable.
- B. API HTTP Brevo (SDK) : plus rapide en très gros volume, mais dépendance et code liés à Brevo.
- C. File asynchrone (Celery + Redis) : disproportionné pour quelques dizaines d'e-mails.

## Conception

**Modèle (migration 0012)**
- `Exam.show_correction` (bool, défaut `False`) : « Montrer le corrigé aux étudiants ».
- `Attempt.results_notified_at` (datetime, null) : date d'envoi réussi de l'e-mail de notes.

**Envoi** (`qcm/notifications.py`, nouveau)
- `notify_results(exam, request)` : pour chaque tentative terminée (statut ≠ `IN_PROGRESS`) dont
  `results_notified_at` est vide et dont l'étudiant a un e-mail, construit un message (gabarits
  `templates/emails/results_published_subject.txt` / `.txt` / `.html`) avec titre de l'examen, nom de la
  classe et lien absolu vers la copie corrigée. Envoi par une connexion `get_connection()` unique ;
  chaque message réussi met `results_notified_at = now`. Les échecs sont comptés, journalisés
  (`logging`), jamais levés. Retourne `(envoyés, échecs, sans_email)`.
- Un étudiant ayant plusieurs tentatives (reprise autorisée) reçoit un seul e-mail.
- Expéditeur : `DEFAULT_FROM_EMAIL` (adresse vérifiée chez Brevo).

**Publication** (`publish_results`)
- La fenêtre de confirmation contient une case « Montrer le corrigé aux étudiants ».
- Après la transaction de publication (`transaction.on_commit` non nécessaire : appel après le bloc
  `atomic`), appel de `notify_results` ; message à l'enseignant : « Notes publiées. 24 e-mails envoyés,
  2 échecs, 1 étudiant sans adresse ».

**Page Résultats (enseignant)**
- Bouton « Renvoyer aux étudiants non prévenus (n) » quand des copies terminées n'ont pas de
  `results_notified_at` (nouvelle vue POST `resend_results_notifications`).
- Interrupteur « Corrigé visible par les étudiants : oui / non » (vue POST `toggle_correction`), après
  publication.
- Colonne ou pastille « Prévenu » par ligne.
- Audit (`audit`) pour publication, renvoi, bascule du corrigé.

**Copie corrigée (étudiant)**
- Nouvelle URL `student/attempts/<attempt_id>/correction/`, vue `student_correction`.
- Accès : propriétaire de la tentative, tentative terminée, `exam.results_published`. Sinon 404.
- Contenu : note, puis chaque question dans l'ordre de l'examen avec les propositions, celles cochées
  par l'étudiant, ✓ / ✗ par question ; bonnes réponses surlignées seulement si `exam.show_correction`.
  Les bonnes réponses viennent de `grading_of(attempt)` (barème figé), comme la page enseignant ; la
  logique commune est extraite de `attempt_result_detail` vers une fonction de `services.py`.
- Liens vers cette page depuis `finished.html` et `student_exam.html` quand les notes sont publiées.

**Configuration**
- `.env.example`, `docs/DOCUMENTATION_TECHNIQUE.md`, `docs/GUIDE_ENSEIGNANT.md` et `docs/GUIDE_ETUDIANT.md` :
  réglages Brevo et nouvelles fonctions.

**Tests** (`qcm/tests_results_notification.py`, backend `locmem`)
- Publication : un e-mail par étudiant ayant remis, aucun pour copie en cours ni sans adresse, note
  absente du corps, `results_notified_at` rempli.
- Échec SMTP : publication faite, compteur d'échecs, renvoi ne cible que les non-prévenus.
- Copie corrigée : 404 avant publication, 404 pour un autre étudiant, bonnes réponses cachées si
  `show_correction` faux, visibles sinon ; ✓ / ✗ corrects.

## Laissé au constructeur

Mise en forme exacte des pages et de l'e-mail HTML (suivre le style existant), libellés précis.
