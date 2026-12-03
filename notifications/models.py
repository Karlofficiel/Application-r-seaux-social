from django.conf import settings
from django.db import models

class Notification(models.Model):
    class Kind(models.TextChoices):
        LIKE = "like", "J’aime"
        COMMENT = "comment", "Commentaire"
        FOLLOW = "follow", "Abonnement"
        FOLLOW_REQUEST = "follow_request", "Demande d’abonnement"
        MENTION = "mention", "Mention"
        MESSAGE = "message", "Message"
        ANNOUNCEMENT = "announcement", "Annonce"
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="notifications_sent")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    text = models.CharField(max_length=240)
    url = models.CharField(max_length=300, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta: ordering = ["-created_at"]
