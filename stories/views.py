from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit
from django.core.exceptions import ValidationError
from accounts.validators import validate_image
from core.utils import clean_image
from social.models import Follow,CloseFriend,Block
from .models import Story,StoryView
from messaging.models import Conversation,ConversationMember,Message
from notifications.services import notify
from notifications.models import Notification

def can_view_story(user, story):
    """Apply consistent audience and block rules to story pages and replies."""
    if story.is_hidden or story.is_expired:
        return False
    if not user.is_authenticated:
        return story.audience == Story.Audience.PUBLIC and not story.author.is_private
    if Block.objects.filter(source=story.author, target=user).exists() or Block.objects.filter(source=user, target=story.author).exists():
        return False
    if story.author_id == user.pk:
        return True
    follows = Follow.objects.filter(follower=user, following=story.author).exists()
    if story.author.is_private and not follows:
        return False
    if story.audience == Story.Audience.PUBLIC:
        return True
    if story.audience == Story.Audience.FOLLOWERS:
        return follows
    return story.audience == Story.Audience.CLOSE and CloseFriend.objects.filter(source=story.author, target=user).exists()

@login_required
@ratelimit(key="user",rate="10/h",method="POST",block=True)
def create(request):
    if request.method=="POST":
        image=request.FILES.get("image");caption=request.POST.get("caption","").strip()[:240];audience=request.POST.get("audience",Story.Audience.FOLLOWERS)
        if not image:messages.error(request,"Choisissez une image pour votre story.")
        elif audience not in Story.Audience.values:messages.error(request,"Choisissez une audience valide.")
        else:
            try:
                validate_image(image);story=Story(author=request.user,caption=caption,audience=audience);story.image.save(image.name,clean_image(image),save=True)
                return redirect("stories:view",story_id=story.pk)
            except ValidationError as exc:messages.error(request," ".join(exc.messages))
    return render(request,"stories/create.html")

def view_story(request,story_id):
    story=get_object_or_404(Story.objects.select_related("author"),pk=story_id,is_hidden=False,expires_at__gt=timezone.now())
    if not can_view_story(request.user,story):return render(request,"core/not_found.html",status=404)
    if request.user.is_authenticated:
        StoryView.objects.get_or_create(story=story,viewer=request.user)
    next_story=Story.objects.filter(author=story.author,created_at__gt=story.created_at,expires_at__gt=timezone.now()).order_by("created_at").first()
    prev_story=Story.objects.filter(author=story.author,created_at__lt=story.created_at,expires_at__gt=timezone.now()).order_by("-created_at").first()
    viewers=story.views.select_related("viewer").order_by("-viewed_at") if story.author_id==request.user.pk else []
    return render(request,"stories/view.html",{"story":story,"next_story":next_story,"prev_story":prev_story,"view_count":story.views.count(),"viewers":viewers})

@login_required
@require_POST
def reply(request,story_id):
    story=get_object_or_404(Story.objects.select_related("author"),pk=story_id,expires_at__gt=timezone.now(),is_hidden=False)
    if not can_view_story(request.user,story) or story.author_id == request.user.pk:
        return render(request,"core/not_found.html",status=404)
    text=request.POST.get("text","").strip()
    if not text:return redirect("stories:view",story_id=story.pk)
    conversation=Conversation.objects.filter(memberships__user=request.user).filter(memberships__user=story.author).first()
    if not conversation:
        conversation=Conversation.objects.create();ConversationMember.objects.bulk_create([ConversationMember(conversation=conversation,user=request.user),ConversationMember(conversation=conversation,user=story.author)])
    Message.objects.create(conversation=conversation,sender=request.user,text=f"Réponse à la story : {text}"[:5000])
    conversation.save(update_fields=["updated_at"])
    notify(story.author,request.user,Notification.Kind.MESSAGE,f"@{request.user.username} a répondu à votre story.",f"/messages/{conversation.pk}/")
    messages.success(request,"Votre réponse a été envoyée en message privé.")
    return redirect("stories:view",story_id=story.pk)
