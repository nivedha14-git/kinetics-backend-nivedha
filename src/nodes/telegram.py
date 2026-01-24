"""
Telegram nodes.

Implements:
- TelegramTriggerNode: Parses Telegram webhook payload for various event types
- TelegramSendNode: Sends messages via Telegram API
"""
import httpx
from typing import Any

from src.nodes.base import BaseNode, NodeExecutionError
from src.services.credentials import credentials


class TelegramTriggerNode(BaseNode):
    """
    Trigger node for Telegram events.
    
    Handles all Telegram update types:
    - message
    - callback_query
    - channel_post
    - edited_message
    - edited_channel_post
    - inline_query
    - poll
    - pre_checkout_query
    - shipping_query
    """

    async def execute(
        self,
        input_data: dict[str, Any],
        config: dict[str, Any],
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Parse Telegram webhook payload into normalized format.
        Detects event type and extracts relevant data.
        """
        node_type = context.get("node_type", "trigger.telegram.message")
        
        # Route to appropriate handler based on what's in the update
        if "callback_query" in input_data:
            return self._parse_callback_query(input_data, context)
        elif "channel_post" in input_data:
            return self._parse_message(input_data.get("channel_post", {}), context, is_channel=True)
        elif "edited_message" in input_data:
            return self._parse_message(input_data.get("edited_message", {}), context, is_edited=True)
        elif "edited_channel_post" in input_data:
            return self._parse_message(input_data.get("edited_channel_post", {}), context, is_channel=True, is_edited=True)
        elif "inline_query" in input_data:
            return self._parse_inline_query(input_data, context)
        elif "poll" in input_data:
            return self._parse_poll(input_data, context)
        elif "poll_answer" in input_data:
            return self._parse_poll_answer(input_data, context)
        elif "pre_checkout_query" in input_data:
            return self._parse_pre_checkout(input_data, context)
        elif "shipping_query" in input_data:
            return self._parse_shipping(input_data, context)
        elif "message" in input_data:
            return self._parse_message(input_data.get("message", {}), context)
        else:
            # Pass through raw data if we can't parse it
            return {
                "event_type": "unknown",
                "raw": input_data,
            }

    def _parse_message(self, message: dict, context: dict, is_channel: bool = False, is_edited: bool = False) -> dict:
        """Parse message/channel_post/edited_message events."""
        if not message:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type=context.get("node_type", "trigger.telegram"),
                message="No message data in Telegram update"
            )

        chat = message.get("chat", {})
        chat_id = chat.get("id")
        
        if not chat_id:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type=context.get("node_type", "trigger.telegram"),
                message="No chat_id in Telegram message"
            )

        from_user = message.get("from", {})
        
        event_type = "message"
        if is_channel and is_edited:
            event_type = "edited_channel_post"
        elif is_channel:
            event_type = "channel_post"
        elif is_edited:
            event_type = "edited_message"

        return {
            "event_type": event_type,
            "chat_id": chat_id,
            "chat_type": chat.get("type", "private"),
            "text": message.get("text", ""),
            "user": {
                "id": from_user.get("id"),
                "username": from_user.get("username"),
                "first_name": from_user.get("first_name"),
                "last_name": from_user.get("last_name"),
            },
            "message_id": message.get("message_id"),
            "date": message.get("date"),
            # Additional message fields
            "photo": message.get("photo"),
            "document": message.get("document"),
            "audio": message.get("audio"),
            "video": message.get("video"),
            "reply_to_message": message.get("reply_to_message"),
        }

    def _parse_callback_query(self, input_data: dict, context: dict) -> dict:
        """Parse callback_query events (inline button clicks)."""
        query = input_data.get("callback_query", {})
        message = query.get("message", {})
        from_user = query.get("from", {})
        chat = message.get("chat", {})

        return {
            "event_type": "callback_query",
            "callback_query": {
                "id": query.get("id"),
                "data": query.get("data", ""),
            },
            "chat_id": chat.get("id"),
            "message_id": message.get("message_id"),
            "user": {
                "id": from_user.get("id"),
                "username": from_user.get("username"),
                "first_name": from_user.get("first_name"),
            },
            "inline_message_id": query.get("inline_message_id"),
        }

    def _parse_inline_query(self, input_data: dict, context: dict) -> dict:
        """Parse inline_query events (inline bot queries)."""
        query = input_data.get("inline_query", {})
        from_user = query.get("from", {})

        return {
            "event_type": "inline_query",
            "inline_query": {
                "id": query.get("id"),
                "query": query.get("query", ""),
                "offset": query.get("offset", ""),
            },
            "user": {
                "id": from_user.get("id"),
                "username": from_user.get("username"),
                "first_name": from_user.get("first_name"),
            },
            "chat_type": query.get("chat_type"),
        }

    def _parse_poll(self, input_data: dict, context: dict) -> dict:
        """Parse poll events."""
        poll = input_data.get("poll", {})
        
        return {
            "event_type": "poll",
            "poll": {
                "id": poll.get("id"),
                "question": poll.get("question", ""),
                "total_voter_count": poll.get("total_voter_count", 0),
                "is_closed": poll.get("is_closed", False),
            },
            "options": poll.get("options", []),
        }

    def _parse_poll_answer(self, input_data: dict, context: dict) -> dict:
        """Parse poll_answer events."""
        answer = input_data.get("poll_answer", {})
        from_user = answer.get("user", {})
        
        return {
            "event_type": "poll_answer",
            "poll_id": answer.get("poll_id"),
            "option_ids": answer.get("option_ids", []),
            "user": {
                "id": from_user.get("id"),
                "username": from_user.get("username"),
                "first_name": from_user.get("first_name"),
            },
        }

    def _parse_pre_checkout(self, input_data: dict, context: dict) -> dict:
        """Parse pre_checkout_query events (payments)."""
        query = input_data.get("pre_checkout_query", {})
        from_user = query.get("from", {})

        return {
            "event_type": "pre_checkout_query",
            "pre_checkout_query": {
                "id": query.get("id"),
                "currency": query.get("currency"),
                "total_amount": query.get("total_amount"),
                "invoice_payload": query.get("invoice_payload", ""),
            },
            "user": {
                "id": from_user.get("id"),
                "username": from_user.get("username"),
                "first_name": from_user.get("first_name"),
            },
            "shipping_option_id": query.get("shipping_option_id"),
            "order_info": query.get("order_info"),
        }

    def _parse_shipping(self, input_data: dict, context: dict) -> dict:
        """Parse shipping_query events (payments)."""
        query = input_data.get("shipping_query", {})
        from_user = query.get("from", {})

        return {
            "event_type": "shipping_query",
            "shipping_query": {
                "id": query.get("id"),
                "invoice_payload": query.get("invoice_payload", ""),
                "shipping_address": query.get("shipping_address", {}),
            },
            "user": {
                "id": from_user.get("id"),
                "username": from_user.get("username"),
                "first_name": from_user.get("first_name"),
            },
        }


class TelegramSendNode(BaseNode):
    """
    Action node to send Telegram messages.
    
    Type: telegram.send_message
    
    Config:
    {
        "text": "Hello from automation"
    }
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
        
        # Template substitution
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
                    **input_data,  # Preserve input for next node
                    "success": True,
                    "sent_message_id": result.get("result", {}).get("message_id"),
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
        Template rendering with nested path support.
        
        Replaces {{input.key}} and {{input.user.id}} with data values.
        """
        import re
        
        def get_nested_value(data: dict, path: str) -> Any:
            """Get value from nested dict using dot notation."""
            parts = path.split(".")
            value = data
            for part in parts:
                if isinstance(value, dict):
                    value = value.get(part)
                else:
                    return ""
            return value if value is not None else ""
        
        def replacer(match: re.Match) -> str:
            path = match.group(1)
            if path.startswith("input."):
                key = path[6:]  # Remove "input." prefix
                return str(get_nested_value(data, key))
            return match.group(0)

        return re.sub(r"\{\{(input(?:\.\w+)+)\}\}", replacer, template)
