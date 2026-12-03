from django.urls import path
from .views import advanced,toggle_hashtag
app_name="search"
urlpatterns=[path("recherche/",advanced,name="advanced"),path("hashtags/<int:hashtag_id>/suivre/",toggle_hashtag,name="hashtag_follow")]
