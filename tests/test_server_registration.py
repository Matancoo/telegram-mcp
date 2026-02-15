"""Tests that all 89 tools are properly registered in the MCP server."""

from telegram_mcp.server import mcp


EXPECTED_TOOLS = [
    # Chat/Dialog tools (10)
    "list_dialogs", "get_chat_info", "mute_chat", "unmute_chat",
    "archive_chat", "unarchive_chat", "edit_chat_photo", "delete_chat_photo",
    "join_chat_by_link", "search_public_chats",
    # Contact tools (14)
    "list_contacts", "search_contacts", "get_contact_details", "block_user",
    "unblock_user", "get_blocklist", "add_contact", "delete_contact",
    "get_contact_ids", "get_direct_chat_by_contact", "get_contact_chats",
    "get_last_interaction", "import_contacts", "export_contacts",
    # Message tools (14)
    "list_messages", "search_messages", "get_message_context", "send_message",
    "send_file", "edit_message", "delete_messages", "mark_read",
    "send_reaction", "forward_message", "pin_message", "unpin_message",
    "get_pinned_messages", "get_media_info",
    # Media tools (3)
    "download_media", "download_profile_photo", "export_full_chat_history",
    # Group/Channel tools (18)
    "get_group_participants", "create_group", "add_group_members",
    "remove_group_members", "promote_to_admin", "demote_admin", "leave_group",
    "update_group", "subscribe_public_channel", "create_channel", "ban_user",
    "unban_user", "get_admins", "get_banned_users", "get_invite_link",
    "export_chat_invite", "import_chat_invite", "create_poll",
    # User Profile tools (7)
    "get_me", "update_profile", "set_profile_photo", "delete_profile_photo",
    "get_user_status", "get_user_photos", "resolve_username",
    # Reaction tools (2)
    "remove_reaction", "get_message_reactions",
    # Draft tools (3)
    "save_draft", "get_drafts", "clear_draft",
    # Folder tools (7)
    "list_folders", "get_folder", "create_folder", "delete_folder",
    "reorder_folders", "add_chat_to_folder", "remove_chat_from_folder",
    # Privacy tools (2)
    "get_privacy_settings", "set_privacy_settings",
    # Button tools (2)
    "list_inline_buttons", "press_inline_button",
    # Topics tools (1)
    "list_topics",
    # Bot tools (2)
    "get_bot_info", "set_bot_commands",
    # Sticker/GIF tools (4)
    "get_sticker_sets", "send_sticker", "search_gifs", "send_gif",
]


def test_total_tool_count():
    """Verify the total number of registered tools."""
    tools = mcp._tool_manager._tools
    assert len(tools) == 89, f"Expected 89 tools, got {len(tools)}"


def test_all_expected_tools_registered():
    """Every expected tool name should be in the registry."""
    tools = mcp._tool_manager._tools
    registered_names = set(tools.keys())
    expected_names = set(EXPECTED_TOOLS)

    missing = expected_names - registered_names
    assert not missing, f"Missing tools: {missing}"


def test_no_unexpected_tools():
    """No tools should be registered that we don't expect."""
    tools = mcp._tool_manager._tools
    registered_names = set(tools.keys())
    expected_names = set(EXPECTED_TOOLS)

    unexpected = registered_names - expected_names
    assert not unexpected, f"Unexpected tools: {unexpected}"


def test_all_tools_are_async():
    """Every registered tool function should be a coroutine function."""
    import asyncio
    tools = mcp._tool_manager._tools
    for name, tool in tools.items():
        fn = tool.fn
        assert asyncio.iscoroutinefunction(fn), f"Tool {name} is not async"


def test_all_tools_have_descriptions():
    """Every tool should have a non-empty description."""
    tools = mcp._tool_manager._tools
    for name, tool in tools.items():
        assert tool.description, f"Tool {name} has no description"
        assert len(tool.description) > 5, f"Tool {name} description too short: {tool.description!r}"
