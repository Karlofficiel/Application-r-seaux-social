from django.urls import path
from . import views
app_name="notifications"
urlpatterns=[path("notifications/",views.inbox,name="inbox"),
             path("notifications/<int:notification_id>/lue/",views.mark_read,name="read"),
             path("notifications/tout-lire/",views.mark_all_read,name="all_read")]
