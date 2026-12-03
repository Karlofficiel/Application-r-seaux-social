from django.urls import path
from . import views
app_name="messaging"
urlpatterns=[path("messages/",views.inbox,name="inbox"),path("messages/avec/<str:username>/",views.with_user,name="with_user"),path("messages/<int:conversation_id>/",views.conversation,name="conversation"),path("messages/<int:conversation_id>/envoyer/",views.send,name="send")]
