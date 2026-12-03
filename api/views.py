from django.shortcuts import get_object_or_404
from django.contrib.contenttypes.models import ContentType
from rest_framework.decorators import api_view,permission_classes,throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from posts.models import Post,Comment
from posts.forms import CommentForm
from posts.views import can_view
from social.models import Follow,FollowRequest,Block
from accounts.models import User
from notifications.services import notify
from notifications.models import Notification

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def toggle_like(request,post_id):
    post=get_object_or_404(Post,pk=post_id,is_hidden=False)
    if not can_view(request.user,post):return Response({"detail":"Publication indisponible."},status=status.HTTP_404_NOT_FOUND)
    liked=post.likes.filter(pk=request.user.pk).exists()
    if liked:post.likes.remove(request.user)
    else:
        post.likes.add(request.user);notify(post.author,request.user,Notification.Kind.LIKE,f"@{request.user.username} aime votre publication.",f"/posts/{post.pk}/")
    return Response({"liked":not liked,"count":post.likes.count()})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def add_comment(request,post_id):
    post=get_object_or_404(Post,pk=post_id,is_hidden=False)
    if not can_view(request.user,post):return Response({"detail":"Publication indisponible."},status=404)
    text=str(request.data.get("text"," ")).strip()
    if not text or len(text)>2000:return Response({"detail":"Le commentaire doit contenir entre 1 et 2 000 caractères."},status=400)
    parent=None
    if request.data.get("parent_id"):
        parent=Comment.objects.filter(pk=request.data["parent_id"],post=post).first()
        if parent is None:return Response({"detail":"Commentaire parent introuvable."},status=404)
    comment=Comment.objects.create(post=post,author=request.user,parent=parent,text=text)
    notify(post.author,request.user,Notification.Kind.COMMENT,f"@{request.user.username} a commenté votre publication.",f"/posts/{post.pk}/")
    return Response({"id":comment.pk,"text":comment.text,"author":request.user.username,"created_at":comment.created_at.isoformat()},status=201)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def follow(request,username):
    target=get_object_or_404(User,username=username,is_active=True)
    if target==request.user or Block.objects.filter(source=target,target=request.user).exists() or Block.objects.filter(source=request.user,target=target).exists():return Response({"detail":"Action indisponible."},status=400)
    if Follow.objects.filter(follower=request.user,following=target).exists():Follow.objects.filter(follower=request.user,following=target).delete();return Response({"following":False})
    if target.is_private:
        pending,created=FollowRequest.objects.get_or_create(requester=request.user,target=target)
        if not created:
            pending.delete()
            return Response({"requested":False})
        notify(target,request.user,Notification.Kind.FOLLOW_REQUEST,f"@{request.user.username} demande à vous suivre.",f"/u/{request.user.username}/")
        return Response({"requested":True},status=202)
    FollowRequest.objects.filter(requester=request.user,target=target).delete()
    Follow.objects.get_or_create(follower=request.user,following=target)
    notify(target,request.user,Notification.Kind.FOLLOW,f"@{request.user.username} vous suit.",f"/u/{request.user.username}/")
    return Response({"following":True},status=201)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def toggle_comment_like(request,comment_id):
    comment=get_object_or_404(Comment.objects.select_related("post"),pk=comment_id,is_hidden=False)
    if not can_view(request.user,comment.post):return Response({"detail":"Commentaire indisponible."},status=404)
    liked=comment.likes.filter(pk=request.user.pk).exists()
    if liked:comment.likes.remove(request.user)
    else:comment.likes.add(request.user)
    return Response({"liked":not liked,"count":comment.likes.count()})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def toggle_hashtag_follow(request,hashtag_id):
    from posts.models import Hashtag
    tag=get_object_or_404(Hashtag,pk=hashtag_id,is_blocked=False)
    following=tag.followers.filter(pk=request.user.pk).exists()
    if following:tag.followers.remove(request.user)
    else:tag.followers.add(request.user)
    return Response({"following":not following,"count":tag.followers.count()})
