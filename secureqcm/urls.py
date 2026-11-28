from django.contrib import admin
from django.contrib.auth.views import PasswordChangeView
from django.urls import path, include
from django.views.generic import RedirectView

from qcm import views
from qcm.forms import LimitedPasswordChangeForm

admin.site.site_header = "Secure QCM – Administration technique"
admin.site.site_title = "Secure QCM"

urlpatterns = [
    # Placées avant les pages de Django, qui ne limitent pas les essais sur le mot de passe actuel.
    path("admin/password_change/", RedirectView.as_view(pattern_name="password_change")),
    path("accounts/password_change/", PasswordChangeView.as_view(form_class=LimitedPasswordChangeForm),
         name="password_change"),
    path("admin/", admin.site.urls),
    path("accounts/login/", views.UnifiedLoginView.as_view(), name="login"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("qcm.urls")),
]
