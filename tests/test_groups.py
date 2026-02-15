"""Tests for telegram_mcp.tools.groups module."""

import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.conftest import make_channel, make_chat, make_user, parse_result
from telegram_mcp.tools import groups


@pytest.fixture
def mock_client():
    client = AsyncMock()
    client.get_entity = AsyncMock(return_value=make_channel(broadcast=False, megagroup=True))
    client.get_input_entity = AsyncMock(return_value=MagicMock())
    client.get_me = AsyncMock(return_value=make_user(id=999))

    async def _iter_participants(**kwargs):
        for u in [make_user(id=i, first_name=f"User{i}") for i in range(1, 4)]:
            yield u

    client.iter_participants = MagicMock(return_value=_iter_participants())
    return client


@pytest.fixture
def patched(mock_client):
    mgr = MagicMock()
    mgr.get_client = AsyncMock(return_value=mock_client)
    with patch("telegram_mcp.tools.groups.client_manager", mgr):
        yield mock_client


# ── get_group_participants ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_group_participants(patched):
    result = await groups.get_group_participants("2001")
    data = parse_result(result)
    assert isinstance(data, list)
    assert len(data) == 3
    assert data[0]["first_name"] == "User1"


@pytest.mark.asyncio
async def test_get_group_participants_role_detection(patched):
    """Verify isinstance-based role detection works."""
    from telethon.tl.types import ChannelParticipantCreator
    creator_participant = MagicMock(spec=ChannelParticipantCreator)
    creator_user = make_user(id=1, first_name="Creator")
    creator_user.participant = creator_participant

    async def _iter(**kwargs):
        yield creator_user

    patched.iter_participants = MagicMock(return_value=_iter())
    result = await groups.get_group_participants("2001")
    data = parse_result(result)
    assert data[0]["role"] == "creator"


# ── create_group ─────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_group_regular(patched):
    create_result = MagicMock()
    chat = MagicMock()
    chat.id = 3001
    chat.title = "New Group"
    create_result.chats = [chat]
    patched.return_value = create_result

    result = await groups.create_group("New Group", ["1001", "1002"])
    data = parse_result(result)
    assert data["title"] == "New Group"
    assert data["type"] == "group"


@pytest.mark.asyncio
async def test_create_group_supergroup(patched):
    create_result = MagicMock()
    ch = MagicMock()
    ch.id = 2001
    ch.title = "Super"
    create_result.chats = [ch]
    # First call = CreateChannelRequest, second call = InviteToChannelRequest
    patched.side_effect = [create_result, MagicMock()]

    result = await groups.create_group("Super", ["1001"], supergroup=True)
    data = parse_result(result)
    assert data["type"] == "supergroup"


# ── promote / demote ─────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_promote_to_admin(patched):
    result = await groups.promote_to_admin("2001", "1001", title="Mod")
    data = parse_result(result)
    assert data["status"] == "promoted"
    assert data["title"] == "Mod"


@pytest.mark.asyncio
async def test_demote_admin(patched):
    result = await groups.demote_admin("2001", "1001")
    data = parse_result(result)
    assert data["status"] == "demoted"


# ── ban / unban ──────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_ban_user(patched):
    result = await groups.ban_user("2001", "1001")
    data = parse_result(result)
    assert data["status"] == "banned"


@pytest.mark.asyncio
async def test_unban_user(patched):
    result = await groups.unban_user("2001", "1001")
    data = parse_result(result)
    assert data["status"] == "unbanned"


# ── leave_group ──────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_leave_group(patched):
    from telethon.tl.types import Channel
    patched.get_entity = AsyncMock(return_value=Channel(
        id=2001, title="Test", date=datetime(2025, 1, 1),
        access_hash=0, photo=MagicMock(),
    ))
    result = await groups.leave_group("2001")
    data = parse_result(result)
    assert data["status"] == "left"


# ── get_admins ───────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_admins(patched):
    async def _iter(**kwargs):
        admin = make_user(id=1, first_name="Admin")
        from telethon.tl.types import ChannelParticipantAdmin
        admin.participant = MagicMock(spec=ChannelParticipantAdmin)
        admin.participant.rank = "Moderator"
        yield admin

    patched.iter_participants = MagicMock(return_value=_iter())
    result = await groups.get_admins("2001")
    data = parse_result(result)
    assert len(data) == 1
    assert data[0]["role"] == "admin"


# ── get_invite_link ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_invite_link(patched):
    link_result = MagicMock()
    link_result.link = "https://t.me/+abc123"
    patched.return_value = link_result

    result = await groups.get_invite_link("2001")
    data = parse_result(result)
    assert data["invite_link"] == "https://t.me/+abc123"


# ── create_channel ───────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_channel(patched):
    ch = MagicMock()
    ch.id = 2002
    ch.title = "My Channel"
    create_result = MagicMock()
    create_result.chats = [ch]
    patched.return_value = create_result

    result = await groups.create_channel("My Channel", about="Test")
    data = parse_result(result)
    assert data["title"] == "My Channel"


# ── create_poll ──────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_create_poll(patched):
    result = await groups.create_poll("2001", "Favorite?", ["A", "B", "C"])
    data = parse_result(result)
    assert data["status"] == "poll_created"
    assert data["question"] == "Favorite?"
    assert len(data["answers"]) == 3
