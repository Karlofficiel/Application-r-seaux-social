from django.urls import path
from . import views
app_name="stories"
urlpatterns=[path("stories/nouvelle/",views.create,name="create"),path("stories/<int:story_id>/",views.view_story,name="view"),path("stories/<int:story_id>/repondre/",views.reply,name="reply")]
