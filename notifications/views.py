from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect,render
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from .models import Notification

@login_required
def inbox(request):
    rows=request.user.notifications.select_related("actor")[:100]
    return render(request,"notifications/inbox.html",{"notifications":rows,"unread_count":request.user.notifications.filter(is_read=False).count()})
@login_required
@require_POST
def mark_read(request,notification_id):
    request.user.notifications.filter(pk=notification_id).update(is_read=True)
    next_url=request.POST.get("next","")
    if next_url and url_has_allowed_host_and_scheme(next_url,allowed_hosts={request.get_host()},require_https=request.is_secure()):
        return redirect(next_url)
    return redirect("notifications:inbox")
@login_required
@require_POST
def mark_all_read(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return redirect("notifications:inbox")
