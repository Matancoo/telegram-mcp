"""Tests for telegram_mcp.client — TelegramClientManager."""

import os
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from telegram_mcp.client import TelegramClientManager


@pytest.mark.asyncio
async def test_get_client_missing_credentials():
    """Should raise RuntimeError when API_ID/API_HASH not set."""
    manager = TelegramClientManager()
    with patch("telegram_mcp.client.API_ID", 0), \
         patch("telegram_mcp.client.API_HASH", ""):
        with pytest.raises(RuntimeError, match="TELEGRAM_API_ID"):
            await manager.get_client()


@pytest.mark.asyncio
async def test_get_client_returns_cached():
    """Second call should return the same client without reconnecting."""
    manager = TelegramClientManager()
    fake_client = MagicMock()
    fake_client.is_connected.return_value = True
    manager._client = fake_client

    result = await manager.get_client()
    assert result is fake_client


@pytest.mark.asyncio
async def test_disconnect_when_connected():
    """Disconnect should call client.disconnect()."""
    manager = TelegramClientManager()
    fake_client = AsyncMock()
    fake_client.is_connected.return_value = True
    manager._client = fake_client

    await manager.disconnect()
    fake_client.disconnect.assert_called_once()
    assert manager._client is None


@pytest.mark.asyncio
async def test_disconnect_when_not_connected():
    """Disconnect with no client should be a no-op."""
    manager = TelegramClientManager()
    await manager.disconnect()  # Should not raise


def test_get_download_directory():
    """Download directory should be created and returned as Path."""
    manager = TelegramClientManager()
    with patch("telegram_mcp.client.DOWNLOAD_DIR", "/tmp/test_tg_downloads"):
        result = manager.get_download_directory()
        assert isinstance(result, Path)
        assert result.exists()
        # Cleanup
        result.rmdir()
