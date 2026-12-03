from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver
from moderation.models import LoginEvent, UserSession
from core.utils import client_ip

@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):
    LoginEvent.objects.create(user=user, identifier=user.email, ip_address=client_ip(request), user_agent=request.META.get("HTTP_USER_AGENT", "")[:300], successful=True)
    if request.session.session_key:
        UserSession.objects.update_or_create(session_key=request.session.session_key, defaults={"user":user,"ip_address":client_ip(request),"user_agent":request.META.get("HTTP_USER_AGENT", "")[:300]})

@receiver(user_logged_out)
def remove_session(sender, request, user, **kwargs):
    key = request.session.session_key
    if key: UserSession.objects.filter(session_key=key).delete()

@receiver(user_login_failed)
def record_failed_login(sender, credentials, request, **kwargs):
    if request:
        LoginEvent.objects.create(identifier=str(credentials.get("username", ""))[:254], ip_address=client_ip(request), user_agent=request.META.get("HTTP_USER_AGENT", "")[:300], successful=False)
