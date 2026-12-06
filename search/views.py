from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from accounts.models import User
from posts.models import Post,Hashtag
from social.models import Block,Follow
from django.utils import timezone
from django.contrib import messages
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from django.db import connection
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank
from django.db.models import Count
from django_ratelimit.decorators import ratelimit
from datetime import date, timedelta

@ratelimit(key="user",rate="60/m",method="GET",block=True)
def advanced(request):
    query=request.GET.get("q","").strip()[:120];tab=request.GET.get("tab","members");author=request.GET.get("author","").strip()[:80];period=request.GET.get("period","")
    keyword=request.GET.get("keyword","").strip().lstrip("#").lower()[:80]
    users=User.objects.none();posts=Post.objects.none();hashtags=Hashtag.objects.none()
    if query:
        excluded=[]
        if request.user.is_authenticated:
            excluded=list(Block.objects.filter(source=request.user).values_list("target_id",flat=True))+list(Block.objects.filter(target=request.user).values_list("source_id",flat=True))
        users=User.objects.filter(Q(username__icontains=query)|Q(first_name__icontains=query)|Q(bio__icontains=query),is_active=True).exclude(pk=request.user.pk if request.user.is_authenticated else None).exclude(pk__in=excluded)[:20]
        post_query=Post.objects.filter(is_hidden=False,audience=Post.Audience.PUBLIC,author__is_private=False).exclude(author_id__in=excluded).select_related("author")
        if author:post_query=post_query.filter(author__username__icontains=author)
        if keyword:post_query=post_query.filter(hashtags__name=keyword)
        if period=="day":post_query=post_query.filter(created_at__date=timezone.localdate())
        elif period=="week":post_query=post_query.filter(created_at__date__gte=timezone.localdate()-timedelta(days=7))
        elif period=="month":post_query=post_query.filter(created_at__date__gte=timezone.localdate()-timedelta(days=30))
        if connection.vendor=="postgresql":
            search_query=SearchQuery(query,search_type="websearch")
            posts=post_query.annotate(rank=SearchRank(SearchVector("text","author__username"),search_query)).filter(rank__gt=0).order_by("-rank","-created_at")[:20]
        else:posts=post_query.filter(Q(text__icontains=query)|Q(hashtags__name__icontains=query)).distinct()[:20]
        tag=query.lstrip("#").lower()
        hashtags=Hashtag.objects.filter(name__icontains=tag,is_blocked=False).annotate(total_posts=Count("posts"))[:20]
    keywords=Hashtag.objects.filter(is_blocked=False).annotate(total_posts=Count("posts")).filter(total_posts__gt=0).order_by("-total_posts","name")[:30]
    if request.user.is_authenticated:
        following_ids=Follow.objects.filter(follower=request.user).values_list("following_id",flat=True)
        followed_tag_ids=request.user.followed_hashtags.values_list("id",flat=True)
    else:
        following_ids=[];followed_tag_ids=[]
    return render(request,"search/advanced.html",{"query":query,"tab":tab,"users":users,"posts":posts,"hashtags":hashtags,"author":author,"period":period,"keyword":keyword,"keywords":keywords,"following_ids":following_ids,"followed_tag_ids":followed_tag_ids})

@login_required
@require_POST
def toggle_hashtag(request,hashtag_id):
    tag=Hashtag.objects.filter(pk=hashtag_id,is_blocked=False).first()
    if tag:
        if tag.followers.filter(pk=request.user.pk).exists():tag.followers.remove(request.user);messages.info(request,f"Vous ne suivez plus #{tag.name}.")
        else:tag.followers.add(request.user);messages.success(request,f"Vous suivez maintenant #{tag.name}.")
    from urllib.parse import urlencode
    return redirect("/recherche/?"+urlencode({"q":request.POST.get("q",""),"tab":"hashtags"}))
