"""Telegram MCP Server — FastMCP entry point with all tool definitions."""

from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from telegram_mcp.tools import (
    bots,
    buttons,
    chats,
    contacts,
    drafts,
    folders,
    groups,
    media,
    messages,
    privacy,
    reactions,
    stickers,
    topics,
    user_profile,
)

mcp = FastMCP(name="telegram")

# ─── Chat / Dialog Tools ───────────────────────────────────────────────────────


@mcp.tool
async def list_dialogs(
    limit: Annotated[int, Field(description="Max dialogs to return (0 for all)")] = 50,
    offset_id: Annotated[int, Field(description="Message ID offset for pagination")] = 0,
    folder: Annotated[int | None, Field(description="Folder: 0=main, 1=archived, None=all")] = None,
    ignore_pinned: Annotated[bool, Field(description="Skip pinned dialogs")] = False,
) -> str:
    """List all Telegram conversations (chats, groups, channels) in order of most recent activity."""
    return await chats.list_dialogs(limit, offset_id, folder, ignore_pinned)


@mcp.tool
async def get_chat_info(
    chat_id: Annotated[str, Field(description="Chat ID (numeric), username, or phone number")],
) -> str:
    """Get full metadata for a specific chat, group, or channel."""
    return await chats.get_chat_info(chat_id)


@mcp.tool
async def mute_chat(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
) -> str:
    """Mute notifications for a chat."""
    return await chats.mute_chat(chat_id)


@mcp.tool
async def unmute_chat(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
) -> str:
    """Unmute notifications for a chat."""
    return await chats.unmute_chat(chat_id)


@mcp.tool
async def archive_chat(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
) -> str:
    """Move a chat to the archive folder."""
    return await chats.archive_chat(chat_id)


@mcp.tool
async def unarchive_chat(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
) -> str:
    """Move a chat out of the archive folder."""
    return await chats.unarchive_chat(chat_id)


@mcp.tool
async def edit_chat_photo(
    chat_id: Annotated[str, Field(description="Group/channel ID (numeric) or username")],
    file_path: Annotated[str, Field(description="Absolute path to the photo file")],
) -> str:
    """Set or change the photo of a group or channel."""
    return await chats.edit_chat_photo(chat_id, file_path)


@mcp.tool
async def delete_chat_photo(
    chat_id: Annotated[str, Field(description="Group/channel ID (numeric) or username")],
) -> str:
    """Remove the photo of a group or channel."""
    return await chats.delete_chat_photo(chat_id)


@mcp.tool
async def join_chat_by_link(
    invite_link: Annotated[str, Field(description="Full invite link URL (e.g. https://t.me/+abc123)")],
) -> str:
    """Join a chat using an invite link."""
    return await chats.join_chat_by_link(invite_link)


@mcp.tool
async def search_public_chats(
    query: Annotated[str, Field(description="Search query string")],
    limit: Annotated[int, Field(description="Max results")] = 20,
) -> str:
    """Search for public channels, groups, and users."""
    return await chats.search_public_chats(query, limit)


# ─── Contact Tools ─────────────────────────────────────────────────────────────


@mcp.tool
async def list_contacts() -> str:
    """List all Telegram contacts with name, username, and phone number."""
    return await contacts.list_contacts()


@mcp.tool
async def search_contacts(
    query: Annotated[str, Field(description="Name or username to search for")],
) -> str:
    """Search Telegram contacts and global users by name or username."""
    return await contacts.search_contacts(query)


@mcp.tool
async def get_contact_details(
    user_id: Annotated[str, Field(description="User ID (numeric), username, or phone number")],
) -> str:
    """Get detailed user info including bio, common chats count, and block status."""
    return await contacts.get_contact_details(user_id)


@mcp.tool
async def block_user(
    user_id: Annotated[str, Field(description="User ID or username to block")],
) -> str:
    """Block a Telegram user."""
    return await contacts.block_user(user_id)


@mcp.tool
async def unblock_user(
    user_id: Annotated[str, Field(description="User ID or username to unblock")],
) -> str:
    """Unblock a Telegram user."""
    return await contacts.unblock_user(user_id)


@mcp.tool
async def get_blocklist(
    limit: Annotated[int, Field(description="Max blocked users to return")] = 100,
) -> str:
    """Get list of blocked users."""
    return await contacts.get_blocklist(limit)


@mcp.tool
async def add_contact(
    phone: Annotated[str, Field(description="Phone number with country code (e.g. +1234567890)")] = "",
    username: Annotated[str, Field(description="Username to add (alternative to phone)")] = "",
    first_name: Annotated[str, Field(description="Contact's first name")] = "",
    last_name: Annotated[str, Field(description="Contact's last name")] = "",
) -> str:
    """Add a contact by phone number or username."""
    return await contacts.add_contact(phone, username, first_name, last_name)


@mcp.tool
async def delete_contact(
    user_id: Annotated[str, Field(description="User ID or username of the contact to delete")],
) -> str:
    """Delete a contact from your contacts list."""
    return await contacts.delete_contact(user_id)


@mcp.tool
async def get_contact_ids() -> str:
    """Get numeric IDs of all contacts."""
    return await contacts.get_contact_ids()


@mcp.tool
async def get_direct_chat_by_contact(
    user_id: Annotated[str, Field(description="User ID (numeric) or username")],
) -> str:
    """Find the direct message chat with a specific contact."""
    return await contacts.get_direct_chat_by_contact(user_id)


@mcp.tool
async def get_contact_chats(
    user_id: Annotated[str, Field(description="User ID (numeric) or username")],
) -> str:
    """Get all chats shared with a specific contact."""
    return await contacts.get_contact_chats(user_id)


@mcp.tool
async def get_last_interaction(
    user_id: Annotated[str, Field(description="User ID (numeric) or username")],
) -> str:
    """Get the date and details of the last message exchanged with a contact."""
    return await contacts.get_last_interaction(user_id)


@mcp.tool
async def import_contacts(
    contacts_data: Annotated[list[dict], Field(description="List of contact dicts with 'phone', 'first_name', optional 'last_name'")],
) -> str:
    """Bulk import contacts from a list of phone numbers and names."""
    return await contacts.import_contacts(contacts_data)


@mcp.tool
async def export_contacts() -> str:
    """Export all contacts as a JSON list with full details."""
    return await contacts.export_contacts()


# ─── Message Tools ─────────────────────────────────────────────────────────────


@mcp.tool
async def list_messages(
    chat_id: Annotated[str, Field(description="Chat ID (numeric), username, or phone number")],
    limit: Annotated[int, Field(description="Max messages to return (0 for all)")] = 50,
    offset_id: Annotated[int, Field(description="Message ID offset for pagination")] = 0,
    min_id: Annotated[int, Field(description="Only return messages after this ID")] = 0,
    search: Annotated[str, Field(description="Filter messages by text content")] = "",
    from_user: Annotated[str, Field(description="Filter by sender (ID or username)")] = "",
    reverse: Annotated[bool, Field(description="Return oldest messages first")] = False,
    offset_date: Annotated[str, Field(description="ISO-8601 date — only messages before this date")] = "",
) -> str:
    """Get messages from a chat with pagination, date filtering, and text search."""
    return await messages.list_messages(
        chat_id, limit, offset_id, min_id, search, from_user, reverse, offset_date
    )


@mcp.tool
async def search_messages(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    query: Annotated[str, Field(description="Text to search for")],
    limit: Annotated[int, Field(description="Max results")] = 50,
) -> str:
    """Full-text search for messages within a specific chat."""
    return await messages.search_messages(chat_id, query, limit)


@mcp.tool
async def get_message_context(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Target message ID")],
    before: Annotated[int, Field(description="Messages before target")] = 5,
    after: Annotated[int, Field(description="Messages after target")] = 5,
) -> str:
    """Get messages surrounding a specific message for context."""
    return await messages.get_message_context(chat_id, message_id, before, after)


@mcp.tool
async def send_message(
    chat_id: Annotated[str, Field(description="Chat ID (numeric), username, or phone number")],
    text: Annotated[str, Field(description="Message text (supports Markdown)")],
    reply_to: Annotated[int, Field(description="Message ID to reply to (0 for no reply)")] = 0,
) -> str:
    """Send a text message to a chat, group, or user."""
    return await messages.send_message(chat_id, text, reply_to)


@mcp.tool
async def send_file(
    chat_id: Annotated[str, Field(description="Chat ID (numeric), username, or phone number")],
    file_path: Annotated[str, Field(description="Absolute path to the file to send")],
    caption: Annotated[str, Field(description="Optional caption text")] = "",
    voice_note: Annotated[bool, Field(description="Send as voice message")] = False,
    video_note: Annotated[bool, Field(description="Send as round video note")] = False,
    reply_to: Annotated[int, Field(description="Message ID to reply to (0 for no reply)")] = 0,
) -> str:
    """Send a file, photo, video, or voice note to a chat."""
    return await messages.send_file(chat_id, file_path, caption, voice_note, video_note, reply_to)


@mcp.tool
async def edit_message(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="ID of the message to edit")],
    new_text: Annotated[str, Field(description="New text content")],
) -> str:
    """Edit an existing message you sent."""
    return await messages.edit_message(chat_id, message_id, new_text)


@mcp.tool
async def delete_messages(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_ids: Annotated[list[int], Field(description="List of message IDs to delete")],
    revoke: Annotated[bool, Field(description="Delete for everyone (not just yourself)")] = True,
) -> str:
    """Delete one or more messages from a chat."""
    return await messages.delete_messages(chat_id, message_ids, revoke)


@mcp.tool
async def mark_read(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
) -> str:
    """Mark all messages in a chat as read."""
    return await messages.mark_read(chat_id)


@mcp.tool
async def send_reaction(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Message ID to react to")],
    emoji: Annotated[str, Field(description="Emoji for the reaction (e.g. 👍, ❤️)")],
) -> str:
    """React to a message with an emoji."""
    return await messages.send_reaction(chat_id, message_id, emoji)


@mcp.tool
async def forward_message(
    from_chat_id: Annotated[str, Field(description="Source chat ID (numeric) or username")],
    message_ids: Annotated[list[int], Field(description="List of message IDs to forward")],
    to_chat_id: Annotated[str, Field(description="Destination chat ID (numeric) or username")],
) -> str:
    """Forward one or more messages from one chat to another."""
    return await messages.forward_message(from_chat_id, message_ids, to_chat_id)


@mcp.tool
async def pin_message(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Message ID to pin")],
    notify: Annotated[bool, Field(description="Send notification about the pin")] = False,
) -> str:
    """Pin a message in a chat."""
    return await messages.pin_message(chat_id, message_id, notify)


@mcp.tool
async def unpin_message(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Message ID to unpin (0 for most recent)")] = 0,
) -> str:
    """Unpin a message in a chat."""
    return await messages.unpin_message(chat_id, message_id)


@mcp.tool
async def get_pinned_messages(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    limit: Annotated[int, Field(description="Max pinned messages to return")] = 50,
) -> str:
    """Get all pinned messages in a chat."""
    return await messages.get_pinned_messages(chat_id, limit)


@mcp.tool
async def get_media_info(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Message ID containing the media")],
) -> str:
    """Get detailed media metadata from a message without downloading it."""
    return await messages.get_media_info(chat_id, message_id)


# ─── Media Tools ───────────────────────────────────────────────────────────────


@mcp.tool
async def download_media(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Message ID containing the media")],
    output_dir: Annotated[str, Field(description="Directory to save file (default: downloads/)")] = "",
) -> str:
    """Download media (photo, video, document, voice) from a specific message."""
    return await media.download_media(chat_id, message_id, output_dir)


@mcp.tool
async def download_profile_photo(
    entity_id: Annotated[str, Field(description="User/group/channel ID or username")],
    output_dir: Annotated[str, Field(description="Directory to save photo (default: downloads/)")] = "",
) -> str:
    """Download the profile photo of a user, group, or channel."""
    return await media.download_profile_photo(entity_id, output_dir)


@mcp.tool
async def export_full_chat_history(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    output_dir: Annotated[str, Field(description="Output directory (default: downloads/export_<id>)")] = "",
    include_media: Annotated[bool, Field(description="Download all media files")] = True,
    media_types: Annotated[str, Field(description="Media types: 'all' or comma-separated: photo,video,voice,audio,document,sticker")] = "all",
) -> str:
    """Export complete chat history with all messages and media from the beginning through today.

    WARNING: Can be slow for large chats. Telethon handles rate limits automatically.
    """
    return await media.export_full_chat_history(chat_id, output_dir, include_media, media_types)


# ─── Group / Channel Tools ────────────────────────────────────────────────────


@mcp.tool
async def get_group_participants(
    group_id: Annotated[str, Field(description="Group/supergroup/channel ID or username")],
    limit: Annotated[int, Field(description="Max participants to return")] = 200,
    search: Annotated[str, Field(description="Filter participants by name")] = "",
) -> str:
    """List all members of a group or supergroup with their roles."""
    return await groups.get_group_participants(group_id, limit, search)


@mcp.tool
async def create_group(
    title: Annotated[str, Field(description="Group title/name")],
    user_ids: Annotated[list[str], Field(description="User IDs or usernames for initial members")],
    supergroup: Annotated[bool, Field(description="Create supergroup instead of basic group")] = False,
) -> str:
    """Create a new group or supergroup chat."""
    return await groups.create_group(title, user_ids, supergroup)


@mcp.tool
async def add_group_members(
    group_id: Annotated[str, Field(description="Group/supergroup ID or username")],
    user_ids: Annotated[list[str], Field(description="User IDs or usernames to add")],
) -> str:
    """Add users to a group or supergroup."""
    return await groups.add_group_members(group_id, user_ids)


@mcp.tool
async def remove_group_members(
    group_id: Annotated[str, Field(description="Group/supergroup ID or username")],
    user_ids: Annotated[list[str], Field(description="User IDs or usernames to remove")],
) -> str:
    """Remove users from a group or supergroup."""
    return await groups.remove_group_members(group_id, user_ids)


@mcp.tool
async def promote_to_admin(
    group_id: Annotated[str, Field(description="Supergroup/channel ID or username")],
    user_id: Annotated[str, Field(description="User ID or username to promote")],
    title: Annotated[str, Field(description="Custom admin title")] = "",
) -> str:
    """Promote a user to admin in a supergroup or channel."""
    return await groups.promote_to_admin(group_id, user_id, title)


@mcp.tool
async def demote_admin(
    group_id: Annotated[str, Field(description="Supergroup/channel ID or username")],
    user_id: Annotated[str, Field(description="User ID or username to demote")],
) -> str:
    """Remove admin rights from a user in a supergroup or channel."""
    return await groups.demote_admin(group_id, user_id)


@mcp.tool
async def leave_group(
    group_id: Annotated[str, Field(description="Group/supergroup/channel ID or username")],
) -> str:
    """Leave a group or channel."""
    return await groups.leave_group(group_id)


@mcp.tool
async def update_group(
    group_id: Annotated[str, Field(description="Group/supergroup/channel ID or username")],
    title: Annotated[str, Field(description="New group title (empty to keep current)")] = "",
    about: Annotated[str, Field(description="New description (empty to keep current)")] = "",
) -> str:
    """Update group title and/or description."""
    return await groups.update_group(group_id, title, about)


@mcp.tool
async def subscribe_public_channel(
    channel_id: Annotated[str, Field(description="Channel username (e.g. @channel) or numeric ID")],
) -> str:
    """Join a public channel or supergroup by username or ID."""
    return await groups.subscribe_public_channel(channel_id)


@mcp.tool
async def create_channel(
    title: Annotated[str, Field(description="Channel/supergroup title")],
    about: Annotated[str, Field(description="Channel description")] = "",
    megagroup: Annotated[bool, Field(description="Create supergroup instead of broadcast channel")] = False,
) -> str:
    """Create a new broadcast channel or supergroup."""
    return await groups.create_channel(title, about, megagroup)


@mcp.tool
async def ban_user(
    group_id: Annotated[str, Field(description="Supergroup/channel ID (numeric) or username")],
    user_id: Annotated[str, Field(description="User ID or username to ban")],
) -> str:
    """Ban a user from a supergroup or channel."""
    return await groups.ban_user(group_id, user_id)


@mcp.tool
async def unban_user(
    group_id: Annotated[str, Field(description="Supergroup/channel ID (numeric) or username")],
    user_id: Annotated[str, Field(description="User ID or username to unban")],
) -> str:
    """Unban a user from a supergroup or channel."""
    return await groups.unban_user(group_id, user_id)


@mcp.tool
async def get_admins(
    group_id: Annotated[str, Field(description="Group/supergroup/channel ID (numeric) or username")],
) -> str:
    """List all admins of a group or supergroup."""
    return await groups.get_admins(group_id)


@mcp.tool
async def get_banned_users(
    group_id: Annotated[str, Field(description="Supergroup/channel ID (numeric) or username")],
    limit: Annotated[int, Field(description="Max banned users to return")] = 200,
) -> str:
    """List banned/kicked users from a supergroup or channel."""
    return await groups.get_banned_users(group_id, limit)


@mcp.tool
async def get_invite_link(
    chat_id: Annotated[str, Field(description="Group/channel ID (numeric) or username")],
) -> str:
    """Get the current invite link for a group or channel."""
    return await groups.get_invite_link(chat_id)


@mcp.tool
async def export_chat_invite(
    chat_id: Annotated[str, Field(description="Group/channel ID (numeric) or username")],
    title: Annotated[str, Field(description="Optional title for the invite link")] = "",
    expire_date: Annotated[str, Field(description="Optional ISO-8601 expiration date")] = "",
    usage_limit: Annotated[int, Field(description="Max uses (0 for unlimited)")] = 0,
) -> str:
    """Create a new invite link for a group or channel."""
    return await groups.export_chat_invite(chat_id, title, expire_date, usage_limit)


@mcp.tool
async def import_chat_invite(
    invite_hash: Annotated[str, Field(description="Invite hash (part after t.me/+ or full link)")],
) -> str:
    """Join a chat using an invite link hash."""
    return await groups.import_chat_invite(invite_hash)


@mcp.tool
async def create_poll(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    question: Annotated[str, Field(description="The poll question")],
    answers: Annotated[list[str], Field(description="List of answer options (2-10)")],
    anonymous: Annotated[bool, Field(description="Votes are anonymous")] = True,
    multiple_choice: Annotated[bool, Field(description="Allow multiple answers")] = False,
    quiz_mode: Annotated[bool, Field(description="Quiz with one correct answer")] = False,
    correct_answer_index: Annotated[int, Field(description="0-based index of correct answer (quiz only)")] = -1,
) -> str:
    """Create a poll in a chat."""
    return await groups.create_poll(
        chat_id, question, answers, anonymous, multiple_choice, quiz_mode, correct_answer_index
    )


# ─── User Profile Tools ───────────────────────────────────────────────────────


@mcp.tool
async def get_me() -> str:
    """Get information about the currently logged-in user."""
    return await user_profile.get_me()


@mcp.tool
async def update_profile(
    first_name: Annotated[str, Field(description="New first name (empty to keep current)")] = "",
    last_name: Annotated[str, Field(description="New last name (empty to keep current)")] = "",
    about: Annotated[str, Field(description="New bio/about text (empty to keep current)")] = "",
) -> str:
    """Update your own profile name and/or bio."""
    return await user_profile.update_profile(first_name, last_name, about)


@mcp.tool
async def set_profile_photo(
    file_path: Annotated[str, Field(description="Absolute path to the photo file")],
) -> str:
    """Set your own profile photo."""
    return await user_profile.set_profile_photo(file_path)


@mcp.tool
async def delete_profile_photo() -> str:
    """Delete your current profile photo."""
    return await user_profile.delete_profile_photo()


@mcp.tool
async def get_user_status(
    user_id: Annotated[str, Field(description="User ID (numeric) or username")],
) -> str:
    """Get a user's online status (online, recently, last week, etc.)."""
    return await user_profile.get_user_status(user_id)


@mcp.tool
async def get_user_photos(
    user_id: Annotated[str, Field(description="User ID (numeric) or username")],
    limit: Annotated[int, Field(description="Max photos to return")] = 20,
) -> str:
    """Get a user's profile photos metadata."""
    return await user_profile.get_user_photos(user_id, limit)


@mcp.tool
async def resolve_username(
    username: Annotated[str, Field(description="Username to resolve (with or without @ prefix)")],
) -> str:
    """Resolve a @username to an entity with its full details."""
    return await user_profile.resolve_username(username)


# ─── Reaction Tools ───────────────────────────────────────────────────────────


@mcp.tool
async def remove_reaction(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Message ID to remove reaction from")],
) -> str:
    """Remove your reaction from a message."""
    return await reactions.remove_reaction(chat_id, message_id)


@mcp.tool
async def get_message_reactions(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Message ID to get reactions for")],
    limit: Annotated[int, Field(description="Max reactions to return")] = 50,
) -> str:
    """Get all reactions on a specific message with who reacted."""
    return await reactions.get_message_reactions(chat_id, message_id, limit)


# ─── Draft Tools ──────────────────────────────────────────────────────────────


@mcp.tool
async def save_draft(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message: Annotated[str, Field(description="Draft message text")],
    reply_to_msg_id: Annotated[int, Field(description="Message ID to reply to (0 for no reply)")] = 0,
    no_webpage: Annotated[bool, Field(description="Disable link preview")] = False,
) -> str:
    """Save a message draft in a chat."""
    return await drafts.save_draft(chat_id, message, reply_to_msg_id, no_webpage)


@mcp.tool
async def get_drafts() -> str:
    """Get all saved message drafts across all chats."""
    return await drafts.get_drafts()


@mcp.tool
async def clear_draft(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
) -> str:
    """Clear/delete the draft message in a chat."""
    return await drafts.clear_draft(chat_id)


# ─── Folder Tools ─────────────────────────────────────────────────────────────


@mcp.tool
async def list_folders() -> str:
    """List all chat folders."""
    return await folders.list_folders()


@mcp.tool
async def get_folder(
    folder_id: Annotated[int, Field(description="Folder ID to get details for")],
) -> str:
    """Get detailed information about a specific folder including peers."""
    return await folders.get_folder(folder_id)


@mcp.tool
async def create_folder(
    title: Annotated[str, Field(description="Folder name")],
    include_contacts: Annotated[bool, Field(description="Include contacts")] = False,
    include_non_contacts: Annotated[bool, Field(description="Include non-contacts")] = False,
    include_groups: Annotated[bool, Field(description="Include groups")] = False,
    include_broadcasts: Annotated[bool, Field(description="Include channels")] = False,
    include_bots: Annotated[bool, Field(description="Include bots")] = False,
    exclude_muted: Annotated[bool, Field(description="Exclude muted chats")] = False,
    exclude_read: Annotated[bool, Field(description="Exclude read chats")] = False,
    exclude_archived: Annotated[bool, Field(description="Exclude archived chats")] = False,
    emoticon: Annotated[str, Field(description="Emoji icon for the folder")] = "",
) -> str:
    """Create a new chat folder with filter options."""
    return await folders.create_folder(
        title, include_contacts, include_non_contacts, include_groups,
        include_broadcasts, include_bots, exclude_muted, exclude_read,
        exclude_archived, emoticon,
    )


@mcp.tool
async def delete_folder(
    folder_id: Annotated[int, Field(description="Folder ID to delete")],
) -> str:
    """Delete a chat folder."""
    return await folders.delete_folder(folder_id)


@mcp.tool
async def reorder_folders(
    folder_ids: Annotated[list[int], Field(description="List of folder IDs in desired order")],
) -> str:
    """Reorder chat folders."""
    return await folders.reorder_folders(folder_ids)


@mcp.tool
async def add_chat_to_folder(
    folder_id: Annotated[int, Field(description="Folder ID to add the chat to")],
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username to add")],
) -> str:
    """Add a chat to a folder."""
    return await folders.add_chat_to_folder(folder_id, chat_id)


@mcp.tool
async def remove_chat_from_folder(
    folder_id: Annotated[int, Field(description="Folder ID to remove the chat from")],
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username to remove")],
) -> str:
    """Remove a chat from a folder."""
    return await folders.remove_chat_from_folder(folder_id, chat_id)


# ─── Privacy Tools ─────────────────────────────────────────────────────────────


@mcp.tool
async def get_privacy_settings(
    key: Annotated[str, Field(description="Privacy key: status, phone, profile_photo, forwards, calls, calls_p2p, chat_invite, about")],
) -> str:
    """Get privacy settings for a specific category."""
    return await privacy.get_privacy_settings(key)


@mcp.tool
async def set_privacy_settings(
    key: Annotated[str, Field(description="Privacy key: status, phone, profile_photo, forwards, calls, calls_p2p, chat_invite, about")],
    rule: Annotated[str, Field(description="Privacy rule: allow_all, allow_contacts, or disallow_all")],
) -> str:
    """Update privacy settings for a specific category."""
    return await privacy.set_privacy_settings(key, rule)


# ─── Inline Button Tools ──────────────────────────────────────────────────────


@mcp.tool
async def list_inline_buttons(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Message ID to inspect (0 to search recent)")] = 0,
    limit: Annotated[int, Field(description="Recent messages to search when message_id is 0")] = 20,
) -> str:
    """Inspect inline keyboard buttons on a message."""
    return await buttons.list_inline_buttons(chat_id, message_id, limit)


@mcp.tool
async def press_inline_button(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    message_id: Annotated[int, Field(description="Message ID with buttons (0 to search recent)")] = 0,
    button_text: Annotated[str, Field(description="Exact text of button to press (case-insensitive)")] = "",
    button_index: Annotated[int, Field(description="Zero-based flat index of button (-1 to use text)")] = -1,
) -> str:
    """Press/click an inline button on a message."""
    return await buttons.press_inline_button(chat_id, message_id, button_text, button_index)


# ─── Topics Tools ─────────────────────────────────────────────────────────────


@mcp.tool
async def list_topics(
    group_id: Annotated[str, Field(description="Supergroup ID (numeric) or username")],
    limit: Annotated[int, Field(description="Max topics to return")] = 50,
    search_query: Annotated[str, Field(description="Optional search query")] = "",
    offset_topic: Annotated[int, Field(description="Topic ID offset for pagination")] = 0,
) -> str:
    """List forum topics in a supergroup with forum mode enabled."""
    return await topics.list_topics(group_id, limit, search_query, offset_topic)


# ─── Bot Tools ─────────────────────────────────────────────────────────────────


@mcp.tool
async def get_bot_info(
    bot_id: Annotated[str, Field(description="Bot username (e.g. @BotFather) or numeric ID")],
) -> str:
    """Get detailed information about a Telegram bot including commands."""
    return await bots.get_bot_info(bot_id)


@mcp.tool
async def set_bot_commands(
    commands: Annotated[list[dict], Field(description="List of {command, description} dicts")],
    lang_code: Annotated[str, Field(description="Language code")] = "en",
) -> str:
    """Set bot commands for your own bot."""
    return await bots.set_bot_commands(commands, lang_code)


# ─── Sticker & GIF Tools ──────────────────────────────────────────────────────


@mcp.tool
async def get_sticker_sets() -> str:
    """List all installed sticker packs."""
    return await stickers.get_sticker_sets()


@mcp.tool
async def send_sticker(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    file_path: Annotated[str, Field(description="Path to sticker file (.webp, .tgs, .webm)")],
    reply_to: Annotated[int, Field(description="Message ID to reply to (0 for no reply)")] = 0,
) -> str:
    """Send a sticker file to a chat."""
    return await stickers.send_sticker(chat_id, file_path, reply_to)


@mcp.tool
async def search_gifs(
    query: Annotated[str, Field(description="Search query for GIFs")],
    limit: Annotated[int, Field(description="Max results")] = 20,
) -> str:
    """Search for GIFs."""
    return await stickers.search_gifs(query, limit)


@mcp.tool
async def send_gif(
    chat_id: Annotated[str, Field(description="Chat ID (numeric) or username")],
    gif_document_id: Annotated[int, Field(description="Document ID from search_gifs results")],
    reply_to: Annotated[int, Field(description="Message ID to reply to (0 for no reply)")] = 0,
) -> str:
    """Send a GIF by its document ID to a chat."""
    return await stickers.send_gif(chat_id, gif_document_id, reply_to)


# ─── Server Entry Point ───────────────────────────────────────────────────────


def main():
    """Run the Telegram MCP server (STDIO transport)."""
    mcp.run()


if __name__ == "__main__":
    main()
