from django.http import HttpResponse
from django.utils import timezone
from .models import UserSession,PlatformSetting,BlockedIP

class SessionActivityMiddleware:
    def __init__(self,get_response):self.get_response=get_response
    def __call__(self,request):
        ip=request.META.get("REMOTE_ADDR")
        if ip and BlockedIP.objects.filter(ip_address=ip).exists():return HttpResponse("Accès refusé.",status=403,content_type="text/plain; charset=utf-8")
        if not request.path.startswith(("/static/","/media/","/gestion/")):
            config=PlatformSetting.objects.filter(key="platform").values_list("value",flat=True).first() or {}
            if config.get("maintenance") and not (request.user.is_authenticated and request.user.is_superuser):
                return HttpResponse("<h1>Vociala est en maintenance</h1><p>Nous revenons bientôt. Merci de votre patience.</p>",status=503,content_type="text/html; charset=utf-8")
        response=self.get_response(request)
        if request.user.is_authenticated and request.session.session_key:
            UserSession.objects.filter(session_key=request.session.session_key,user=request.user).update(last_activity=timezone.now())
        return response
