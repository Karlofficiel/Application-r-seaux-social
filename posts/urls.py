from django.urls import path
from . import views
app_name="posts"
urlpatterns=[path("posts/nouveau/",views.create,name="create"),path("posts/<int:post_id>/",views.detail,name="detail"),path("posts/<int:post_id>/modifier/",views.edit,name="edit"),path("posts/<int:post_id>/epingler/",views.pin_toggle,name="pin"),path("posts/<int:post_id>/aimer/",views.like_toggle,name="like"),path("posts/<int:post_id>/enregistrer/",views.save_toggle,name="save"),path("posts/<int:post_id>/partager/",views.share,name="share"),path("posts/<int:post_id>/supprimer/",views.delete,name="delete"),path("posts/<int:post_id>/signaler/",views.report,name="report")]
