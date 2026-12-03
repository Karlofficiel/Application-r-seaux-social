from django.conf import settings
from django.core.validators import MinLengthValidator
from django.db import models
from django.utils import timezone
from accounts.validators import validate_image

class Hashtag(models.Model):
    name = models.CharField(max_length=80, unique=True, db_index=True)
    is_blocked = models.BooleanField(default=False)
    followers = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="followed_hashtags")
    def __str__(self): return f"#{self.name}"

class Post(models.Model):
    class Audience(models.TextChoices):
        PUBLIC = "public", "Public"
        FOLLOWERS = "followers", "Abonnés"
        PRIVATE = "private", "Privé"
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")
    text = models.TextField(blank=True, validators=[MinLengthValidator(1)])
    audience = models.CharField(max_length=12, choices=Audience.choices, default=Audience.PUBLIC, db_index=True)
    location = models.CharField(max_length=140, blank=True)
    hashtags = models.ManyToManyField(Hashtag, blank=True, related_name="posts")
    mentions = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="mentioned_posts")
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="liked_posts")
    saved_by = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="saved_posts")
    shares_count = models.PositiveIntegerField(default=0)
    is_pinned = models.BooleanField(default=False)
    is_hidden = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["-created_at", "audience"])]
    def __str__(self): return f"Publication de @{self.author.username}"
    @property
    def like_count(self): return self.likes.count()

class PostMedia(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="media")
    image = models.ImageField(upload_to="posts/%Y/%m/", validators=[validate_image])
    alt_text = models.CharField(max_length=180, blank=True)
    position = models.PositiveSmallIntegerField(default=0)
    class Meta: ordering = ["position", "id"]

class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies")
    text = models.CharField(max_length=2000)
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="liked_comments")
    is_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["created_at"]
