from channels.generic.websocket import AsyncJsonWebsocketConsumer
class NotificationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user=self.scope.get("user")
        if not user or user.is_anonymous:await self.close(code=4403);return
        self.group=f"notifications_{user.pk}";await self.channel_layer.group_add(self.group,self.channel_name);await self.accept()
    async def disconnect(self,code):
        if hasattr(self,"group"):await self.channel_layer.group_discard(self.group,self.channel_name)
    async def notification_event(self,event):await self.send_json(event["payload"])
