from django.urls import path
from django.views.generic import TemplateView

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("confidentialite/", TemplateView.as_view(template_name="privacy.html"), name="privacy"),

    # Comptes
    path("accounts/register/", views.student_register, name="student_register"),
    path("accounts/pending/", views.teacher_pending, name="teacher_pending"),
    path("accounts/profile/", views.profile, name="profile"),

    # Connexion avec Google : seules ces adresses sont ouvertes, pas les pages de django-allauth.
    # Les noms google_login, google_callback et socialaccount_signup sont ceux que la bibliothèque attend.
    path("accounts/google/login/", views.google_login, name="google_login"),
    path("accounts/google/login/callback/", views.google_callback, name="google_callback"),
    path("accounts/google/signup/", views.google_signup, name="socialaccount_signup"),
    path("accounts/google/complete/", views.google_complete, name="google_complete"),
    path("accounts/google/link/", views.google_link, name="google_link"),
    path("accounts/google/unlink/", views.google_unlink, name="google_unlink"),
    path("accounts/password/set/", views.password_set, name="password_set"),

    # Administration
    path("dashboard/admin/", views.admin_dashboard, name="admin_dashboard"),
    path("dashboard/admin/users/", views.admin_users, name="admin_users"),
    path("dashboard/admin/users/new/", views.admin_create_user, name="admin_create_user"),
    path("dashboard/admin/journal/", views.admin_journal, name="admin_journal"),
    path("dashboard/admin/users/<int:user_id>/role/", views.admin_set_role, name="admin_set_role"),
    path("dashboard/admin/users/<int:user_id>/toggle-active/", views.admin_toggle_active, name="admin_toggle_active"),
    path("dashboard/admin/users/<int:user_id>/teacher-request/", views.admin_teacher_request, name="admin_teacher_request"),
    path("dashboard/admin/exams/<int:exam_id>/archive/", views.archive_exam, name="admin_archive_exam"),
    path("dashboard/admin/exams/<int:exam_id>/delete/", views.admin_normal_delete_exam, name="admin_normal_delete_exam"),
    path("dashboard/admin/exams/<int:exam_id>/delete-permanently/", views.admin_delete_exam, name="admin_delete_exam"),

    # Classes
    path("classes/create/", views.create_classroom, name="create_classroom"),
    path("classes/join/", views.join_classroom, name="join_classroom"),
    path("classes/archived/", views.archived_classrooms, name="archived_classrooms"),
    path("classes/<int:classroom_id>/", views.classroom_detail, name="classroom_detail"),
    path("classes/<int:classroom_id>/update/", views.update_classroom, name="update_classroom"),
    path("classes/<int:classroom_id>/regenerate-code/", views.regenerate_class_code, name="regenerate_class_code"),
    path("classes/<int:classroom_id>/archive/", views.archive_classroom, name="archive_classroom"),
    path("classes/<int:classroom_id>/delete/", views.delete_classroom, name="delete_classroom"),
    path("classes/<int:classroom_id>/teachers/add/", views.add_coteacher, name="add_coteacher"),
    path("classes/<int:classroom_id>/students/add/", views.add_students_to_classroom, name="add_students_to_classroom"),
    path("classes/<int:classroom_id>/members/<int:membership_id>/remove/", views.remove_classroom_member, name="remove_classroom_member"),
    path("classes/<int:classroom_id>/leave/", views.leave_classroom, name="leave_classroom"),

    # Enseignant
    path("dashboard/teacher/", views.teacher_dashboard, name="teacher_dashboard"),
    path("teacher/to-review/", views.teacher_todo, name="teacher_todo"),
    path("teacher/exams/create/", views.create_exam, name="create_exam"),
    path("teacher/exams/<int:exam_id>/", views.teacher_exam, name="teacher_exam"),
    path("teacher/exams/<int:exam_id>/duration/", views.update_exam_duration, name="update_exam_duration"),
    path("teacher/exams/<int:exam_id>/window/", views.update_exam_window, name="update_exam_window"),
    path("teacher/exams/<int:exam_id>/duplicate/", views.duplicate_exam, name="duplicate_exam"),
    path("teacher/exams/<int:exam_id>/delete/", views.delete_exam, name="delete_exam"),
    path("teacher/exams/<int:exam_id>/settings/", views.update_exam_settings, name="update_exam_settings"),
    path("teacher/exams/<int:exam_id>/close/", views.close_exam, name="close_exam"),
    path("teacher/exams/<int:exam_id>/suspend/", views.suspend_exam, name="suspend_exam"),
    path("teacher/exams/<int:exam_id>/resume/", views.resume_exam, name="resume_exam"),
    path("teacher/exams/<int:exam_id>/archive/", views.archive_exam, name="archive_exam"),
    path("teacher/exams/<int:exam_id>/question/add/", views.add_question, name="add_question"),
    path("teacher/exams/<int:exam_id>/question/<int:question_id>/edit/", views.edit_question, name="edit_question"),
    path("teacher/exams/<int:exam_id>/question/<int:question_id>/move/", views.move_question, name="move_question"),
    path("teacher/exams/<int:exam_id>/question/<int:question_id>/delete/", views.delete_question, name="delete_question"),
    # Éditeur graphique des questions (JSON)
    path("teacher/exams/<int:exam_id>/questions/api/save/", views.api_save_question, name="api_save_question"),
    path("teacher/exams/<int:exam_id>/questions/api/order/", views.api_reorder_questions, name="api_reorder_questions"),
    path("teacher/exams/<int:exam_id>/questions/api/<int:question_id>/duplicate/", views.api_duplicate_question,
         name="api_duplicate_question"),
    path("teacher/exams/<int:exam_id>/questions/api/<int:question_id>/delete/", views.api_delete_question,
         name="api_delete_question"),
    path("teacher/exams/<int:exam_id>/publish/", views.publish_exam, name="publish_exam"),
    path("teacher/exams/<int:exam_id>/students/import/", views.import_exam_students, name="import_exam_students"),
    path("teacher/exams/<int:exam_id>/students/add/", views.add_exam_student, name="add_exam_student"),
    path("teacher/exams/<int:exam_id>/results/", views.exam_results, name="exam_results"),
    path("teacher/exams/<int:exam_id>/results/publish/", views.publish_results, name="publish_results"),
    path("teacher/exams/<int:exam_id>/results/notify/", views.resend_results_notifications,
         name="resend_results_notifications"),
    path("teacher/exams/<int:exam_id>/results/correction/", views.toggle_correction, name="toggle_correction"),
    path("teacher/exams/<int:exam_id>/results/export/", views.export_exam_results, name="export_exam_results"),
    path("teacher/exams/<int:exam_id>/results/export.xlsx", views.export_exam_results, {"fmt": "xlsx"},
         name="export_exam_results_xlsx"),
    path("teacher/exams/<int:exam_id>/results/print/", views.print_exam_results, name="print_exam_results"),
    path("teacher/attempts/<int:attempt_id>/results/", views.attempt_result_detail, name="attempt_result_detail"),
    path("teacher/attempts/<int:attempt_id>/authorize-resume/", views.authorize_resume, name="authorize_resume"),
    path("teacher/attempts/<int:attempt_id>/grant-time/", views.grant_time, name="grant_time"),
    path("teacher/import-qcm/", views.import_qcm, name="import_qcm"),
    path("teacher/import-qcm/preview/", views.import_qcm_preview, name="import_qcm_preview"),

    # Étudiant
    path("dashboard/student/", views.student_dashboard, name="student_dashboard"),
    path("student/todo/", views.student_todo, name="student_todo"),
    path("student/exams/<int:exam_id>/", views.student_exam, name="student_exam"),
    path("student/attempts/<int:attempt_id>/correction/", views.student_correction, name="student_correction"),
    path("student/join-exam/", views.join_exam_by_code, name="join_exam_by_code"),
    path("student/exams/<int:exam_id>/start/", views.start_exam, name="start_exam"),
    path("attempt/<int:attempt_id>/", views.take_exam, name="take_exam"),
    path("attempt/<int:attempt_id>/answer.json", views.submit_answer_api, name="submit_answer_api"),
    path("attempt/<int:attempt_id>/save.json", views.save_answer, name="save_answer"),
    path("attempt/<int:attempt_id>/event/", views.security_event, name="security_event"),
    path("attempt/<int:attempt_id>/ping.json", views.heartbeat, name="exam_heartbeat"),
]
