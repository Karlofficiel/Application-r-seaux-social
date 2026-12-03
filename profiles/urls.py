from django.urls import path
from . import views
app_name="profiles"
urlpatterns=[path("u/<str:username>/",views.detail,name="detail"),path("u/<str:username>/signaler/",views.report_user,name="report"),path("profil/modifier/",views.edit,name="edit"),path("profil/mot-de-passe/",views.password_change,name="password"),path("profil/supprimer/",views.delete_account,name="delete"),path("profil/demandes/",views.requests,name="requests"),path("profil/enregistrements/",views.saved,name="saved"),path("u/<str:username>/<str:kind>/",views.connections,name="connections")]
