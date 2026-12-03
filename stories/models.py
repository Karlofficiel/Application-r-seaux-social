from datetime import timedelta
from django.conf import settings
from django.db import models
from django.utils import timezone
from accounts.validators import validate_image

def expiration_time(): return timezone.now() + timedelta(hours=24)

class Story(models.Model):
    class Audience(models.TextChoices):
        FOLLOWERS = "followers", "Abonnés"
        PUBLIC = "public", "Public"
        CLOSE = "close", "Amis proches"
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stories")
    image = models.ImageField(upload_to="stories/%Y/%m/", validators=[validate_image])
    caption = models.CharField(max_length=240, blank=True)
    audience = models.CharField(max_length=12, choices=Audience.choices, default=Audience.FOLLOWERS)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=expiration_time, db_index=True)
    is_hidden = models.BooleanField(default=False)
    class Meta: ordering = ["created_at"]
    @property
    def is_expired(self): return self.expires_at <= timezone.now()

class StoryView(models.Model):
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name="views")
    viewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="story_views")
    viewed_at = models.DateTimeField(auto_now_add=True)
    class Meta: constraints = [models.UniqueConstraint(fields=["story", "viewer"], name="unique_story_viewer")]
