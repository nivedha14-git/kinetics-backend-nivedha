"""
Script to register Telegram webhook.

Usage:
    python scripts/register_webhook.py <PUBLIC_URL>

Example:
    python scripts/register_webhook.py https://your-ngrok-url.ngrok.io
"""
import sys
import os
import httpx

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "7922215460:AAGTdi3Qcgx3hqA2XZlc5s1B_pRg5q84CW4")


def register_webhook(public_url: str) -> None:
    """Register webhook URL with Telegram."""
    webhook_url = f"{public_url}/webhooks/telegram/{BOT_TOKEN}"
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
    
    print(f"Registering webhook: {webhook_url}")
    
    response = httpx.post(api_url, json={"url": webhook_url})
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
    print(f"   URL: {result.get('result', {}).get('url', 'Not set')}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/register_webhook.py <PUBLIC_URL>")
        print("\nGetting current webhook info...")
        get_webhook_info()
    else:
        register_webhook(sys.argv[1])
        get_webhook_info()
