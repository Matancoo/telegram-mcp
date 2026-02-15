"""Tests for remaining tool modules: reactions, drafts, folders, privacy,
buttons, topics, bots, stickers."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.conftest import make_channel, make_message, make_user, parse_result
from telegram_mcp.tools import (
    bots,
    buttons,
    drafts,
    folders,
    privacy,
    reactions,
    stickers,
    topics,
)


# ═══════════════════════════════════════════════════════════════════════════════
#  REACTIONS
# ═══════════════════════════════════════════════════════════════════════════════


class TestReactions:

    @pytest.fixture
    def patched(self):
        client = AsyncMock()
        client.get_input_entity = AsyncMock(return_value=MagicMock())
        mgr = MagicMock()
        mgr.get_client = AsyncMock(return_value=client)
        with patch("telegram_mcp.tools.reactions.client_manager", mgr):
            yield client

    @pytest.mark.asyncio
    async def test_remove_reaction(self, patched):
        result = await reactions.remove_reaction("12345", 100)
        data = parse_result(result)
        assert data["status"] == "reaction_removed"

    @pytest.mark.asyncio
    async def test_get_message_reactions(self, patched):
        reaction = MagicMock()
        reaction.peer_id = MagicMock()
        reaction.peer_id.user_id = 1001
        reaction.date = MagicMock()
        reaction.date.isoformat.return_value = "2025-01-01T00:00:00"
        reaction.reaction = MagicMock()
        reaction.reaction.emoticon = "\ud83d\udc4d"
        del reaction.reaction.document_id  # ensure emoticon path

        api_result = MagicMock()
        api_result.reactions = [reaction]
        patched.return_value = api_result

        result = await reactions.get_message_reactions("12345", 100)
        data = parse_result(result)
        assert data["total"] == 1
        assert data["reactions"][0]["emoji"] == "\ud83d\udc4d"


# ═══════════════════════════════════════════════════════════════════════════════
#  DRAFTS
# ═══════════════════════════════════════════════════════════════════════════════


class TestDrafts:

    @pytest.fixture
    def patched(self):
        client = AsyncMock()
        client.get_input_entity = AsyncMock(return_value=MagicMock())
        mgr = MagicMock()
        mgr.get_client = AsyncMock(return_value=client)
        with patch("telegram_mcp.tools.drafts.client_manager", mgr):
            yield client

    @pytest.mark.asyncio
    async def test_save_draft(self, patched):
        result = await drafts.save_draft("12345", "Draft text")
        data = parse_result(result)
        assert data["status"] == "draft_saved"
        assert data["message"] == "Draft text"

    @pytest.mark.asyncio
    async def test_clear_draft(self, patched):
        result = await drafts.clear_draft("12345")
        data = parse_result(result)
        assert data["status"] == "draft_cleared"

    @pytest.mark.asyncio
    async def test_get_drafts_empty(self, patched):
        api_result = MagicMock()
        api_result.updates = []
        patched.return_value = api_result

        result = await drafts.get_drafts()
        data = parse_result(result)
        assert data["total"] == 0
        assert data["drafts"] == []


# ═══════════════════════════════════════════════════════════════════════════════
#  FOLDERS
# ═══════════════════════════════════════════════════════════════════════════════


class TestFolders:

    @pytest.fixture
    def patched(self):
        client = AsyncMock()
        client.get_input_entity = AsyncMock(return_value=MagicMock())
        client.get_entity = AsyncMock(return_value=make_user())
        mgr = MagicMock()
        mgr.get_client = AsyncMock(return_value=client)
        with patch("telegram_mcp.tools.folders.client_manager", mgr):
            yield client

    @pytest.mark.asyncio
    async def test_list_folders(self, patched):
        from telethon.tl.types import DialogFilterDefault
        default_folder = DialogFilterDefault()
        api_result = MagicMock()
        api_result.filters = [default_folder]
        patched.return_value = api_result

        result = await folders.list_folders()
        data = parse_result(result)
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["is_default"] is True

    @pytest.mark.asyncio
    async def test_get_folder_not_found(self, patched):
        api_result = MagicMock()
        api_result.filters = []
        patched.return_value = api_result

        result = await folders.get_folder(999)
        data = parse_result(result)
        assert "error" in data

    @pytest.mark.asyncio
    async def test_delete_folder(self, patched):
        result = await folders.delete_folder(5)
        data = parse_result(result)
        assert data["status"] == "folder_deleted"

    @pytest.mark.asyncio
    async def test_reorder_folders(self, patched):
        result = await folders.reorder_folders([1, 2, 3])
        data = parse_result(result)
        assert data["status"] == "folders_reordered"


# ═══════════════════════════════════════════════════════════════════════════════
#  PRIVACY
# ═══════════════════════════════════════════════════════════════════════════════


class TestPrivacy:

    @pytest.fixture
    def patched(self):
        client = AsyncMock()
        mgr = MagicMock()
        mgr.get_client = AsyncMock(return_value=client)
        with patch("telegram_mcp.tools.privacy.client_manager", mgr):
            yield client

    @pytest.mark.asyncio
    async def test_get_privacy_settings_invalid_key(self, patched):
        result = await privacy.get_privacy_settings("invalid_key")
        data = parse_result(result)
        assert "error" in data

    @pytest.mark.asyncio
    async def test_get_privacy_settings_valid(self, patched):
        api_result = MagicMock()
        rule = MagicMock(spec=[])  # empty spec prevents auto-attribute creation
        rule.__class__ = type("PrivacyValueAllowAll", (), {})
        api_result.rules = [rule]
        patched.return_value = api_result

        result = await privacy.get_privacy_settings("status")
        data = parse_result(result)
        assert data["key"] == "status"
        assert len(data["rules"]) == 1

    @pytest.mark.asyncio
    async def test_set_privacy_invalid_rule(self, patched):
        result = await privacy.set_privacy_settings("status", "bad_rule")
        data = parse_result(result)
        assert "error" in data


# ═══════════════════════════════════════════════════════════════════════════════
#  BUTTONS
# ═══════════════════════════════════════════════════════════════════════════════


class TestButtons:

    @pytest.fixture
    def patched(self):
        client = AsyncMock()
        client.get_entity = AsyncMock(return_value=make_user())
        client.get_input_entity = AsyncMock(return_value=MagicMock())
        mgr = MagicMock()
        mgr.get_client = AsyncMock(return_value=client)
        with patch("telegram_mcp.tools.buttons.client_manager", mgr):
            yield client

    @pytest.mark.asyncio
    async def test_list_inline_buttons_no_buttons(self, patched):
        msg = make_message(buttons=None)
        patched.get_messages = AsyncMock(return_value=msg)

        result = await buttons.list_inline_buttons("12345", message_id=100)
        data = parse_result(result)
        assert "error" in data

    @pytest.mark.asyncio
    async def test_press_button_no_args(self, patched):
        result = await buttons.press_inline_button("12345")
        data = parse_result(result)
        assert "error" in data


# ═══════════════════════════════════════════════════════════════════════════════
#  TOPICS
# ═══════════════════════════════════════════════════════════════════════════════


class TestTopics:

    @pytest.fixture
    def patched(self):
        client = AsyncMock()
        client.get_entity = AsyncMock(return_value=make_channel(forum=False))
        mgr = MagicMock()
        mgr.get_client = AsyncMock(return_value=client)
        with patch("telegram_mcp.tools.topics.client_manager", mgr):
            yield client

    @pytest.mark.asyncio
    async def test_list_topics_not_forum(self, patched):
        result = await topics.list_topics("2001")
        data = parse_result(result)
        assert "error" in data
        assert "forum" in data["error"].lower()


# ═══════════════════════════════════════════════════════════════════════════════
#  BOTS
# ═══════════════════════════════════════════════════════════════════════════════


class TestBots:

    @pytest.fixture
    def patched(self):
        client = AsyncMock()
        client.get_entity = AsyncMock(return_value=make_user(bot=True, username="testbot"))
        mgr = MagicMock()
        mgr.get_client = AsyncMock(return_value=client)
        with patch("telegram_mcp.tools.bots.client_manager", mgr):
            yield client

    @pytest.mark.asyncio
    async def test_get_bot_info(self, patched):
        full_user = MagicMock()
        full_user.id = 1001
        full_user.about = "A test bot"
        full_user.bot_info = MagicMock()
        full_user.bot_info.description = "Bot description"
        full_user.bot_info.commands = [
            MagicMock(command="start", description="Start the bot"),
        ]

        full_result = MagicMock()
        full_result.full_user = full_user
        full_result.users = [make_user(id=1001, bot=True, username="testbot")]
        patched.return_value = full_result

        result = await bots.get_bot_info("@testbot")
        data = parse_result(result)
        assert data["bot"] is True
        assert data["description"] == "Bot description"
        assert len(data["commands"]) == 1

    @pytest.mark.asyncio
    async def test_get_bot_info_user_not_found(self, patched):
        """Should return error instead of StopIteration."""
        full_user = MagicMock()
        full_user.id = 9999
        full_result = MagicMock()
        full_result.full_user = full_user
        full_result.users = [make_user(id=1001)]  # doesn't match
        patched.return_value = full_result

        result = await bots.get_bot_info("9999")
        data = parse_result(result)
        assert "error" in data

    @pytest.mark.asyncio
    async def test_set_bot_commands(self, patched):
        result = await bots.set_bot_commands([
            {"command": "help", "description": "Get help"},
        ])
        data = parse_result(result)
        assert data["status"] == "commands_set"


# ═══════════════════════════════════════════════════════════════════════════════
#  STICKERS
# ═══════════════════════════════════════════════════════════════════════════════


class TestStickers:

    @pytest.fixture
    def patched(self):
        client = AsyncMock()
        client.get_entity = AsyncMock(return_value=make_user())
        client.get_input_entity = AsyncMock(return_value=MagicMock())
        client.send_file = AsyncMock(return_value=make_message(id=300))
        mgr = MagicMock()
        mgr.get_client = AsyncMock(return_value=client)
        with patch("telegram_mcp.tools.stickers.client_manager", mgr):
            yield client

    @pytest.mark.asyncio
    async def test_get_sticker_sets(self, patched):
        sticker_set = MagicMock()
        sticker_set.id = 1
        sticker_set.title = "Test Pack"
        sticker_set.short_name = "testpack"
        sticker_set.count = 30
        sticker_set.archived = False
        sticker_set.animated = False
        sticker_set.videos = False

        api_result = MagicMock()
        api_result.sets = [sticker_set]
        patched.return_value = api_result

        result = await stickers.get_sticker_sets()
        data = parse_result(result)
        assert data["total"] == 1
        assert data["sticker_sets"][0]["title"] == "Test Pack"

    @pytest.mark.asyncio
    async def test_send_sticker(self, patched):
        result = await stickers.send_sticker("12345", "/tmp/sticker.webp")
        data = parse_result(result)
        assert data["status"] == "sticker_sent"
        patched.send_file.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_gif(self, patched):
        result = await stickers.send_gif("12345", 12345678)
        data = parse_result(result)
        assert data["status"] == "gif_sent"

    @pytest.mark.asyncio
    async def test_search_gifs(self, patched):
        gif_bot = make_user(id=9999, username="gif", bot=True)
        patched.get_entity = AsyncMock(return_value=gif_bot)

        gif_result = MagicMock()
        item = MagicMock()
        item.id = "1"
        item.type = "gif"
        item.document = MagicMock()
        item.document.id = 12345
        item.document.mime_type = "video/mp4"
        item.document.size = 100000
        item.document.attributes = []
        item.title = None
        item.description = None
        gif_result.results = [item]
        patched.return_value = gif_result

        result = await stickers.search_gifs("funny cat")
        data = parse_result(result)
        assert data["query"] == "funny cat"
        assert data["total"] == 1
