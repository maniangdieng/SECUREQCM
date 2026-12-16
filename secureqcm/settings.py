"""
Configuration Django de Secure QCM.

Toutes les valeurs sensibles ou dépendantes de l'environnement sont lues dans
les variables d'environnement (voir `.env.example`). Aucune adresse IP n'est
codée en dur : renseignez DJANGO_ALLOWED_HOSTS et DJANGO_CSRF_TRUSTED_ORIGINS.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise RuntimeError("DJANGO_SECRET_KEY doit être défini lorsque DJANGO_DEBUG=0.")
    SECRET_KEY = "dev-only-insecure-key-change-me"

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "qcm.apps.QcmConfig",
    "axes",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "qcm.google.ProfileCompletionMiddleware",
    # Doit rester en dernier (django-axes).
    "axes.middleware.AxesMiddleware",
]
ROOT_URLCONF = "secureqcm.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "qcm.context_processors.app_role",
    ]},
}]
WSGI_APPLICATION = "secureqcm.wsgi.application"

if os.getenv("POSTGRES_HOST"):
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB"),
        "USER": os.getenv("POSTGRES_USER"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD"),
        "HOST": os.getenv("POSTGRES_HOST"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }}
else:
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        # SQLite ignore select_for_update : en mode IMMEDIATE, chaque transaction prend le verrou
        # d'écriture dès son ouverture, et les requêtes simultanées (ex. deux événements de
        # sécurité au même instant) attendent leur tour au lieu d'échouer en « database is locked ».
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20},
    }}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Dakar"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "/accounts/login/"

# Limitation des tentatives de connexion (django-axes). Voir l'issue #6.
# Le blocage porte sur le couple identifiant + adresse IP : pendant un examen,
# un étudiant qui se trompe ne bloque ni ses camarades (même salle, parfois même
# IP derrière un routeur) ni son propre compte depuis un autre poste.
AUTHENTICATION_BACKENDS = [
    "qcm.auth_backends.AxesBackend",  # en premier
    "django.contrib.auth.backends.ModelBackend",
]
AXES_ENABLED = os.getenv("AXES_ENABLED", "1") == "1"
AXES_FAILURE_LIMIT = int(os.getenv("AXES_FAILURE_LIMIT", "5"))
AXES_COOLOFF_TIME = int(os.getenv("AXES_COOLOFF_MINUTES", "15")) / 60  # en heures
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_RESET_ON_SUCCESS = True
# Un essai pendant le blocage ne relance pas les 15 minutes (sinon l'étudiant qui réessaie reste bloqué).
AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False
# Derrière un reverse proxy (Caddy en HTTPS), lire la vraie IP dans X-Forwarded-For.
# À activer uniquement quand l'application n'est joignable QUE par le proxy (voir qcm/client_ip.py).
if os.getenv("AXES_BEHIND_PROXY", "0") == "1":
    AXES_CLIENT_IP_CALLABLE = "qcm.client_ip.client_ip_behind_proxy"
AXES_LOCKOUT_TEMPLATE = "registration/lockout.html"
AXES_VERBOSE = False
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

# Connexion avec Google (#47), facultative : active seulement si les deux clés sont renseignées.
# django-allauth ne sert qu'à Google : ses pages et ses adresses de comptes locaux ne sont pas ouvertes
# (seules celles déclarées dans qcm/urls.py existent).
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE_LOGIN_ENABLED = bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)
SOCIALACCOUNT_PROVIDERS = {"google": {
    # Seuls le nom et l'adresse e-mail sont demandés.
    "SCOPE": ["profile", "email"],
    # Postes partagés : Google demande toujours quel compte utiliser.
    "AUTH_PARAMS": {"prompt": "select_account"},
    "OAUTH_PKCE_ENABLED": True,
}}
if GOOGLE_LOGIN_ENABLED:
    SOCIALACCOUNT_PROVIDERS["google"]["APPS"] = [{"client_id": GOOGLE_CLIENT_ID, "secret": GOOGLE_CLIENT_SECRET}]
ACCOUNT_ADAPTER = "qcm.google.AccountAdapter"
SOCIALACCOUNT_ADAPTER = "qcm.google.GoogleAdapter"
SOCIALACCOUNT_ONLY = True
SOCIALACCOUNT_AUTO_SIGNUP = False  # le profil est complété avant toute création de compte
ACCOUNT_EMAIL_VERIFICATION = "none"
ACCOUNT_LOGIN_METHODS = {"username"}
ACCOUNT_SIGNUP_FIELDS = ["username*"]
ACCOUNT_UNIQUE_EMAIL = False  # l'adresse n'identifie pas un compte dans cette application

# Sessions (cahier §13) : fermeture après N heures d'inactivité. Chaque requête repousse l'échéance ;
# le minimum dépasse la durée maximale d'un examen (180 min), qui n'est donc jamais coupé.
SESSION_HOURS = int(os.getenv("DJANGO_SESSION_HOURS", "8"))
if SESSION_HOURS < 4:
    raise RuntimeError("DJANGO_SESSION_HOURS doit valoir au moins 4.")
SESSION_COOKIE_AGE = SESSION_HOURS * 3600
SESSION_SAVE_EVERY_REQUEST = True

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# En production (HTTPS derrière un reverse proxy), activer DJANGO_SECURE_COOKIES=1.
if os.getenv("DJANGO_SECURE_COOKIES", "0") == "1":
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# E-mails (réinitialisation du mot de passe). Console en développement ;
# en production : DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend.
EMAIL_BACKEND = os.getenv("DJANGO_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.getenv("DJANGO_EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.getenv("DJANGO_EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("DJANGO_EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("DJANGO_EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("DJANGO_EMAIL_USE_TLS", "1") == "1"
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.getenv("DJANGO_DEFAULT_FROM_EMAIL", "Secure QCM <ne-pas-repondre@localhost>")

# Import de QCM : limite applicative des fichiers téléversés (15 Mo).
DATA_UPLOAD_MAX_MEMORY_SIZE = 16 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 16 * 1024 * 1024

# Imprévus pendant un examen : temps rendu au plus, par copie, après des coupures (courant, réseau, panne).
EXAM_PAUSE_LIMIT_MINUTES = int(os.getenv("EXAM_PAUSE_LIMIT_MINUTES", "15"))
