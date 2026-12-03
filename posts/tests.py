from django.test import TestCase
from django.urls import reverse
from accounts.models import User
from social.models import Follow
from .models import Post

class PostPermissionTests(TestCase):
    def setUp(self):
        self.author=User.objects.create_user(username="author",email="a@example.com",password="Strong-Pass-24!",is_active=True)
        self.reader=User.objects.create_user(username="reader",email="r@example.com",password="Strong-Pass-24!",is_active=True)
        self.post=Post.objects.create(author=self.author,text="Public test post")
    def test_private_post_is_not_visible_to_anonymous_user(self):
        self.post.audience=Post.Audience.PRIVATE;self.post.save()
        response=self.client.get(reverse("posts:detail",args=[self.post.pk]))
        self.assertEqual(response.status_code,404)
    def test_like_endpoint_requires_login(self):
        response=self.client.post(reverse("posts:like",args=[self.post.pk]))
        self.assertEqual(response.status_code,302)
    def test_followers_audience_is_visible_to_follower(self):
        self.post.audience=Post.Audience.FOLLOWERS;self.post.save()
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(reverse("posts:detail",args=[self.post.pk])).status_code,404)
        Follow.objects.create(follower=self.reader,following=self.author)
        self.assertEqual(self.client.get(reverse("posts:detail",args=[self.post.pk])).status_code,200)
