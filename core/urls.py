from django.urls import path
from .views import home,protected_media,service_worker
app_name="core"
urlpatterns=[path("",home,name="home"),path("media/<path:filename>",protected_media,name="protected_media"),path("sw.js",service_worker,name="service_worker")]
