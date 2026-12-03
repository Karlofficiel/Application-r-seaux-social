from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.conf import settings
from .models import Notification

def notify(recipient, actor, kind, text, url=""):
    if not recipient:return None
    if actor and recipient.pk == actor.pk and kind != Notification.Kind.ANNOUNCEMENT:return None
    item=Notification.objects.create(recipient=recipient,actor=actor,kind=kind,text=text[:240],url=url[:300])
    try:
        async_to_sync(get_channel_layer().group_send)(f"notifications_{recipient.pk}",{"type":"notification.event","payload":{"id":item.pk,"kind":item.kind,"text":item.text,"url":item.url,"created_at":item.created_at.isoformat()}})
    except Exception:
        pass
    try:
        if not settings.EMAIL_NOTIFICATIONS_ENABLED:return item
        from .tasks import send_notification_email
        transaction.on_commit(lambda: send_notification_email.delay(item.pk))
    except Exception:
        pass
    return item
