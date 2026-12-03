from celery import shared_task
from django.core.files.storage import default_storage
from django.utils import timezone
from .models import Story

@shared_task
def delete_expired_stories():
    expired=Story.objects.filter(expires_at__lte=timezone.now())
    count=expired.count()
    for name in expired.values_list("image",flat=True).iterator():
        if name:default_storage.delete(name)
    expired.delete()
    return count
