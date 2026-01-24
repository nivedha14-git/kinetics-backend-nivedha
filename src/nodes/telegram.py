"""
Telegram nodes.

Implements:
- TelegramTriggerNode: Parses Telegram webhook payload
- TelegramSendNode: Sends messages via Telegram API
"""
import httpx
from typing import Any

from src.nodes.base import BaseNode, NodeExecutionError
from src.services.credentials import credentials


class TelegramTriggerNode(BaseNode):
    """
    Trigger node for Telegram messages.
    
    Type: trigger.telegram.message
    
    Responsibilities:
    - Parse Telegram webhook payload
    - Normalize to standard output format
    
    Output:
    {
        "chat_id": 123456,
        "text": "Hello",
        "user": {"id": 111, "username": "john"}
    }
    """

    async def execute(
        self,
        input_data: dict[str, Any],
        config: dict[str, Any],
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Parse Telegram webhook payload into normalized format.
        
        The input_data is the raw Telegram update object.
        """
        # Extract message from update
        message = input_data.get("message", {})
        
        if not message:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type="trigger.telegram.message",
                message="No message in Telegram update"
            )

        # Extract chat info
        chat = message.get("chat", {})
        chat_id = chat.get("id")
        
        if not chat_id:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type="trigger.telegram.message",
                message="No chat_id in Telegram message"
            )

        # Extract user info
        from_user = message.get("from", {})
        
        # Extract text
        text = message.get("text", "")

        return {
            "chat_id": chat_id,
            "text": text,
            "user": {
                "id": from_user.get("id"),
                "username": from_user.get("username"),
                "first_name": from_user.get("first_name"),
            },
            "message_id": message.get("message_id"),
            "date": message.get("date"),
        }


class TelegramSendNode(BaseNode):
    """
    Action node to send Telegram messages.
    
    Type: telegram.send_message
    
    Config:
    {
        "text": "Hello from automation"
    }
    
    Responsibilities:
    - Load Telegram bot token from credentials
    - Call Telegram sendMessage API
    - Return API response
    """

    TELEGRAM_API_BASE = "https://api.telegram.org"
    TIMEOUT_SECONDS = 10

    async def execute(
        self,
        input_data: dict[str, Any],
        config: dict[str, Any],
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Send a message via Telegram Bot API.
        
        Reads chat_id from input_data, text from config.
        Supports template substitution: {{input.text}}
        """
        # Get chat_id from input (previous node)
        chat_id = input_data.get("chat_id")
        if not chat_id:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type="telegram.send_message",
                message="No chat_id in input data"
            )

        # Get message text from config
        text_template = config.get("text", "")
        
        # Simple template substitution
        text = self._render_template(text_template, input_data)

        if not text:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type="telegram.send_message",
                message="No text to send"
            )

        # Get bot token
        bot_token = context.get("bot_token") or credentials.get_telegram_token()
        if not bot_token:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type="telegram.send_message",
                message="No Telegram bot token available"
            )

        # Call Telegram API
        url = f"{self.TELEGRAM_API_BASE}/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": text,
        }

        async with httpx.AsyncClient(timeout=self.TIMEOUT_SECONDS) as client:
            try:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                result = response.json()

                if not result.get("ok"):
                    raise NodeExecutionError(
                        node_id=context.get("node_id", "unknown"),
                        node_type="telegram.send_message",
                        message=f"Telegram API error: {result.get('description', 'Unknown error')}"
                    )

                return {
                    "success": True,
                    "message_id": result.get("result", {}).get("message_id"),
                    "chat_id": chat_id,
                }

            except httpx.HTTPStatusError as e:
                raise NodeExecutionError(
                    node_id=context.get("node_id", "unknown"),
                    node_type="telegram.send_message",
                    message=f"HTTP error: {e.response.status_code}"
                )
            except httpx.RequestError as e:
                raise NodeExecutionError(
                    node_id=context.get("node_id", "unknown"),
                    node_type="telegram.send_message",
                    message=f"Request failed: {str(e)}"
                )

    def _render_template(self, template: str, data: dict[str, Any]) -> str:
        """
        Simple template rendering.
        
        Replaces {{input.key}} with data[key].
        """
        import re
        
        def replacer(match: re.Match) -> str:
            path = match.group(1)
            # Handle input.key pattern
            if path.startswith("input."):
                key = path[6:]  # Remove "input." prefix
                return str(data.get(key, ""))
            return match.group(0)

        return re.sub(r"\{\{(\w+\.\w+)\}\}", replacer, template)
