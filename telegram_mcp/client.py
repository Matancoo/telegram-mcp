"""Telethon client singleton with session management."""

import os
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient

load_dotenv()

API_ID = int(os.environ.get("TELEGRAM_API_ID", "0"))
API_HASH = os.environ.get("TELEGRAM_API_HASH", "")
SESSION_PATH = os.environ.get("TELEGRAM_SESSION_PATH", "./telegram")
DOWNLOAD_DIR = os.environ.get("TELEGRAM_DOWNLOAD_DIR", "./downloads")


class TelegramClientManager:
    """Manages a single Telethon client instance with automatic reconnection."""

    def __init__(self) -> None:
        self._client: TelegramClient | None = None

    async def get_client(self) -> TelegramClient:
        """Return a connected, authorized Telethon client.

        Raises RuntimeError if the session file is missing or the user
        has not authenticated yet (run scripts/authenticate.py first).
        """
        if self._client is not None and self._client.is_connected():
            return self._client

        if not API_ID or not API_HASH:
            raise RuntimeError(
                "TELEGRAM_API_ID and TELEGRAM_API_HASH must be set. "
                "Get them from https://my.telegram.org"
            )

        self._client = TelegramClient(SESSION_PATH, API_ID, API_HASH)
        await self._client.connect()

        if not await self._client.is_user_authorized():
            raise RuntimeError(
                "Not authenticated. Run 'python -m telegram_mcp.auth' or "
                "'python scripts/authenticate.py' first to create a session."
            )

        return self._client

    async def disconnect(self) -> None:
        """Disconnect the client if connected."""
        if self._client is not None and self._client.is_connected():
            await self._client.disconnect()
            self._client = None

    def get_download_directory(self) -> Path:
        """Return the media download directory, creating it if needed."""
        download_dir = Path(DOWNLOAD_DIR)
        download_dir.mkdir(parents=True, exist_ok=True)
        return download_dir


# Global singleton
client_manager = TelegramClientManager()
