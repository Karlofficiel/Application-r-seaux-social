import re
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit
from accounts.models import User
from .models import Post,PostMedia,Comment,Hashtag
from accounts.validators import validate_image
from .forms import PostForm,CommentForm
from social.models import Follow,Block
from core.utils import clean_image,safe_back
from notifications.services import notify
from notifications.models import Notification
from moderation.models import Report,PlatformSetting
from django.contrib.contenttypes.models import ContentType

@login_required
@ratelimit(key="user",rate="20/h",method="POST",block=True)
def create(request):
    form=PostForm(request.POST or None,request.FILES or None)
    if request.method=="POST" and form.is_valid():
        invalid=None
        for upload in request.FILES.getlist("images"):
            try:validate_image(upload)
            except Exception as exc:invalid=exc;break
        if invalid:
            messages.error(request,"Image invalide ou trop volumineuse. Utilisez un fichier JPEG, PNG ou WebP de 10 Mo maximum.")
            return render(request,"posts/create.html",{"form":form})
        if len(form.cleaned_data.get("text", ""))>5000:
            messages.error(request,"Le texte ne peut pas dépasser 5 000 caractères.");return render(request,"posts/create.html",{"form":form})
        post=form.save(commit=False);post.author=request.user;post.save()
        tags={x.lower() for x in re.findall(r"(?<!\w)#([\w\u0080-\uFFFF]{1,80})",post.text)}
        banned=(PlatformSetting.objects.filter(key="platform").values_list("value",flat=True).first() or {}).get("banned_hashtags",[])
        tags -= set(banned)
        for tag in tags:
            hashtag,_=Hashtag.objects.get_or_create(name=tag)
            if not hashtag.is_blocked:post.hashtags.add(hashtag)
        usernames={x.lower() for x in re.findall(r"(?<![\w])@([A-Za-z0-9_.]{3,150})",post.text)}
        mentioned=User.objects.filter(username__in=usernames,is_active=True)
        post.mentions.add(*mentioned)
        for person in mentioned:notify(person,request.user,Notification.Kind.MENTION,f"@{request.user.username} vous a mentionné(e) dans une publication.",f"/posts/{post.pk}/")
        for position,image in enumerate(request.FILES.getlist("images")):
            media=PostMedia(post=post,alt_text=image.name[:180],position=position);media.image.save(image.name,clean_image(image),save=True)
        messages.success(request,"Publication partagée.");return redirect("core:home")
    return render(request,"posts/create.html",{"form":form})

def detail(request,post_id):
    post=get_object_or_404(Post.objects.select_related("author").prefetch_related("media","likes","hashtags"),pk=post_id,is_hidden=False)
    if not can_view(request.user,post):return render(request,"core/not_found.html",status=404)
    form=CommentForm()
    if request.method=="POST" and request.user.is_authenticated:
        form=CommentForm(request.POST)
        if form.is_valid():
            comment=form.save(commit=False);comment.post=post;comment.author=request.user
            parent_id=request.POST.get("parent_id")
            if parent_id:comment.parent=Comment.objects.filter(pk=parent_id,post=post).first()
            comment.save();notify(post.author,request.user,Notification.Kind.COMMENT,f"@{request.user.username} a commenté votre publication.",f"/posts/{post.pk}/")
            return redirect("posts:detail",post_id=post.pk)
    return render(request,"posts/detail.html",{"post":post,"form":form})

def can_view(user,post):
    if user.is_authenticated and (Block.objects.filter(source=post.author,target=user).exists() or Block.objects.filter(source=user,target=post.author).exists()):return False
    if post.author==user:return True
    if post.audience==Post.Audience.PRIVATE:return False
    if post.author.is_private and (not user.is_authenticated or not Follow.objects.filter(follower=user,following=post.author).exists()):return False
    return post.audience==Post.Audience.PUBLIC or (user.is_authenticated and Follow.objects.filter(follower=user,following=post.author).exists())

@login_required
@require_POST
@ratelimit(key="user",rate="120/m",method="POST",block=True)
def like_toggle(request,post_id):
    post=get_object_or_404(Post,pk=post_id,is_hidden=False)
    if not can_view(request.user,post):return redirect("core:home")
    if post.likes.filter(pk=request.user.pk).exists():post.likes.remove(request.user)
    else:
        post.likes.add(request.user);notify(post.author,request.user,Notification.Kind.LIKE,f"@{request.user.username} aime votre publication.",f"/posts/{post.pk}/")
    return redirect(safe_back(request,"/"))

@login_required
@require_POST
def save_toggle(request,post_id):
    post=get_object_or_404(Post,pk=post_id)
    if post.saved_by.filter(pk=request.user.pk).exists():post.saved_by.remove(request.user)
    else:post.saved_by.add(request.user)
    return redirect(safe_back(request,"/"))

@login_required
@require_POST
def share(request,post_id):
    post=get_object_or_404(Post,pk=post_id,is_hidden=False)
    if can_view(request.user,post):post.shares_count+=1;post.save(update_fields=["shares_count"]);messages.success(request,"Lien de publication prêt à être partagé.")
    return redirect(safe_back(request,"/"))

@login_required
@require_POST
def delete(request,post_id):
    post=get_object_or_404(Post,pk=post_id)
    if post.author_id==request.user.pk or request.user.is_superuser:post.delete();messages.success(request,"Publication supprimée.")
    return redirect("core:home")

@login_required
@require_POST
def report(request,post_id):
    post=get_object_or_404(Post,pk=post_id,is_hidden=False)
    Report.objects.get_or_create(reporter=request.user,content_type=ContentType.objects.get_for_model(post),object_id=post.pk,defaults={"reason":request.POST.get("reason","Autre")[:80],"details":request.POST.get("details","")[:1200]})
    messages.info(request,"Merci. Votre signalement a été transmis à l’équipe de modération.")
    return redirect(safe_back(request,"/"))


@login_required
def edit(request,post_id):
    post=get_object_or_404(Post,pk=post_id,author=request.user)
    form=PostForm(request.POST or None,request.FILES or None,instance=post)
    if request.method=="POST" and form.is_valid():
        if post.media.count()+len(request.FILES.getlist("images"))>8:
            messages.error(request,"Une publication peut contenir jusqu’à 8 images au total.");return render(request,"posts/create.html",{"form":form,"editing":True,"post":post})
        for upload in request.FILES.getlist("images"):
            try:validate_image(upload)
            except Exception:
                messages.error(request,"Image invalide ou trop volumineuse.");return render(request,"posts/create.html",{"form":form,"editing":True,"post":post})
        if len(form.cleaned_data.get("text", ""))>5000:
            messages.error(request,"Le texte ne peut pas dépasser 5 000 caractères.");return render(request,"posts/create.html",{"form":form,"editing":True,"post":post})
        form.save();post.hashtags.clear()
        tags={x.lower() for x in re.findall(r"(?<!\w)#([\w\u0080-\uFFFF]{1,80})",post.text)}
        for tag in tags:
            hashtag,_=Hashtag.objects.get_or_create(name=tag)
            if not hashtag.is_blocked:post.hashtags.add(hashtag)
        for position,image in enumerate(request.FILES.getlist("images"),start=post.media.count()):
            media=PostMedia(post=post,alt_text=image.name[:180],position=position);media.image.save(image.name,clean_image(image),save=True)
        messages.success(request,"Publication mise à jour.");return redirect("posts:detail",post_id=post.pk)
    return render(request,"posts/create.html",{"form":form,"editing":True,"post":post})

@login_required
@require_POST
def pin_toggle(request,post_id):
    post=get_object_or_404(Post,pk=post_id,author=request.user)
    if not post.is_pinned:
        Post.objects.filter(author=request.user,is_pinned=True).update(is_pinned=False)
    post.is_pinned=not post.is_pinned;post.save(update_fields=["is_pinned"]);return redirect(safe_back(request,reverse("profiles:detail",kwargs={"username":request.user.username})))
