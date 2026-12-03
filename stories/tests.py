from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from accounts.models import User
from social.models import CloseFriend, Follow
from messaging.models import Message
from .models import Story
from .tasks import delete_expired_stories

class StoryExpiryTests(TestCase):
    def test_expired_story_is_not_accessible(self):
        user=User.objects.create_user(username="storyuser",email="story@example.com",password="Strong-Pass-24!",is_active=True)
        story=Story.objects.create(author=user,image="stories/test.jpg",expires_at=timezone.now()-timedelta(seconds=1))
        self.client.force_login(user)
        self.assertEqual(self.client.get(f"/stories/{story.pk}/").status_code,404)

    def setUp(self):
        self.author=User.objects.create_user(username="storyauthor",email="author@example.com",password="Strong-Pass-24!",is_active=True)
        self.viewer=User.objects.create_user(username="storyviewer",email="viewer@example.com",password="Strong-Pass-24!",is_active=True)
        self.story=Story.objects.create(author=self.author,image="stories/test.jpg",audience=Story.Audience.FOLLOWERS)

    def test_followers_only_story_is_hidden_until_followed(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get(f"/stories/{self.story.pk}/").status_code,404)
        Follow.objects.create(follower=self.viewer,following=self.author)
        self.assertEqual(self.client.get(f"/stories/{self.story.pk}/").status_code,200)

    def test_story_reply_checks_story_audience(self):
        self.client.force_login(self.viewer)
        response=self.client.post(f"/stories/{self.story.pk}/repondre/",{"text":"Bonjour"})
        self.assertEqual(response.status_code,404)
        self.assertEqual(Message.objects.count(),0)

    def test_followed_viewer_can_reply_to_story_in_private_message(self):
        Follow.objects.create(follower=self.viewer,following=self.author)
        self.client.force_login(self.viewer)
        response=self.client.post(f"/stories/{self.story.pk}/repondre/",{"text":"Bonjour"})
        self.assertEqual(response.status_code,302)
        self.assertEqual(Message.objects.get().text,"Réponse à la story : Bonjour")

    def test_close_friends_story_is_only_visible_to_close_friends(self):
        self.story.audience=Story.Audience.CLOSE
        self.story.save(update_fields=["audience"])
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get(f"/stories/{self.story.pk}/").status_code,404)
        CloseFriend.objects.create(source=self.author,target=self.viewer)
        self.assertEqual(self.client.get(f"/stories/{self.story.pk}/").status_code,200)

    def test_expiration_task_deletes_only_expired_stories(self):
        self.story.expires_at=timezone.now()-timedelta(seconds=1)
        self.story.save(update_fields=["expires_at"])
        live=Story.objects.create(author=self.author,image="stories/live.jpg")
        self.assertEqual(delete_expired_stories(),1)
        self.assertFalse(Story.objects.filter(pk=self.story.pk).exists())
        self.assertTrue(Story.objects.filter(pk=live.pk).exists())
