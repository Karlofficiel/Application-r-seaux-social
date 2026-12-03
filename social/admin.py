from django.contrib import admin
from .models import Follow,FollowRequest,Block,Mute,CloseFriend
admin.site.register([Follow,FollowRequest,Block,Mute,CloseFriend])
