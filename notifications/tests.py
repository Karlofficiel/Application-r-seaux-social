from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase

from accounts.models import User
from .routing import websocket_urlpatterns


class NotificationSocketTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="notifyuser", email="notify@example.com", password="Strong-Pass-24!", is_active=True)

    def test_connected_user_receives_realtime_notification(self):
        async_to_sync(self._receive_notification)()

    async def _receive_notification(self):
        communicator = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/notifications/")
        communicator.scope["user"] = self.user
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        await get_channel_layer().group_send(
            f"notifications_{self.user.pk}",
            {"type": "notification.event", "payload": {"text": "Nouvelle activité"}},
        )
        event = await communicator.receive_json_from(timeout=2)
        self.assertEqual(event["text"], "Nouvelle activité")
        await communicator.disconnect()
