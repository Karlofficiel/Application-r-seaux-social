from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from accounts.models import User
from social.models import Follow, FollowRequest, Block, CloseFriend
from posts.models import Post
from moderation.models import AuditLog,Report
from django.contrib.contenttypes.models import ContentType
from core.utils import clean_image, client_ip
from django.core.exceptions import ValidationError


def detail(request, username):
    profile=get_object_or_404(User,username=username,is_active=True)
    blocked=bool(request.user.is_authenticated and (Block.objects.filter(source=profile,target=request.user).exists() or Block.objects.filter(source=request.user,target=profile).exists()))
    if blocked:return render(request,"core/not_found.html",status=404)
    is_owner=request.user.is_authenticated and request.user.pk==profile.pk
    is_following=request.user.is_authenticated and Follow.objects.filter(follower=request.user,following=profile).exists()
    private=profile.is_private and not is_following and not is_owner
    tab=request.GET.get("tab","posts")
    if private:posts=Post.objects.none()
    elif tab=="tagged":
        from django.db.models import Q
        visibility=Q(audience=Post.Audience.PUBLIC,author__is_private=False)
        if request.user.is_authenticated:visibility|=Q(author=request.user)|Q(author__follower_links__follower=request.user,audience=Post.Audience.FOLLOWERS)
        posts=Post.objects.filter(mentions=profile,is_hidden=False).filter(visibility).distinct().prefetch_related("media","likes","hashtags")
    else:
        posts=Post.objects.filter(author=profile,is_hidden=False)
        if not is_owner:
            if is_following:posts=posts.filter(audience__in=[Post.Audience.PUBLIC,Post.Audience.FOLLOWERS])
            else:posts=posts.filter(audience=Post.Audience.PUBLIC,author__is_private=False)
        posts=posts.order_by("-is_pinned","-created_at").prefetch_related("media","likes","hashtags")
    return render(request,"profiles/detail.html",{"profile":profile,"posts":posts,"private":private,"tab":tab,"is_following":is_following,"is_requested":request.user.is_authenticated and FollowRequest.objects.filter(requester=request.user,target=profile).exists(),"is_close_friend":request.user.is_authenticated and CloseFriend.objects.filter(source=request.user,target=profile).exists(),"followers_count":profile.follower_links.count(),"following_count":profile.following_links.count()})

@login_required
def edit(request):
    if request.method=="POST":
        user=request.user
        username=request.POST.get("username","").strip();display=request.POST.get("display_name","").strip();bio=request.POST.get("bio","").strip()
        if len(username)<3 or len(username)>150 or not username.replace("_", "").replace(".", "").isalnum() or User.objects.exclude(pk=user.pk).filter(username__iexact=username).exists():
            messages.error(request,"Ce nom d’utilisateur est invalide ou déjà utilisé.")
        elif len(bio)>180:messages.error(request,"La bio ne peut pas dépasser 180 caractères.")
        else:
            avatar=request.FILES.get("avatar")
            if avatar:
                try:
                    from accounts.validators import validate_image
                    validate_image(avatar)
                    cleaned_avatar=clean_image(avatar)
                except ValidationError as exc:
                    messages.error(request," ".join(exc.messages))
                    return render(request,"profiles/edit.html",status=400)
            user.username=username;user.first_name=display[:150];user.bio=bio;user.is_private=request.POST.get("is_private")=="on"
            if avatar:
                user.avatar.save("avatar.jpg",cleaned_avatar,save=False)
            user.save();messages.success(request,"Profil mis à jour.");return redirect("profiles:detail",username=user.username)
    return render(request,"profiles/edit.html")

@login_required
def requests(request):
    rows=FollowRequest.objects.filter(target=request.user).select_related("requester")
    return render(request,"profiles/requests.html",{"requests":rows})

def connections(request, username, kind):
    profile=get_object_or_404(User,username=username)
    if profile.is_private and profile!=request.user and (not request.user.is_authenticated or not Follow.objects.filter(follower=request.user,following=profile).exists()):return render(request,"core/not_found.html",status=404)
    if kind=="followers":users=User.objects.filter(following_links__following=profile)
    else:users=User.objects.filter(following_links__follower=profile)
    return render(request,"profiles/connections.html",{"profile":profile,"users":users,"kind":kind})

@login_required
def password_change(request):
    form=PasswordChangeForm(request.user,request.POST or None)
    if request.method=="POST" and form.is_valid():
        user=form.save();update_session_auth_hash(request,user);messages.success(request,"Mot de passe modifié.");return redirect("profiles:edit")
    return render(request,"profiles/password.html",{"form":form})

@login_required
def delete_account(request):
    if request.method=="POST":
        request.user.delete();messages.success(request,"Votre compte et ses données personnelles ont été supprimés.");return redirect("accounts:login")
    return render(request,"profiles/delete.html")


@login_required
def report_user(request,username):
    if request.method=="POST":
        target=get_object_or_404(User,username=username)
        if target.pk!=request.user.pk:Report.objects.get_or_create(reporter=request.user,content_type=ContentType.objects.get_for_model(target),object_id=target.pk,defaults={"reason":request.POST.get("reason","Comportement inapproprié")[:80],"details":request.POST.get("details","")[:1200]})
        messages.info(request,"Votre signalement a été transmis à l’équipe de modération.")
    return redirect("profiles:detail",username=username)


@login_required
def saved(request):
    from django.db.models import Q
    posts=Post.objects.filter(saved_by=request.user,is_hidden=False).filter(Q(author=request.user)|Q(audience=Post.Audience.PUBLIC,author__is_private=False)|Q(author__follower_links__follower=request.user,audience=Post.Audience.FOLLOWERS)).select_related("author").prefetch_related("media","likes","hashtags")
    return render(request,"profiles/saved.html",{"posts":posts})
