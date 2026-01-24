"""
Script to register Telegram webhook.

Usage:
    python scripts/register_webhook.py <PUBLIC_URL>

Example:
    python scripts/register_webhook.py https://kinetics.onrender.com
"""
import sys
import os
import httpx

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "7922215460:AAGTdi3Qcgx3hqA2XZlc5s1B_pRg5q84CW4")

# All Telegram update types we want to receive
ALLOWED_UPDATES = [
    "message",
    "edited_message",
    "channel_post",
    "edited_channel_post",
    "inline_query",
    "chosen_inline_result",
    "callback_query",
    "shipping_query",
    "pre_checkout_query",
    "poll",
    "poll_answer",
]


def register_webhook(public_url: str) -> None:
    """Register webhook URL with Telegram."""
    webhook_url = f"{public_url}/webhooks/telegram/{BOT_TOKEN}"
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
    
    print(f"Registering webhook: {webhook_url}")
    print(f"Allowed updates: {', '.join(ALLOWED_UPDATES)}")
    
    response = httpx.post(api_url, json={
        "url": webhook_url,
        "allowed_updates": ALLOWED_UPDATES
    })
    result = response.json()
    
    if result.get("ok"):
        print("✅ Webhook registered successfully!")
        print(f"   Description: {result.get('description')}")
    else:
        print(f"❌ Failed: {result.get('description')}")


def get_webhook_info() -> None:
    """Get current webhook info."""
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/getWebhookInfo"
    response = httpx.get(api_url)
    result = response.json()
    
    print("\nCurrent webhook info:")
    info = result.get('result', {})
    print(f"   URL: {info.get('url', 'Not set')}")
    print(f"   Allowed updates: {info.get('allowed_updates', ['default'])}")
    if info.get('last_error_message'):
        print(f"   Last error: {info.get('last_error_message')}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/register_webhook.py <PUBLIC_URL>")
        print("\nGetting current webhook info...")
        get_webhook_info()
    else:
        register_webhook(sys.argv[1])
        get_webhook_info()
