from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Notification

@shared_task
def send_notification_email(notification_id):
    item=Notification.objects.select_related("recipient","actor").filter(pk=notification_id).first()
    if not item or not item.recipient.email:return False
    actor=f"@{item.actor.username} " if item.actor else ""
    send_mail(f"Nouvelle activité sur Vociala : {item.get_kind_display()}",f"Bonjour {item.recipient.username},\n\n{actor}{item.text}\n\nConsultez votre compte : {reverse('core:home')}",None,[item.recipient.email],fail_silently=True)
    return True

@shared_task
def send_announcement_emails(announcement_id):
    from moderation.models import Announcement
    item=Announcement.objects.filter(pk=announcement_id).first()
    if not item:return 0
    recipients=list(get_user_model().objects.filter(is_active=True).values_list("email",flat=True))
    sent=0
    for start in range(0,len(recipients),100):
        batch=recipients[start:start+100]
        if batch:sent+=send_mail(item.title,item.body,None,batch,fail_silently=True)
    return sent
