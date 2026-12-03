from django.db.models import Count, Q
from django.shortcuts import render
from posts.models import Post
from stories.models import Story
from social.models import Follow,Block,Mute
from django.utils import timezone
from django.db.models import Case,When,Value,IntegerField
from django.core.paginator import Paginator

def home(request):
    authenticated=request.user.is_authenticated
    if authenticated:
        following_ids=Follow.objects.filter(follower=request.user).values_list("following_id",flat=True)
        blocked_ids=list(Block.objects.filter(source=request.user).values_list("target_id",flat=True))+list(Block.objects.filter(target=request.user).values_list("source_id",flat=True))
        muted_ids=Mute.objects.filter(source=request.user).values_list("target_id",flat=True)
        posts=Post.objects.filter(is_hidden=False).filter(Q(author=request.user)|Q(audience=Post.Audience.PUBLIC,author__is_private=False)|Q(author_id__in=following_ids,audience__in=[Post.Audience.FOLLOWERS,Post.Audience.PUBLIC])).exclude(author_id__in=blocked_ids).exclude(author_id__in=muted_ids).select_related("author").prefetch_related("media","likes","hashtags","comments").annotate(popularity=Count("likes")).annotate(feed_rank=Case(When(author_id__in=following_ids,then=Value(0)),default=Value(1),output_field=IntegerField())).order_by("feed_rank","-popularity","-created_at")
        stories=Story.objects.filter(expires_at__gt=timezone.now(),is_hidden=False).filter(
            Q(author=request.user)
            | Q(author_id__in=following_ids,audience__in=[Story.Audience.PUBLIC,Story.Audience.FOLLOWERS])
            | Q(author__is_private=False,audience=Story.Audience.PUBLIC)
            | (Q(author__closefriend_sent__target=request.user,audience=Story.Audience.CLOSE)
               & (Q(author__is_private=False)|Q(author_id__in=following_ids)))
        ).exclude(author_id__in=blocked_ids).exclude(author_id__in=muted_ids).distinct().select_related("author").order_by("created_at")
        unread_count=request.user.notifications.filter(is_read=False).count()
    else:
        posts=Post.objects.filter(is_hidden=False,audience=Post.Audience.PUBLIC,author__is_private=False).select_related("author").prefetch_related("media","likes","hashtags","comments").annotate(popularity=Count("likes")).order_by("-popularity","-created_at")
        stories=Story.objects.filter(expires_at__gt=timezone.now(),is_hidden=False,audience=Story.Audience.PUBLIC,author__is_private=False).select_related("author").order_by("created_at")
        unread_count=0
    page_obj=Paginator(posts,10).get_page(request.GET.get("page"))
    if request.GET.get("partial"):return render(request,"posts/_feed_items.html",{"page_obj":page_obj})
    return render(request,"core/home.html",{"posts":posts,"page_obj":page_obj,"stories":stories,"unread_count":unread_count})

def not_found(request, exception=None):return render(request,"core/not_found.html",status=404)


def forbidden(request,exception=None):return render(request,"core/error.html",{"code":"403","message":"Vous n’avez pas accès à cette page."},status=403)
def server_error(request):return render(request,"core/error.html",{"code":"500","message":"Une erreur est survenue. Réessayez dans un instant."},status=500)


def protected_media(request,filename):
    from django.core.files.storage import default_storage
    from django.http import FileResponse,Http404
    import mimetypes
    from django.utils.http import content_disposition_header
    from accounts.models import User
    from posts.models import PostMedia
    from stories.models import Story
    from messaging.models import Message
    from social.models import Block
    name=filename.lstrip("/")
    avatar=User.objects.filter(avatar=name).first()
    media=PostMedia.objects.select_related("post","post__author").filter(image=name).first()
    story=Story.objects.select_related("author").filter(image=name).first()
    message=Message.objects.select_related("conversation").filter(image=name).first()
    allowed=False
    if avatar:allowed=True
    elif media:
        from posts.views import can_view
        allowed=can_view(request.user,media.post)
    elif story:
        from stories.views import can_view_story
        allowed=can_view_story(request.user,story)
    elif message and request.user.is_authenticated:
        others=message.conversation.memberships.exclude(user=request.user).values_list("user_id",flat=True)
        blocked=Block.objects.filter(Q(source=request.user,target_id__in=others)|Q(target=request.user,source_id__in=others)).exists()
        allowed=not blocked and message.conversation.memberships.filter(user=request.user).exists()
    if not allowed or not default_storage.exists(name):raise Http404
    content_type=mimetypes.guess_type(name)[0] or "application/octet-stream"
    response=FileResponse(default_storage.open(name,"rb"),content_type=content_type)
    response["Content-Disposition"]=content_disposition_header(False,name.rsplit("/",1)[-1])
    response["Cache-Control"]="private, max-age=300"
    response["X-Content-Type-Options"]="nosniff"
    return response


def service_worker(request):
    from django.http import FileResponse
    from pathlib import Path
    response=FileResponse(open(Path(__file__).resolve().parent/"static/accounts/sw.js","rb"),content_type="application/javascript")
    response["Service-Worker-Allowed"]="/"
    response["Cache-Control"]="no-cache"
    return response
