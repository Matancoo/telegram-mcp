"""Tests for telegram_mcp.tools.chats module."""

import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.conftest import make_channel, make_chat, make_dialog, make_user, parse_result
from telegram_mcp.tools import chats


@pytest.fixture
def mock_client():
    client = AsyncMock()
    client.get_entity = AsyncMock(return_value=make_user())
    client.get_input_entity = AsyncMock(return_value=MagicMock())

    async def _iter_dialogs(**kwargs):
        for d in [
            make_dialog(id=1, name="Chat One"),
            make_dialog(id=2, name="Chat Two"),
        ]:
            yield d

    client.iter_dialogs = MagicMock(return_value=_iter_dialogs())
    client.upload_file = AsyncMock(return_value=MagicMock())
    return client


@pytest.fixture
def patched(mock_client):
    mgr = MagicMock()
    mgr.get_client = AsyncMock(return_value=mock_client)
    with patch("telegram_mcp.tools.chats.client_manager", mgr):
        yield mock_client


# ── list_dialogs ─────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_dialogs(patched):
    result = await chats.list_dialogs()
    data = parse_result(result)
    assert isinstance(data, list)
    assert len(data) == 2
    assert data[0]["name"] == "Chat One"


@pytest.mark.asyncio
async def test_list_dialogs_with_limit(patched):
    await chats.list_dialogs(limit=10)
    patched.iter_dialogs.assert_called_once()


# ── get_chat_info ────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_chat_info_user(patched):
    from telethon.tl.types import User
    user = MagicMock(spec=User)
    user.id = 42
    user.first_name = "Test"
    user.last_name = "User"
    user.username = "testuser"
    user.phone = "+1234567890"
    user.bot = False
    user.verified = False
    user.restricted = False
    patched.get_entity = AsyncMock(return_value=user)

    result = await chats.get_chat_info("42")
    data = parse_result(result)
    assert data["id"] == 42
    assert data["first_name"] == "Test"


# ── mute / unmute ────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_mute_chat(patched):
    result = await chats.mute_chat("12345")
    data = parse_result(result)
    assert data["status"] == "muted"


@pytest.mark.asyncio
async def test_unmute_chat(patched):
    result = await chats.unmute_chat("12345")
    data = parse_result(result)
    assert data["status"] == "unmuted"


# ── archive / unarchive ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_archive_chat(patched):
    result = await chats.archive_chat("12345")
    data = parse_result(result)
    assert data["status"] == "archived"


@pytest.mark.asyncio
async def test_unarchive_chat(patched):
    result = await chats.unarchive_chat("12345")
    data = parse_result(result)
    assert data["status"] == "unarchived"


# ── delete_chat_photo ────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_chat_photo_channel(patched):
    from telethon.tl.types import Channel
    patched.get_entity = AsyncMock(return_value=Channel(
        id=2001, title="Test", date=datetime(2025, 1, 1),
        access_hash=0, photo=MagicMock(),
    ))
    result = await chats.delete_chat_photo("2001")
    data = parse_result(result)
    assert data["status"] == "photo_deleted"


# ── search_public_chats ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_search_public_chats(patched):
    from telethon.tl.types import User
    found_user = MagicMock(spec=User)
    found_user.id = 1
    found_user.first_name = "Found"
    found_user.last_name = None
    found_user.username = "found"
    found_user.bot = False

    search_result = MagicMock()
    search_result.chats = []
    search_result.users = [found_user]
    patched.return_value = search_result

    result = await chats.search_public_chats("test")
    data = parse_result(result)
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["first_name"] == "Found"


# ── entity type label ────────────────────────────────────────────────────────


def test_entity_type_label_user():
    from telethon.tl.types import User
    real_user = MagicMock(spec=User)
    real_user.bot = False
    assert chats._entity_type_label(real_user) == "user"


def test_entity_type_label_bot():
    from telethon.tl.types import User
    real_bot = MagicMock(spec=User)
    real_bot.bot = True
    assert chats._entity_type_label(real_bot) == "bot"
