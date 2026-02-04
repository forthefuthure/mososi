from channels.generic.websocket import AsyncWebsocketConsumer
import json

online_users = set()

class PresenceConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.username = self.scope["user"].username
        if self.scope["user"].is_authenticated:
            # Join the global presence group
            await self.channel_layer.group_add("presence_group", self.channel_name)
            
            # Add to memory and accept
            online_users.add(self.username)
            await self.accept()
            
            # 1. Send list of currently online users to THIS user
            await self.send(text_data=json.dumps({
                "type": "current_online_list",
                "users": list(online_users)
            }))

            # 2. Notify OTHERS that this user is online
            await self.channel_layer.group_send(
                "presence_group",
                {
                    "type": "user_status",
                    "username": self.username,
                    "status": "online",
                }
            )
        else:
            await self.close()

    async def disconnect(self, close_code):
        if hasattr(self, 'username') and self.username in online_users:
            online_users.remove(self.username)
            
            # Notify group
            await self.channel_layer.group_send(
                "presence_group",
                {
                    "type": "user_status",
                    "username": self.username,
                    "status": "offline",
                }
            )
            
            await self.channel_layer.group_discard("presence_group", self.channel_name)

    async def user_status(self, event):
        """Broadcast handler for single user status change."""
        await self.send(text_data=json.dumps({
            "type": "user_status",
            "username": event["username"],
            "status": event["status"],
        }))
