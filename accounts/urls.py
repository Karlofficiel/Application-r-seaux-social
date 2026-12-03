from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views
app_name = "accounts"
urlpatterns = [
 path("inscription/", views.signup, name="signup"),
 path("verifier-nom/", views.username_availability, name="username_availability"),
 path("connexion/", views.VocialaLoginView.as_view(), name="login"),
 path("deconnexion/", LogoutView.as_view(), name="logout"),
 path("mot-de-passe-oublie/", views.LimitedPasswordResetView.as_view(), name="password_reset"),
 path("mot-de-passe-envoye/", views.StyledPasswordResetDoneView.as_view(), name="password_reset_done"),
 path("reinitialiser/<uidb64>/<token>/", views.StyledPasswordResetConfirmView.as_view(), name="password_reset_confirm"),
 path("mot-de-passe-reinitialise/", views.StyledPasswordResetCompleteView.as_view(), name="password_reset_complete"),
]
