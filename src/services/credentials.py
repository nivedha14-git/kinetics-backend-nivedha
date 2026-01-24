"""
Credentials service.

Phase-1: Simple credential storage using environment variables.
Phase-2: Will add encryption and per-user credential storage.
"""
import os
from typing import Any


class CredentialManager:
    """
    Manages credentials for integrations.
    
    Source order:
    1. In-memory dictionary (for testing)
    2. Environment variables
    """

    def __init__(self):
        # In-memory credential store (for testing)
        self._store: dict[str, dict[str, Any]] = {}

    def get_telegram_token(self, credential_id: str = "default") -> str | None:
        """
        Get Telegram bot token.

        Args:
            credential_id: Identifier for the credential (default: "default")

        Returns:
            Bot token string or None if not found
        """
        # Check in-memory store first
        if credential_id in self._store:
            return self._store[credential_id].get("bot_token")

        # Fall back to environment variable
        return os.getenv("TELEGRAM_BOT_TOKEN")

    def set_credential(
        self,
        credential_id: str,
        credential_type: str,
        data: dict[str, Any]
    ) -> None:
        """
        Store a credential in memory.

        Args:
            credential_id: Unique identifier
            credential_type: Type of credential (e.g., "telegram")
            data: Credential data (e.g., {"bot_token": "xxx"})
        """
        self._store[credential_id] = {
            "type": credential_type,
            **data
        }


# Global singleton for convenience
credentials = CredentialManager()
