import csv
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.sessions.models import Session
from django.http import HttpResponse
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from django.db.models import Q,Count
from django.db.models.functions import TruncMonth
from django.views.decorators.http import require_POST
from moderation.models import Report,AuditLog,UserSession,LoginEvent,Announcement,BlockedIP
from posts.models import Post
from stories.models import Story
from notifications.models import Notification
from notifications.services import notify
from core.utils import client_ip

U=get_user_model()
def admin_only(view):return user_passes_test(lambda u:u.is_authenticated and u.is_superuser,login_url="accounts:login")(view)
def moderator_only(view):return user_passes_test(lambda u:u.is_authenticated and (u.is_superuser or u.groups.filter(name="Moderators").exists()),login_url="accounts:login")(view)

@admin_only
def index(request):
    today=timezone.localdate();week_start=today-timedelta(days=today.weekday());month_start=today.replace(day=1)
    pending=Report.objects.filter(status=Report.Status.PENDING).count()
    signup_series=list(U.objects.annotate(month=TruncMonth("date_joined")).values("month").annotate(total=Count("id")).order_by("-month")[:12])
    signup_series.reverse()
    context={"users_count":U.objects.count(),"new_today":U.objects.filter(date_joined__date=today).count(),"new_week":U.objects.filter(date_joined__date__gte=week_start).count(),"new_month":U.objects.filter(date_joined__date__gte=month_start).count(),"posts_count":Post.objects.count(),"stories_count":Story.objects.filter(expires_at__gt=timezone.now()).count(),"pending_reports":pending,"online":UserSession.objects.filter(last_activity__gte=timezone.now()-timedelta(minutes=5)).count(),"recent_reports":Report.objects.select_related("reporter","moderator")[:10],"recent_audits":AuditLog.objects.select_related("actor")[:10],"signup_series":signup_series}
    return render(request,"dashboard_admin/index.html",context)

@admin_only
def users(request):
    query=request.GET.get("q","").strip();status_filter=request.GET.get("status","");rows=U.objects.all().order_by("-date_joined")
    if query:rows=rows.filter(Q(username__icontains=query)|Q(email__icontains=query))
    if status_filter=="active":rows=rows.filter(is_active=True,is_banned=False)
    elif status_filter=="suspended":rows=rows.filter(is_active=False,is_banned=False)
    elif status_filter=="banned":rows=rows.filter(is_banned=True)
    elif status_filter=="verified":rows=rows.filter(is_verified=True)
    return render(request,"dashboard_admin/users.html",{"users":rows[:200],"query":query,"status_filter":status_filter})

@admin_only
@require_POST
def user_action(request,user_id,action):
    user=get_object_or_404(U,pk=user_id)
    if user.pk==request.user.pk:return redirect("dashboard_admin:users")
    actions={"suspend":lambda:(setattr(user,"is_active",False),setattr(user,"suspended_until",timezone.now()+timedelta(days=7))),"ban":lambda:(setattr(user,"is_active",False),setattr(user,"is_banned",True)),"activate":lambda:(setattr(user,"is_active",True),setattr(user,"is_banned",False),setattr(user,"suspended_until",None)),"verify":lambda:setattr(user,"is_verified",not user.is_verified)}
    if action=="moderator":
        group,_=Group.objects.get_or_create(name="Moderators")
        if user.groups.filter(pk=group.pk).exists():user.groups.remove(group)
        else:user.groups.add(group)
        target=str(user)
    elif action=="delete":user.delete();target=f"user:{user_id}"
    elif action=="disconnect":
        for row in UserSession.objects.filter(user=user):Session.objects.filter(session_key=row.session_key).delete()
        UserSession.objects.filter(user=user).delete();target=str(user)
    elif action in actions:actions[action]();user.save(update_fields={"suspend":["is_active","suspended_until"],"ban":["is_active","is_banned"],"activate":["is_active","is_banned","suspended_until"],"verify":["is_verified"]}[action]);target=str(user)
    else:return redirect("dashboard_admin:users")
    AuditLog.objects.create(actor=request.user,action=f"user.{action}",target=target,ip_address=client_ip(request))
    messages.success(request,"Action administrateur enregistrée.");return redirect("dashboard_admin:users")

@moderator_only
def reports(request):return render(request,"dashboard_admin/reports.html",{"reports":Report.objects.select_related("reporter","moderator","content_type")[:300]})

@moderator_only
@require_POST
def report_action(request,report_id,action):
    report=get_object_or_404(Report,pk=report_id,status=Report.Status.PENDING)
    if action not in ("resolve","reject"):return redirect("dashboard_admin:reports")
    report.status=Report.Status.RESOLVED if action=="resolve" else Report.Status.REJECTED;report.moderator=request.user;report.decision=request.POST.get("decision","")[:1200];report.reviewed_at=timezone.now();report.save()
    target=report.target
    if action=="resolve" and hasattr(target,"is_hidden"):target.is_hidden=True;target.save(update_fields=["is_hidden"])
    elif action=="resolve" and isinstance(target,U):target.is_active=False;target.save(update_fields=["is_active"])
    AuditLog.objects.create(actor=request.user,action=f"report.{action}",target=str(report.pk),ip_address=client_ip(request))
    return redirect("dashboard_admin:reports")

@admin_only
def audit(request):return render(request,"dashboard_admin/audit.html",{"logs":AuditLog.objects.select_related("actor")[:500],"sessions":UserSession.objects.select_related("user").order_by("-last_activity")[:200],"events":LoginEvent.objects.select_related("user").order_by("-created_at")[:200]})

@admin_only
@require_POST
def disconnect(request,session_id):
    row=get_object_or_404(UserSession,pk=session_id);Session.objects.filter(session_key=row.session_key).delete();AuditLog.objects.create(actor=request.user,action="session.disconnect",target=str(row.user_id),ip_address=client_ip(request));row.delete();return redirect("dashboard_admin:audit")

@admin_only
def export_users(request):
    response=HttpResponse(content_type="text/csv; charset=utf-8");response["Content-Disposition"]='attachment; filename="vociala-utilisateurs.csv"';response.write("\ufeff")
    writer=csv.writer(response);writer.writerow(["id","pseudo","email","actif","badge","date_creation"])
    for user in U.objects.all().iterator():writer.writerow([user.pk,user.username,user.email,user.is_active,user.is_verified,user.date_joined.isoformat()])
    AuditLog.objects.create(actor=request.user,action="users.export_csv",ip_address=client_ip(request));return response

@admin_only
def announcement(request):
    groups=Group.objects.all().order_by("name")
    if request.method=="POST":
        title=request.POST.get("title","").strip()[:160];body=request.POST.get("body","").strip()[:3000]
        if title and body:
            audience=request.POST.get("audience","all")
            recipients=U.objects.filter(is_active=True)
            if audience=="verified":recipients=recipients.filter(is_verified=True)
            elif audience.startswith("group:"):
                group=Group.objects.filter(pk=audience.split(":",1)[1]).first()
                if not group:
                    messages.error(request,"Le groupe sélectionné n’existe pas.")
                    return render(request,"dashboard_admin/announcement.html",{"groups":groups},status=400)
                recipients=recipients.filter(groups=group)
            elif audience!="all":
                messages.error(request,"Choisissez une audience valide.")
                return render(request,"dashboard_admin/announcement.html",{"groups":groups},status=400)
            Announcement.objects.create(title=title,body=body,audience=audience,created_by=request.user)
            for user in recipients.iterator():notify(user,request.user,Notification.Kind.ANNOUNCEMENT,f"{title} — {body}","/notifications/")
            AuditLog.objects.create(actor=request.user,action="announcement.send",target=f"{audience}:{title}",ip_address=client_ip(request));messages.success(request,"Annonce envoyée au public sélectionné.");return redirect("dashboard_admin:index")
    return render(request,"dashboard_admin/announcement.html",{"groups":groups})


@admin_only
def settings_page(request):
    from moderation.models import PlatformSetting
    if request.method=="POST":
        PlatformSetting.objects.update_or_create(key="platform",defaults={"value":{"maintenance":request.POST.get("maintenance")=="on","registrations":request.POST.get("registrations")=="on","banned_hashtags":[x.strip().lstrip("#").lower() for x in request.POST.get("banned_hashtags","").split(",") if x.strip()]},"updated_by":request.user})
        AuditLog.objects.create(actor=request.user,action="platform.settings.update",ip_address=client_ip(request));messages.success(request,"Paramètres enregistrés.");return redirect("dashboard_admin:settings")
    settings=PlatformSetting.objects.filter(key="platform").first()
    value=settings.value if settings else {}
    return render(request,"dashboard_admin/settings.html",{"value":value})

@admin_only
def hashtags(request):
    from posts.models import Hashtag
    if request.method=="POST":
        action=request.POST.get("action");tag=get_object_or_404(Hashtag,pk=request.POST.get("tag_id"))
        if action=="block":tag.is_blocked=not tag.is_blocked;tag.save(update_fields=["is_blocked"])
        elif action=="merge":
            target=get_object_or_404(Hashtag,pk=request.POST.get("target_id"))
            if target.pk!=tag.pk:
                for post in tag.posts.all():post.hashtags.add(target)
                tag.delete()
        AuditLog.objects.create(actor=request.user,action=f"hashtag.{action}",target=tag.name,ip_address=client_ip(request));return redirect("dashboard_admin:hashtags")
    return render(request,"dashboard_admin/hashtags.html",{"hashtags":Hashtag.objects.annotate(total_posts=Count("posts")).order_by("name")[:500]})


@admin_only
def blocked_ips(request):
    if request.method=="POST":
        ip=request.POST.get("ip_address","").strip();reason=request.POST.get("reason","").strip()[:200]
        try:
            if ip==client_ip(request):raise ValueError("L’adresse courante ne peut pas être bloquée.")
            BlockedIP.objects.get_or_create(ip_address=ip,defaults={"reason":reason,"created_by":request.user});AuditLog.objects.create(actor=request.user,action="ip.block",target=ip,ip_address=client_ip(request));messages.success(request,"Adresse IP bloquée.")
        except Exception:messages.error(request,"Adresse IP invalide ou impossible à bloquer.")
        return redirect("dashboard_admin:blocked_ips")
    return render(request,"dashboard_admin/blocked_ips.html",{"ips":BlockedIP.objects.select_related("created_by").order_by("-created_at")})

@admin_only
@require_POST
def unblock_ip(request,ip_id):
    row=get_object_or_404(BlockedIP,pk=ip_id);ip=str(row.ip_address);row.delete();AuditLog.objects.create(actor=request.user,action="ip.unblock",target=ip,ip_address=client_ip(request));return redirect("dashboard_admin:blocked_ips")


@admin_only
def export_statistics(request):
    response=HttpResponse(content_type="text/csv; charset=utf-8");response["Content-Disposition"]='attachment; filename="vociala-statistiques.csv"';response.write("\ufeff")
    writer=csv.writer(response);writer.writerow(["Indicateur","Valeur"]);writer.writerow(["Utilisateurs",U.objects.count()]);writer.writerow(["Utilisateurs actifs",U.objects.filter(is_active=True).count()]);writer.writerow(["Publications",Post.objects.count()]);writer.writerow(["Stories actives",Story.objects.filter(expires_at__gt=timezone.now()).count()]);writer.writerow(["Signalements en attente",Report.objects.filter(status=Report.Status.PENDING).count()]);AuditLog.objects.create(actor=request.user,action="stats.export_csv",ip_address=client_ip(request));return response


@admin_only
def export_audit(request):
    response=HttpResponse(content_type="text/csv; charset=utf-8");response["Content-Disposition"]='attachment; filename="vociala-journal-audit.csv"';response.write("\ufeff")
    writer=csv.writer(response);writer.writerow(["date","acteur","action","cible","ip","metadata"])
    for row in AuditLog.objects.select_related("actor").iterator():writer.writerow([row.created_at.isoformat(),row.actor.username if row.actor else "",row.action,row.target,row.ip_address,row.metadata])
    AuditLog.objects.create(actor=request.user,action="audit.export_csv",ip_address=client_ip(request));return response
