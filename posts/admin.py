from django.contrib import admin
from .models import Post,PostMedia,Comment,Hashtag
admin.site.register([Post,PostMedia,Comment,Hashtag])
