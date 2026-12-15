"""
Vues de Secure QCM, découpées par espace fonctionnel :

- auth.py        connexion unifiée, inscription étudiant, profil
- google.py      connexion et inscription avec Google
- admin.py       espace (super-)administrateur
- classrooms.py  classes façon Google Classroom
- teacher.py     examens et questions côté enseignant
- imports.py     import de sujets PDF / Word / Excel
- student.py     tableau de bord étudiant, code d'examen
- attempts.py    passage de l'examen (chronomètre, sécurité)
- results.py     résultats, copies, export CSV
"""
from .auth import UnifiedLoginView, home, student_register, teacher_pending, profile  # noqa: F401
from .google import (google_login, google_callback, google_signup, google_complete, google_link,  # noqa: F401
                     google_unlink, password_set)
from .admin import (admin_dashboard, admin_users, admin_set_role, admin_toggle_active, admin_teacher_request,  # noqa: F401
                    admin_delete_exam, admin_normal_delete_exam, admin_create_user, admin_journal)
from .classrooms import (create_classroom, classroom_detail, update_classroom, regenerate_class_code,  # noqa: F401
                         archive_classroom, delete_classroom, add_coteacher, add_students_to_classroom,
                         remove_classroom_member, join_classroom, leave_classroom, archived_classrooms)
from .teacher import (teacher_dashboard, teacher_todo, create_exam, update_exam_duration, delete_exam,  # noqa: F401
                      teacher_exam, add_question, edit_question, move_question, delete_question, publish_exam,
                      import_exam_students, update_exam_settings, update_exam_window, duplicate_exam,
                      close_exam, suspend_exam, resume_exam, archive_exam, add_exam_student)
from .imports import import_qcm, import_qcm_preview  # noqa: F401
from .question_editor import (api_save_question, api_duplicate_question, api_delete_question,  # noqa: F401
                              api_reorder_questions)
from .student import (student_dashboard, student_todo, student_exam, join_exam_by_code,  # noqa: F401
                      student_correction)
from .attempts import (start_exam, take_exam, submit_answer_api, save_answer, security_event,  # noqa: F401
                       heartbeat, authorize_resume, grant_time, advance, close_attempt, finished_score_context)
from .results import (exam_results, publish_results, attempt_result_detail, export_exam_results,  # noqa: F401
                      print_exam_results, resend_results_notifications, toggle_correction)
from ..services import calculate_score, question_time_seconds  # noqa: F401  (compatibilité avec l'ancien import)
