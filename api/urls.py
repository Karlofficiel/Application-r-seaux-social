from django.urls import path
from . import views
from posts.models import Comment
from posts.models import Hashtag
urlpatterns=[path("api/posts/<int:post_id>/like/",views.toggle_like,name="api-like"),path("api/posts/<int:post_id>/comments/",views.add_comment,name="api-comment"),path("api/users/<str:username>/follow/",views.follow,name="api-follow"),path("api/comments/<int:comment_id>/like/",views.toggle_comment_like,name="api-comment-like"),path("api/hashtags/<int:hashtag_id>/follow/",views.toggle_hashtag_follow,name="api-hashtag-follow")]
