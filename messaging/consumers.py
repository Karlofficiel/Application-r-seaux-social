import json
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from .models import ConversationMember,Message
from social.models import Block

class ConversationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.conversation_id=self.scope["url_route"]["kwargs"]["conversation_id"]
        user=self.scope.get("user")
        if not user or user.is_anonymous or not await self.is_member(user.pk):
            await self.close(code=4403);return
        self.group=f"conversation_{self.conversation_id}"
        await self.channel_layer.group_add(self.group,self.channel_name)
        await self.accept()
    async def disconnect(self,code):
        if hasattr(self,"group"):await self.channel_layer.group_discard(self.group,self.channel_name)
    async def receive_json(self,content,**kwargs):
        if content.get("type")=="typing":
            await self.channel_layer.group_send(self.group,{"type":"chat.typing","sender":self.scope["user"].username})
            return
        text=str(content.get("text","")).strip()
        if not text or len(text)>5000:return
        user=self.scope["user"]
        message=await self.save_message(user.pk,text)
        await self.channel_layer.group_send(self.group,{"type":"chat.message","payload":message})
    async def chat_message(self,event):await self.send_json(event["payload"])
    async def chat_typing(self,event):
        if event.get("sender")!=self.scope["user"].username:await self.send_json({"type":"typing","sender":event.get("sender")})
    @database_sync_to_async
    def is_member(self,user_id):
        member_ids=list(ConversationMember.objects.filter(conversation_id=self.conversation_id).values_list("user_id",flat=True))
        if user_id not in member_ids:return False
        return not Block.objects.filter(source_id__in=member_ids,target_id__in=member_ids).exists()
    @database_sync_to_async
    def save_message(self,user_id,text):
        from django.contrib.auth import get_user_model
        sender=get_user_model().objects.get(pk=user_id)
        message=Message.objects.create(conversation_id=self.conversation_id,sender=sender,text=text)
        from .models import Conversation
        Conversation.objects.filter(pk=self.conversation_id).update(updated_at=message.created_at)
        return {"id":message.pk,"text":message.text,"sender":sender.username,"created_at":message.created_at.isoformat(),"image":""}
