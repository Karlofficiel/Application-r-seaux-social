from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404,redirect,render
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit
from django.core.exceptions import ValidationError
from accounts.models import User
from accounts.validators import validate_image
from core.utils import clean_image
from social.models import Block
from .models import Conversation,ConversationMember,Message
from channels.layers import get_channel_layer
from notifications.services import notify
from notifications.models import Notification
from asgiref.sync import async_to_sync

def conversation_available_to(user, conversation):
    others=conversation.memberships.exclude(user=user).values_list("user_id",flat=True)
    return not Block.objects.filter(Q(source=user,target_id__in=others)|Q(target=user,source_id__in=others)).exists()

def user_conversations(user):
    return Conversation.objects.filter(memberships__user=user).prefetch_related("participants","messages").order_by("-updated_at")

@login_required
def inbox(request):
    conversations=user_conversations(request.user)
    return render(request,"messaging/inbox.html",{"conversations":conversations})

@login_required
def with_user(request,username):
    other=get_object_or_404(User,username=username,is_active=True)
    if other==request.user or Block.objects.filter(source=request.user,target=other).exists() or Block.objects.filter(source=other,target=request.user).exists():messages.error(request,"Cette conversation n’est pas disponible.");return redirect("messaging:inbox")
    conversation=Conversation.objects.filter(memberships__user=request.user).filter(memberships__user=other).first()
    if not conversation:
        conversation=Conversation.objects.create();ConversationMember.objects.bulk_create([ConversationMember(conversation=conversation,user=request.user),ConversationMember(conversation=conversation,user=other)])
    return redirect("messaging:conversation",conversation_id=conversation.pk)

@login_required
def conversation(request,conversation_id):
    convo=get_object_or_404(Conversation,pk=conversation_id,memberships__user=request.user)
    if not conversation_available_to(request.user,convo):return render(request,"core/not_found.html",status=404)
    rows=list(convo.messages.select_related("sender").prefetch_related("read_by").order_by("-created_at")[:100]);rows.reverse()
    for message in rows:
        if message.sender_id!=request.user.pk:message.read_by.add(request.user)
    return render(request,"messaging/conversation.html",{"conversation":convo,"messages_list":rows,"conversations":user_conversations(request.user),"other":convo.participants.exclude(pk=request.user.pk).first()})

@login_required
@require_POST
@ratelimit(key="user",rate="60/m",method="POST",block=True)
def send(request,conversation_id):
    convo=get_object_or_404(Conversation,pk=conversation_id,memberships__user=request.user)
    if not conversation_available_to(request.user,convo):return render(request,"core/not_found.html",status=404)
    text=request.POST.get("text","").strip();image=request.FILES.get("image")
    if not text and not image:return redirect("messaging:conversation",conversation_id=convo.pk)
    if image:
        try:validate_image(image)
        except ValidationError as exc:messages.error(request," ".join(exc.messages));return redirect("messaging:conversation",conversation_id=convo.pk)
    msg=Message(conversation=convo,sender=request.user,text=text[:5000])
    if image:msg.image.save(image.name,clean_image(image),save=False)
    msg.save();convo.save(update_fields=["updated_at"])
    recipient=convo.participants.exclude(pk=request.user.pk).first()
    if recipient:notify(recipient,request.user,Notification.Kind.MESSAGE,f"Nouveau message de @{request.user.username}.",f"/messages/{convo.pk}/")
    channel=get_channel_layer()
    async_to_sync(channel.group_send)(f"conversation_{convo.pk}",{"type":"chat.message","payload":{"id":msg.pk,"text":msg.text,"sender":request.user.username,"created_at":msg.created_at.isoformat(),"image":msg.image.url if msg.image else ""}})
    return redirect("messaging:conversation",conversation_id=convo.pk)
