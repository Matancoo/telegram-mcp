"""Tests for telegram_mcp.tools.contacts module."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.conftest import make_message, make_user, parse_result
from telegram_mcp.tools import contacts


@pytest.fixture
def mock_client():
    client = AsyncMock()
    client.get_entity = AsyncMock(return_value=make_user())
    client.get_input_entity = AsyncMock(return_value=MagicMock())
    client.get_contacts = AsyncMock(return_value=[
        make_user(id=1, first_name="Alice"),
        make_user(id=2, first_name="Bob"),
    ])
    client.get_messages = AsyncMock(return_value=[make_message()])
    return client


@pytest.fixture
def patched(mock_client):
    mgr = MagicMock()
    mgr.get_client = AsyncMock(return_value=mock_client)
    with patch("telegram_mcp.tools.contacts.client_manager", mgr):
        yield mock_client


# ── list_contacts ────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_contacts(patched):
    result = await contacts.list_contacts()
    data = parse_result(result)
    assert isinstance(data, list)
    assert len(data) == 2
    assert data[0]["first_name"] == "Alice"


# ── search_contacts ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_search_contacts(patched):
    user = make_user(id=1, first_name="Alice")
    search_result = MagicMock()
    search_result.users = [user]
    patched.return_value = search_result

    result = await contacts.search_contacts("alice")
    data = parse_result(result)
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["first_name"] == "Alice"


# ── get_contact_details ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_contact_details(patched):
    user = make_user(id=1001)

    full_user = MagicMock()
    full_user.id = 1001
    full_user.about = "Hello world"
    full_user.common_chats_count = 3
    full_user.blocked = False
    full_user.profile_photo = MagicMock()

    full_result = MagicMock()
    full_result.full_user = full_user
    full_result.users = [user]

    patched.return_value = full_result

    result = await contacts.get_contact_details("1001")
    data = parse_result(result)
    assert data["id"] == 1001
    assert data["about"] == "Hello world"
    assert data["common_chats_count"] == 3


@pytest.mark.asyncio
async def test_get_contact_details_user_not_in_response(patched):
    """next() should return None and produce error, not StopIteration."""
    full_user = MagicMock()
    full_user.id = 9999  # different from any user in .users
    full_result = MagicMock()
    full_result.full_user = full_user
    full_result.users = [make_user(id=1001)]  # doesn't match 9999
    patched.return_value = full_result

    result = await contacts.get_contact_details("9999")
    data = parse_result(result)
    assert "error" in data


# ── block / unblock ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_block_user(patched):
    result = await contacts.block_user("1001")
    data = parse_result(result)
    assert data["status"] == "blocked"


@pytest.mark.asyncio
async def test_unblock_user(patched):
    result = await contacts.unblock_user("1001")
    data = parse_result(result)
    assert data["status"] == "unblocked"


# ── get_blocklist ────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_blocklist(patched):
    block_result = MagicMock()
    block_result.users = [make_user(id=1)]
    patched.return_value = block_result

    result = await contacts.get_blocklist()
    data = parse_result(result)
    assert isinstance(data, list)


# ── add_contact ──────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_add_contact_no_input(patched):
    result = await contacts.add_contact()
    data = parse_result(result)
    assert "error" in data


@pytest.mark.asyncio
async def test_add_contact_by_username(patched):
    user = make_user(id=1001, username="alice", phone="+1234567890")
    resolved = MagicMock()
    resolved.users = [user]
    # First call: ResolveUsernameRequest returns resolved
    # Second call: AddContactRequest returns ok
    patched.side_effect = [resolved, MagicMock()]

    result = await contacts.add_contact(username="@alice", first_name="Alice")
    data = parse_result(result)
    assert data["status"] == "contact_added"
    assert data["id"] == 1001


# ── delete_contact ───────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_contact(patched):
    result = await contacts.delete_contact("1001")
    data = parse_result(result)
    assert data["status"] == "contact_deleted"


# ── get_contact_ids ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_contact_ids(patched):
    patched.return_value = [1001, 1002, 1003]
    result = await contacts.get_contact_ids()
    data = parse_result(result)
    assert data["total"] == 3
    assert 1001 in data["contact_ids"]


# ── get_direct_chat_by_contact ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_direct_chat_by_contact(patched):
    result = await contacts.get_direct_chat_by_contact("1001")
    data = parse_result(result)
    assert "user_id" in data
    assert "last_message" in data


# ── get_last_interaction ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_last_interaction_with_messages(patched):
    result = await contacts.get_last_interaction("1001")
    data = parse_result(result)
    assert data["last_message_id"] is not None


@pytest.mark.asyncio
async def test_get_last_interaction_no_messages(patched):
    patched.get_messages = AsyncMock(return_value=[])
    result = await contacts.get_last_interaction("1001")
    data = parse_result(result)
    assert data["last_message_id"] is None


# ── export_contacts ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_export_contacts(patched):
    result = await contacts.export_contacts()
    data = parse_result(result)
    assert "total" in data
    assert data["total"] == 2
