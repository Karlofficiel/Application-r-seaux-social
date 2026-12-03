from django.conf import settings
from django.db import models
from django.db.models import Q

class Follow(models.Model):
    follower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="following_links")
    following = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="follower_links")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["follower", "following"], name="unique_follow_pair"), models.CheckConstraint(condition=~Q(follower=models.F("following")), name="no_self_follow")]
        ordering = ["-created_at"]

class FollowRequest(models.Model):
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="follow_requests_sent")
    target = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="follow_requests_received")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["requester", "target"], name="unique_follow_request"), models.CheckConstraint(condition=~Q(requester=models.F("target")), name="no_self_follow_request")]

class UserRelation(models.Model):
    source = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="%(class)s_sent")
    target = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="%(class)s_received")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        abstract = True
        constraints = [models.UniqueConstraint(fields=["source", "target"], name="%(class)s_unique_pair"), models.CheckConstraint(condition=~Q(source=models.F("target")), name="%(class)s_no_self")]

class Block(UserRelation): pass
class Mute(UserRelation): pass
class CloseFriend(UserRelation): pass
