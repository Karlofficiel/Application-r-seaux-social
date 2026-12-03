from django.urls import path
from . import views
app_name="social"
urlpatterns=[path("suivre/<str:username>/",views.follow_toggle,name="follow"),path("demandes/<int:request_id>/<str:action>/",views.follow_request_action,name="request_action"),path("u/<str:username>/relations/<str:relation>/",views.relation_toggle,name="relation")]
