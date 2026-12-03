from django.test import TestCase
from django.urls import reverse
from django.contrib.contenttypes.models import ContentType

from accounts.models import User
from messaging.models import Conversation, ConversationMember
from moderation.models import Report
from notifications.models import Notification
from posts.models import Post
from stories.models import Story
from stories.models import StoryView


class MainPageSmokeTests(TestCase):
    """Render the main user and administrator pages with representative data."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="smokeuser", email="smoke@example.com", password="Strong-Pass-24!",
            is_active=True,
        )
        self.other = User.objects.create_user(
            username="smokeother", email="other@example.com", password="Strong-Pass-24!",
            is_active=True,
        )
        self.admin = User.objects.create_superuser(
            username="smokeadmin", email="admin@example.com", password="Strong-Pass-24!",
        )
        self.post = Post.objects.create(author=self.other, text="A public smoke test post")
        self.story = Story.objects.create(author=self.other, image="stories/test.jpg", audience=Story.Audience.PUBLIC)
        self.conversation = Conversation.objects.create()
        ConversationMember.objects.create(conversation=self.conversation, user=self.user)
        ConversationMember.objects.create(conversation=self.conversation, user=self.other)
        Notification.objects.create(recipient=self.user, actor=self.other, kind=Notification.Kind.FOLLOW, text="Nouveau suivi")
        Report.objects.create(reporter=self.user, content_type=ContentType.objects.get_for_model(self.post), object_id=self.post.pk, reason="Test")

    def test_primary_member_pages_render(self):
        self.client.force_login(self.user)
        urls = [
            reverse("core:home"),
            reverse("profiles:detail", args=[self.other.username]),
            reverse("profiles:detail", args=[self.other.username]) + "?tab=tagged",
            reverse("profiles:edit"),
            reverse("profiles:requests"),
            reverse("profiles:connections", args=[self.other.username, "followers"]),
            reverse("profiles:saved"),
            reverse("posts:create"),
            reverse("posts:detail", args=[self.post.pk]),
            reverse("stories:create"),
            reverse("stories:view", args=[self.story.pk]),
            reverse("search:advanced"),
            reverse("messaging:inbox"),
            reverse("messaging:conversation", args=[self.conversation.pk]),
            reverse("notifications:inbox"),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_primary_administrator_pages_render(self):
        self.client.force_login(self.admin)
        urls = [
            reverse("dashboard_admin:index"),
            reverse("dashboard_admin:users"),
            reverse("dashboard_admin:reports"),
            reverse("dashboard_admin:audit"),
            reverse("dashboard_admin:announcement"),
            reverse("dashboard_admin:settings"),
            reverse("dashboard_admin:hashtags"),
            reverse("dashboard_admin:blocked_ips"),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)


class GuestBrowsingTests(TestCase):
    def setUp(self):
        self.author=User.objects.create_user(username="publicauthor",email="public@example.com",password="Strong-Pass-24!",is_active=True)
        self.public_post=Post.objects.create(author=self.author,text="Visible sans compte")
        self.private_post=Post.objects.create(author=self.author,text="Contenu privé",audience=Post.Audience.PRIVATE)
        self.public_story=Story.objects.create(author=self.author,image="stories/public.jpg",audience=Story.Audience.PUBLIC)

    def test_visitor_can_open_feed_and_read_public_content(self):
        response=self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code,200)
        self.assertContains(response,"Visible sans compte")
        self.assertNotContains(response,"Contenu privé")
        self.assertContains(response,reverse("accounts:signup"))

    def test_visitor_can_view_public_post_but_not_private_post(self):
        self.assertEqual(self.client.get(reverse("posts:detail",args=[self.public_post.pk])).status_code,200)
        self.assertEqual(self.client.get(reverse("posts:detail",args=[self.private_post.pk])).status_code,404)

    def test_visitor_can_view_public_story_without_being_counted_as_a_member_view(self):
        response=self.client.get(reverse("stories:view",args=[self.public_story.pk]))
        self.assertEqual(response.status_code,200)
        self.assertFalse(StoryView.objects.filter(story=self.public_story).exists())

    def test_guest_can_search_public_members_and_posts(self):
        response=self.client.get(reverse("search:advanced"),{"q":"Visible","tab":"posts"})
        self.assertEqual(response.status_code,200)
        self.assertContains(response,"Visible sans compte")

