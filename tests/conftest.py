"""Shared test fixtures — mocked TelegramClient and client_manager."""

import json
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ── Fake Telethon objects ────────────────────────────────────────────────────


def make_user(
    id=1001,
    first_name="Alice",
    last_name="Smith",
    username="alice",
    phone="+1234567890",
    bot=False,
    verified=False,
    restricted=False,
    premium=False,
    status=None,
    participant=None,
):
    user = MagicMock()
    user.id = id
    user.first_name = first_name
    user.last_name = last_name
    user.username = username
    user.phone = phone
    user.bot = bot
    user.verified = verified
    user.restricted = restricted
    user.premium = premium
    user.status = status
    user.participant = participant
    # Needed for isinstance checks — pretend it's a User
    user.__class__ = type("User", (), {})
    return user


def make_channel(
    id=2001,
    title="Test Channel",
    username="testchannel",
    broadcast=True,
    megagroup=False,
    verified=False,
    restricted=False,
    participants_count=100,
    date=None,
    forum=False,
):
    ch = MagicMock()
    ch.id = id
    ch.title = title
    ch.username = username
    ch.broadcast = broadcast
    ch.megagroup = megagroup
    ch.verified = verified
    ch.restricted = restricted
    ch.participants_count = participants_count
    ch.date = date or datetime(2025, 1, 1)
    ch.forum = forum
    return ch


def make_chat(
    id=3001,
    title="Test Group",
    participants_count=10,
    date=None,
):
    c = MagicMock()
    c.id = id
    c.title = title
    c.participants_count = participants_count
    c.date = date or datetime(2025, 1, 1)
    return c


def make_message(
    id=100,
    date=None,
    sender_id=1001,
    text="Hello world",
    reply_to=None,
    forward=None,
    edit_date=None,
    pinned=False,
    media=None,
    buttons=None,
    action=None,
):
    msg = MagicMock()
    msg.id = id
    msg.date = date or datetime(2025, 6, 15, 12, 0, 0)
    msg.sender_id = sender_id
    msg.text = text
    msg.reply_to = reply_to
    msg.forward = forward
    msg.edit_date = edit_date
    msg.pinned = pinned
    msg.media = media
    msg.buttons = buttons
    msg.action = action
    return msg


def make_dialog(
    id=1001,
    name="Test Dialog",
    entity=None,
    unread_count=0,
    date=None,
    pinned=False,
    archived=False,
):
    d = MagicMock()
    d.id = id
    d.name = name
    d.entity = entity or make_user(id=id)
    d.unread_count = unread_count
    d.date = date or datetime(2025, 6, 15)
    d.pinned = pinned
    d.archived = archived
    return d


# ── Mock Client ──────────────────────────────────────────────────────────────


@pytest.fixture
def mock_client():
    """Create a fully mocked TelegramClient."""
    client = AsyncMock()

    # get_entity returns a user by default
    client.get_entity = AsyncMock(return_value=make_user())
    client.get_input_entity = AsyncMock(return_value=MagicMock())
    client.get_me = AsyncMock(return_value=make_user(id=999, username="me"))
    client.get_contacts = AsyncMock(return_value=[make_user()])
    client.get_messages = AsyncMock(return_value=[make_message()])
    client.send_message = AsyncMock(return_value=make_message(id=200))
    client.send_file = AsyncMock(return_value=make_message(id=201))
    client.edit_message = AsyncMock(return_value=make_message(id=100, text="edited"))
    client.delete_messages = AsyncMock(return_value=[MagicMock(pts_count=1)])
    client.send_read_acknowledge = AsyncMock()
    client.forward_messages = AsyncMock(return_value=[make_message(id=300)])
    client.pin_message = AsyncMock()
    client.unpin_message = AsyncMock()
    client.upload_file = AsyncMock(return_value=MagicMock())
    client.download_profile_photo = AsyncMock(return_value=None)
    client.is_connected = MagicMock(return_value=True)

    # iter_messages, iter_dialogs, iter_participants — async generators
    async def _iter_messages(**kwargs):
        for msg in [make_message(id=i) for i in range(1, 4)]:
            yield msg

    async def _iter_dialogs(**kwargs):
        for d in [make_dialog(id=i, name=f"Dialog {i}") for i in range(1, 3)]:
            yield d

    async def _iter_participants(**kwargs):
        for u in [make_user(id=i, first_name=f"User{i}") for i in range(1, 3)]:
            yield u

    client.iter_messages = MagicMock(return_value=_iter_messages())
    client.iter_dialogs = MagicMock(return_value=_iter_dialogs())
    client.iter_participants = MagicMock(return_value=_iter_participants())

    return client


@pytest.fixture
def patch_client_manager(mock_client):
    """Patch client_manager.get_client to return mock_client."""
    with patch("telegram_mcp.client.client_manager") as manager:
        manager.get_client = AsyncMock(return_value=mock_client)
        manager.get_download_directory = MagicMock(return_value=MagicMock())
        # Also patch at the module level where tools import it
        with patch("telegram_mcp.tools.messages.client_manager", manager), \
             patch("telegram_mcp.tools.contacts.client_manager", manager), \
             patch("telegram_mcp.tools.groups.client_manager", manager), \
             patch("telegram_mcp.tools.chats.client_manager", manager), \
             patch("telegram_mcp.tools.media.client_manager", manager), \
             patch("telegram_mcp.tools.user_profile.client_manager", manager), \
             patch("telegram_mcp.tools.reactions.client_manager", manager), \
             patch("telegram_mcp.tools.drafts.client_manager", manager), \
             patch("telegram_mcp.tools.folders.client_manager", manager), \
             patch("telegram_mcp.tools.privacy.client_manager", manager), \
             patch("telegram_mcp.tools.buttons.client_manager", manager), \
             patch("telegram_mcp.tools.topics.client_manager", manager), \
             patch("telegram_mcp.tools.bots.client_manager", manager), \
             patch("telegram_mcp.tools.stickers.client_manager", manager):
            yield manager


# ── Helpers ──────────────────────────────────────────────────────────────────


def parse_result(result: str) -> dict | list:
    """Parse a tool's JSON string result."""
    return json.loads(result)
