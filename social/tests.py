from django.test import TestCase
from django.urls import reverse
from accounts.models import User
from .models import Block,Follow,FollowRequest

class FollowFlowTests(TestCase):
    def setUp(self):
        self.alice=User.objects.create_user(username="alice",email="alice@example.com",password="Strong-Pass-24!",is_active=True)
        self.bob=User.objects.create_user(username="bob",email="bob@example.com",password="Strong-Pass-24!",is_active=True)
        self.client.force_login(self.alice)
    def test_public_account_follow_creates_relation(self):
        response=self.client.post(reverse("social:follow",args=["bob"]))
        self.assertEqual(response.status_code,302)
        self.assertTrue(Follow.objects.filter(follower=self.alice,following=self.bob).exists())
    def test_private_account_creates_request_not_follow(self):
        self.bob.is_private=True;self.bob.save(update_fields=["is_private"])
        self.client.post(reverse("social:follow",args=["bob"]))
        self.assertTrue(FollowRequest.objects.filter(requester=self.alice,target=self.bob).exists())
        self.assertFalse(Follow.objects.filter(follower=self.alice,following=self.bob).exists())

    def test_second_click_cancels_private_follow_request(self):
        self.bob.is_private=True;self.bob.save(update_fields=["is_private"])
        url=reverse("social:follow",args=["bob"])
        self.client.post(url)
        self.client.post(url)
        self.assertFalse(FollowRequest.objects.filter(requester=self.alice,target=self.bob).exists())

    def test_blocking_clears_pending_follow_request(self):
        FollowRequest.objects.create(requester=self.alice,target=self.bob)
        self.client.post(reverse("social:relation",args=["bob","block"]))
        self.assertFalse(FollowRequest.objects.filter(requester=self.alice,target=self.bob).exists())
        self.assertTrue(Block.objects.filter(source=self.alice,target=self.bob).exists())

    def test_accepting_request_after_block_does_not_create_follow(self):
        request=FollowRequest.objects.create(requester=self.alice,target=self.bob)
        Block.objects.create(source=self.alice,target=self.bob)
        self.client.force_login(self.bob)
        self.client.post(reverse("social:request_action",args=[request.pk,"accept"]))
        self.assertFalse(Follow.objects.filter(follower=self.alice,following=self.bob).exists())
        self.assertFalse(FollowRequest.objects.filter(pk=request.pk).exists())
