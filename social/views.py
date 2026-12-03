from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from .models import Follow, FollowRequest, Block, Mute, CloseFriend
from accounts.models import User
from notifications.services import notify
from notifications.models import Notification
from moderation.models import AuditLog

@login_required
@require_POST
def follow_toggle(request, username):
    target = get_object_or_404(User, username=username, is_active=True)
    if target == request.user or Block.objects.filter(source=target,target=request.user).exists() or Block.objects.filter(source=request.user,target=target).exists():
        messages.error(request, "Cette action n’est pas disponible."); return redirect("profiles:detail", username=username)
    if Follow.objects.filter(follower=request.user,following=target).exists():
        Follow.objects.filter(follower=request.user,following=target).delete()
        messages.info(request, "Vous ne suivez plus ce compte.")
    elif target.is_private:
        pending,created=FollowRequest.objects.get_or_create(requester=request.user,target=target)
        if created:
            notify(target,request.user,Notification.Kind.FOLLOW_REQUEST,f"@{request.user.username} demande à vous suivre.",f"/u/{request.user.username}/")
            messages.success(request, "Demande d’abonnement envoyée.")
        else:
            pending.delete()
            messages.info(request, "Demande d’abonnement annulée.")
    else:
        FollowRequest.objects.filter(requester=request.user,target=target).delete()
        Follow.objects.get_or_create(follower=request.user,following=target)
        notify(target,request.user,Notification.Kind.FOLLOW,f"@{request.user.username} vous suit.",f"/u/{request.user.username}/")
        messages.success(request, "Vous suivez maintenant ce compte.")
    return redirect("profiles:detail", username=username)

@login_required
@require_POST
def follow_request_action(request, request_id, action):
    follow_request = get_object_or_404(FollowRequest,pk=request_id,target=request.user)
    if action == "accept":
        if Block.objects.filter(source=follow_request.requester,target=request.user).exists() or Block.objects.filter(source=request.user,target=follow_request.requester).exists():
            messages.info(request,"Cette demande ne peut plus être acceptée.")
        else:
            Follow.objects.get_or_create(follower=follow_request.requester,following=request.user)
            messages.success(request,"Demande acceptée.")
    else: messages.info(request,"Demande refusée.")
    follow_request.delete()
    return redirect("profiles:requests")

@login_required
@require_POST
@require_POST
def relation_toggle(request, username, relation):
    target=get_object_or_404(User,username=username)
    model={"block":Block,"mute":Mute,"close":CloseFriend}.get(relation)
    if model is None or target==request.user:return redirect("profiles:detail",username=username)
    row,created=model.objects.get_or_create(source=request.user,target=target)
    if not created:row.delete()
    if relation=="block" and created:
        Follow.objects.filter(follower=request.user,following=target).delete();Follow.objects.filter(follower=target,following=request.user).delete()
        FollowRequest.objects.filter(requester=request.user,target=target).delete();FollowRequest.objects.filter(requester=target,target=request.user).delete()
    return redirect("profiles:detail",username=username)
