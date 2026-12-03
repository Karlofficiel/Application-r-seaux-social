from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from channels.routing import URLRouter
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from accounts.models import User
from notifications.models import Notification
from social.models import Block

from .models import Conversation, ConversationMember, Message
from .routing import websocket_urlpatterns


class MessagingFlowTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            username="messagealice", email="alice@example.com", password="Strong-Pass-24!", is_active=True,
        )
        self.bob = User.objects.create_user(
            username="messagebob", email="bob@example.com", password="Strong-Pass-24!", is_active=True,
        )
        self.conversation = Conversation.objects.create()
        ConversationMember.objects.create(conversation=self.conversation, user=self.alice)
        ConversationMember.objects.create(conversation=self.conversation, user=self.bob)
        self.client.force_login(self.alice)

    def test_sending_message_stores_it_and_notifies_recipient(self):
        response = self.client.post(
            reverse("messaging:send", args=[self.conversation.pk]),
            {"text": "Bonjour Bob"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Message.objects.get().text, "Bonjour Bob")
        self.assertTrue(Notification.objects.filter(recipient=self.bob, kind=Notification.Kind.MESSAGE).exists())

    def test_blocked_participants_cannot_read_or_send_messages(self):
        Block.objects.create(source=self.alice, target=self.bob)
        read_response = self.client.get(reverse("messaging:conversation", args=[self.conversation.pk]))
        send_response = self.client.post(
            reverse("messaging:send", args=[self.conversation.pk]),
            {"text": "Message interdit"},
        )
        self.assertEqual(read_response.status_code, 404)
        self.assertEqual(send_response.status_code, 404)
        self.assertFalse(Message.objects.exists())


class ConversationSocketTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.sender = User.objects.create_user(username="socketuser", email="socket@example.com", password="Strong-Pass-24!", is_active=True)
        self.receiver = User.objects.create_user(username="socketpeer", email="peer@example.com", password="Strong-Pass-24!", is_active=True)
        self.conversation = Conversation.objects.create()
        ConversationMember.objects.create(conversation=self.conversation, user=self.sender)
        ConversationMember.objects.create(conversation=self.conversation, user=self.receiver)

    def test_member_can_connect_and_send_a_realtime_message(self):
        async_to_sync(self._exchange_message)()
        self.assertTrue(Message.objects.filter(conversation=self.conversation, sender=self.sender, text="Message en direct").exists())

    async def _exchange_message(self):
        communicator = WebsocketCommunicator(
            URLRouter(websocket_urlpatterns), f"/ws/conversations/{self.conversation.pk}/",
        )
        communicator.scope["user"] = self.sender
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        await communicator.send_json_to({"text": "Message en direct"})
        event = await communicator.receive_json_from(timeout=2)
        self.assertEqual(event["text"], "Message en direct")
        await communicator.disconnect()

    def test_non_member_is_rejected_by_the_websocket(self):
        outsider = User.objects.create_user(username="socketoutsider", email="outsider@example.com", password="Strong-Pass-24!", is_active=True)
        async_to_sync(self._assert_rejected)(outsider)

    async def _assert_rejected(self, user):
        communicator = WebsocketCommunicator(
            URLRouter(websocket_urlpatterns), f"/ws/conversations/{self.conversation.pk}/",
        )
        communicator.scope["user"] = user
        connected, _ = await communicator.connect()
        self.assertFalse(connected)
