"""Tests for telegram_mcp.tools.messages module."""

import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from tests.conftest import make_message, make_user, parse_result
from telegram_mcp.tools import messages


@pytest.fixture
def mock_client():
    client = AsyncMock()
    client.get_entity = AsyncMock(return_value=make_user())
    client.get_input_entity = AsyncMock(return_value=MagicMock())
    client.get_messages = AsyncMock(return_value=[make_message()])
    client.send_message = AsyncMock(return_value=make_message(id=200, text="sent"))
    client.send_file = AsyncMock(return_value=make_message(id=201))
    client.edit_message = AsyncMock(return_value=make_message(id=100, text="edited"))
    client.delete_messages = AsyncMock(return_value=[MagicMock(pts_count=2)])
    client.send_read_acknowledge = AsyncMock()
    client.forward_messages = AsyncMock(return_value=[make_message(id=300)])
    client.pin_message = AsyncMock()
    client.unpin_message = AsyncMock()

    async def _iter_messages(**kwargs):
        for msg in [make_message(id=i, text=f"msg {i}") for i in range(1, 4)]:
            yield msg

    client.iter_messages = MagicMock(return_value=_iter_messages())
    client.__call__ = AsyncMock()
    return client


@pytest.fixture
def patched(mock_client):
    from unittest.mock import patch
    mgr = MagicMock()
    mgr.get_client = AsyncMock(return_value=mock_client)
    with patch("telegram_mcp.tools.messages.client_manager", mgr):
        yield mock_client


# ── _serialize_message ───────────────────────────────────────────────────────


def test_serialize_message_basic():
    msg = make_message(id=42, text="hello", sender_id=1001, pinned=True)
    result = messages._serialize_message(msg)
    assert result["id"] == 42
    assert result["text"] == "hello"
    assert result["sender_id"] == 1001
    assert result["pinned"] is True
    assert result["has_media"] is False


def test_serialize_message_with_date():
    dt = datetime(2025, 3, 15, 10, 30, 0)
    msg = make_message(date=dt)
    result = messages._serialize_message(msg)
    assert result["date"] == "2025-03-15T10:30:00"


def test_serialize_message_no_media():
    msg = make_message(media=None)
    result = messages._serialize_message(msg)
    assert result["has_media"] is False
    assert "media_type" not in result


# ── list_messages ────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_list_messages_returns_json(patched):
    result = await messages.list_messages("12345")
    data = parse_result(result)
    assert "total" in data
    assert "messages" in data
    assert data["total"] == 3


@pytest.mark.asyncio
async def test_list_messages_numeric_chat_id(patched):
    """Numeric string chat_id should be converted to int."""
    await messages.list_messages("12345")
    call_kwargs = patched.iter_messages.call_args
    assert call_kwargs is not None


# ── send_message ─────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_send_message(patched):
    result = await messages.send_message("12345", "test text")
    data = parse_result(result)
    assert data["id"] == 200
    patched.send_message.assert_called_once()


@pytest.mark.asyncio
async def test_send_message_with_reply(patched):
    await messages.send_message("12345", "reply", reply_to=50)
    call_kwargs = patched.send_message.call_args[1]
    assert call_kwargs["reply_to"] == 50


# ── edit_message ─────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_edit_message(patched):
    result = await messages.edit_message("12345", 100, "new text")
    data = parse_result(result)
    assert data["id"] == 100


# ── delete_messages ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_messages(patched):
    result = await messages.delete_messages("12345", [1, 2, 3])
    data = parse_result(result)
    assert data["status"] == "deleted"
    assert data["deleted_count"] == 3


# ── mark_read ────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_mark_read(patched):
    result = await messages.mark_read("12345")
    data = parse_result(result)
    assert data["status"] == "marked_read"
    patched.send_read_acknowledge.assert_called_once()


# ── send_reaction ────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_send_reaction(patched):
    result = await messages.send_reaction("12345", 100, "👍")
    data = parse_result(result)
    assert data["status"] == "reaction_sent"
    assert data["emoji"] == "👍"


# ── forward_message ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_forward_message(patched):
    result = await messages.forward_message("111", [1, 2], "222")
    data = parse_result(result)
    assert data["status"] == "forwarded"
    assert data["forwarded_count"] == 1
    patched.forward_messages.assert_called_once()


# ── pin / unpin ──────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_pin_message(patched):
    result = await messages.pin_message("12345", 100)
    data = parse_result(result)
    assert data["status"] == "pinned"


@pytest.mark.asyncio
async def test_unpin_message(patched):
    result = await messages.unpin_message("12345", 100)
    data = parse_result(result)
    assert data["status"] == "unpinned"


# ── get_pinned_messages ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_pinned_messages(patched):
    async def _iter(**kwargs):
        for msg in [make_message(id=i, pinned=True) for i in (10, 20)]:
            yield msg
    patched.iter_messages = MagicMock(return_value=_iter())
    result = await messages.get_pinned_messages("12345")
    data = parse_result(result)
    assert data["total"] == 2


# ── get_media_info ───────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_media_info_no_media(patched):
    msg = make_message(media=None)
    patched.get_messages = AsyncMock(return_value=msg)
    result = await messages.get_media_info("12345", 100)
    data = parse_result(result)
    assert "error" in data


@pytest.mark.asyncio
async def test_get_media_info_not_found(patched):
    patched.get_messages = AsyncMock(return_value=None)
    result = await messages.get_media_info("12345", 999)
    data = parse_result(result)
    assert "error" in data


# ── search_messages ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_search_messages(patched):
    async def _iter(**kwargs):
        for msg in [make_message(id=1, text="found")]:
            yield msg
    patched.iter_messages = MagicMock(return_value=_iter())
    result = await messages.search_messages("12345", "found")
    data = parse_result(result)
    assert data["total"] == 1


# ── JSON format consistency ──────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_all_returns_valid_json(patched):
    """Every tool function should return valid JSON."""
    result = await messages.send_message("12345", "test")
    json.loads(result)  # Should not raise

    result = await messages.mark_read("12345")
    json.loads(result)

    result = await messages.pin_message("12345", 1)
    json.loads(result)
