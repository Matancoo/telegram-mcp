"""Tests for telegram_mcp.tools.user_profile module."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.conftest import make_user, parse_result
from telegram_mcp.tools import user_profile


@pytest.fixture
def mock_client():
    client = AsyncMock()
    me = make_user(id=999, first_name="Me", username="meuser", phone="+1111111111", premium=True)
    client.get_me = AsyncMock(return_value=me)
    client.get_entity = AsyncMock(return_value=make_user())
    client.get_input_entity = AsyncMock(return_value=MagicMock())
    client.upload_file = AsyncMock(return_value=MagicMock())
    return client


@pytest.fixture
def patched(mock_client):
    mgr = MagicMock()
    mgr.get_client = AsyncMock(return_value=mock_client)
    with patch("telegram_mcp.tools.user_profile.client_manager", mgr):
        yield mock_client


# ── get_me ───────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_me(patched):
    result = await user_profile.get_me()
    data = parse_result(result)
    assert data["id"] == 999
    assert data["username"] == "meuser"


# ── update_profile ───────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_update_profile(patched):
    result = await user_profile.update_profile(first_name="NewName")
    data = parse_result(result)
    assert data["status"] == "profile_updated"
    assert data["first_name"] == "NewName"


@pytest.mark.asyncio
async def test_update_profile_no_fields(patched):
    result = await user_profile.update_profile()
    data = parse_result(result)
    assert "error" in data


# ── set_profile_photo ────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_set_profile_photo(patched):
    result = await user_profile.set_profile_photo("/tmp/photo.jpg")
    data = parse_result(result)
    assert data["status"] == "profile_photo_set"
    patched.upload_file.assert_called_once_with("/tmp/photo.jpg")


# ── delete_profile_photo ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_delete_profile_photo_no_photos(patched):
    photos_result = MagicMock()
    photos_result.photos = []
    patched.return_value = photos_result

    result = await user_profile.delete_profile_photo()
    data = parse_result(result)
    assert "error" in data


@pytest.mark.asyncio
async def test_delete_profile_photo_success(patched):
    photo = MagicMock()
    photo.id = 123
    photo.access_hash = 456
    photo.file_reference = b"ref"
    photos_result = MagicMock()
    photos_result.photos = [photo]
    # First call returns photos, second call deletes
    patched.side_effect = [photos_result, MagicMock()]

    result = await user_profile.delete_profile_photo()
    data = parse_result(result)
    assert data["status"] == "profile_photo_deleted"


# ── get_user_status ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_user_status(patched):
    user = make_user(id=1001)
    user.status = None
    patched.get_entity = AsyncMock(return_value=user)

    result = await user_profile.get_user_status("1001")
    data = parse_result(result)
    assert data["status"] == "unknown"


# ── get_user_photos ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_user_photos(patched):
    photo = MagicMock()
    photo.id = 1
    photo.date = MagicMock()
    photo.date.isoformat.return_value = "2025-01-01T00:00:00"
    photo.sizes = []
    photo.has_video = False

    photos_result = MagicMock()
    photos_result.photos = [photo]
    patched.return_value = photos_result

    result = await user_profile.get_user_photos("1001")
    data = parse_result(result)
    assert data["total"] == 1


# ── resolve_username ─────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_resolve_username_user(patched):
    user = make_user(id=1001, username="alice")
    resolve_result = MagicMock()
    resolve_result.users = [user]
    resolve_result.chats = []
    patched.return_value = resolve_result

    result = await user_profile.resolve_username("@alice")
    data = parse_result(result)
    assert data["type"] == "user"
    assert data["username"] == "alice"


@pytest.mark.asyncio
async def test_resolve_username_empty(patched):
    resolve_result = MagicMock()
    resolve_result.users = []
    resolve_result.chats = []
    patched.return_value = resolve_result

    result = await user_profile.resolve_username("nobody")
    data = parse_result(result)
    assert data == {}


# ── _serialize_user_status ───────────────────────────────────────────────────


def test_serialize_status_none():
    assert user_profile._serialize_user_status(None) == "unknown"


def test_serialize_status_online():
    # Create an instance of a class named "UserStatusOnline"
    # so type(status).__name__ returns "UserStatusOnline"
    status = type("UserStatusOnline", (), {})()
    assert user_profile._serialize_user_status(status) == "online"
