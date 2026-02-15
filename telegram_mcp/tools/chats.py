"""Chat/dialog listing, metadata, and management tools."""

import json
from datetime import datetime

from telethon.tl.functions.account import UpdateNotifySettingsRequest
from telethon.tl.functions.channels import EditPhotoRequest as ChannelEditPhotoRequest
from telethon.tl.functions.contacts import SearchRequest as ContactsSearchRequest
from telethon.tl.functions.folders import EditPeerFoldersRequest
from telethon.tl.functions.messages import (
    EditChatPhotoRequest,
    ImportChatInviteRequest,
)
from telethon.tl.types import (
    Channel,
    Chat,
    InputChatPhotoEmpty,
    InputChatUploadedPhoto,
    InputFolderPeer,
    InputNotifyPeer,
    InputPeerNotifySettings,
    User,
)

from telegram_mcp.client import client_manager


def _entity_type_label(entity) -> str:
    """Return a human-readable type label for a dialog entity."""
    if isinstance(entity, User):
        return "bot" if entity.bot else "user"
    if isinstance(entity, Channel):
        return "channel" if entity.broadcast else "supergroup"
    if isinstance(entity, Chat):
        return "group"
    return "unknown"


def _serialize_datetime(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


async def list_dialogs(
    limit: int = 50,
    offset_id: int = 0,
    folder: int | None = None,
    ignore_pinned: bool = False,
) -> str:
    """List all Telegram conversations (chats, groups, channels).

    Args:
        limit: Maximum number of dialogs to return (default 50, use 0 for all).
        offset_id: Message ID offset for pagination.
        folder: Folder ID to filter (0 = main, 1 = archived, None = all).
        ignore_pinned: If true, skip pinned dialogs.

    Returns:
        JSON array of dialog objects with id, name, type, unread_count, last_message_date.
    """
    client = await client_manager.get_client()

    effective_limit = None if limit == 0 else limit
    kwargs = {
        "limit": effective_limit,
        "offset_id": offset_id,
        "ignore_pinned": ignore_pinned,
    }
    if folder is not None:
        kwargs["folder"] = folder

    dialogs = []
    async for dialog in client.iter_dialogs(**kwargs):
        dialogs.append({
            "id": dialog.id,
            "name": dialog.name,
            "type": _entity_type_label(dialog.entity),
            "unread_count": dialog.unread_count,
            "last_message_date": _serialize_datetime(dialog.date),
            "pinned": dialog.pinned,
            "archived": dialog.archived,
        })

    return json.dumps(dialogs, ensure_ascii=False, indent=2)


async def get_chat_info(chat_id: str) -> str:
    """Get full metadata for a chat, group, or channel.

    Args:
        chat_id: Chat ID (numeric), username (@username), or phone number.

    Returns:
        JSON object with detailed chat information.
    """
    client = await client_manager.get_client()

    # Resolve entity — accepts int ID, username, or phone
    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    entity = await client.get_entity(entity_key)

    info = {"id": entity.id}

    if isinstance(entity, User):
        info.update({
            "type": "bot" if entity.bot else "user",
            "first_name": entity.first_name,
            "last_name": entity.last_name,
            "username": entity.username,
            "phone": entity.phone,
            "bot": entity.bot,
            "verified": entity.verified,
            "restricted": entity.restricted,
        })
    elif isinstance(entity, Channel):
        info.update({
            "type": "channel" if entity.broadcast else "supergroup",
            "title": entity.title,
            "username": entity.username,
            "participants_count": getattr(entity, "participants_count", None),
            "verified": entity.verified,
            "restricted": entity.restricted,
            "megagroup": entity.megagroup,
            "date": _serialize_datetime(entity.date),
        })
    elif isinstance(entity, Chat):
        info.update({
            "type": "group",
            "title": entity.title,
            "participants_count": entity.participants_count,
            "date": _serialize_datetime(entity.date),
        })

    return json.dumps(info, ensure_ascii=False, indent=2)


async def mute_chat(chat_id: str) -> str:
    """Mute notifications for a chat.

    Args:
        chat_id: Chat ID (numeric) or username.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    peer = await client.get_input_entity(entity_key)

    await client(UpdateNotifySettingsRequest(
        peer=InputNotifyPeer(peer=peer),
        settings=InputPeerNotifySettings(mute_until=2**31 - 1),
    ))

    return json.dumps({"status": "muted", "chat_id": chat_id})


async def unmute_chat(chat_id: str) -> str:
    """Unmute notifications for a chat.

    Args:
        chat_id: Chat ID (numeric) or username.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    peer = await client.get_input_entity(entity_key)

    await client(UpdateNotifySettingsRequest(
        peer=InputNotifyPeer(peer=peer),
        settings=InputPeerNotifySettings(mute_until=0),
    ))

    return json.dumps({"status": "unmuted", "chat_id": chat_id})


async def archive_chat(chat_id: str) -> str:
    """Move a chat to the archive folder.

    Args:
        chat_id: Chat ID (numeric) or username.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    peer = await client.get_input_entity(entity_key)

    await client(EditPeerFoldersRequest(
        folder_peers=[InputFolderPeer(peer=peer, folder_id=1)],
    ))

    return json.dumps({"status": "archived", "chat_id": chat_id})


async def unarchive_chat(chat_id: str) -> str:
    """Move a chat out of the archive folder.

    Args:
        chat_id: Chat ID (numeric) or username.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    peer = await client.get_input_entity(entity_key)

    await client(EditPeerFoldersRequest(
        folder_peers=[InputFolderPeer(peer=peer, folder_id=0)],
    ))

    return json.dumps({"status": "unarchived", "chat_id": chat_id})


async def edit_chat_photo(chat_id: str, file_path: str) -> str:
    """Set or change the photo of a group or channel.

    Args:
        chat_id: Group/channel ID (numeric) or username.
        file_path: Absolute path to the photo file.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    entity = await client.get_entity(entity_key)
    uploaded_file = await client.upload_file(file_path)
    photo = InputChatUploadedPhoto(file=uploaded_file)

    if isinstance(entity, Channel):
        await client(ChannelEditPhotoRequest(channel=entity, photo=photo))
    elif isinstance(entity, Chat):
        await client(EditChatPhotoRequest(chat_id=entity.id, photo=photo))

    return json.dumps({
        "status": "photo_updated",
        "chat_id": chat_id,
        "file_path": file_path,
    })


async def delete_chat_photo(chat_id: str) -> str:
    """Remove the photo of a group or channel.

    Args:
        chat_id: Group/channel ID (numeric) or username.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    entity = await client.get_entity(entity_key)

    if isinstance(entity, Channel):
        await client(ChannelEditPhotoRequest(channel=entity, photo=InputChatPhotoEmpty()))
    elif isinstance(entity, Chat):
        await client(EditChatPhotoRequest(chat_id=entity.id, photo=InputChatPhotoEmpty()))

    return json.dumps({"status": "photo_deleted", "chat_id": chat_id})


async def join_chat_by_link(invite_link: str) -> str:
    """Join a chat using a full invite link (e.g. https://t.me/+abc123).

    Args:
        invite_link: Full invite link URL.

    Returns:
        JSON object with the joined chat details.
    """
    client = await client_manager.get_client()

    # Extract hash from the invite link
    hash_part = invite_link
    for prefix in ["https://t.me/+", "https://t.me/joinchat/", "t.me/+", "t.me/joinchat/"]:
        if hash_part.startswith(prefix):
            hash_part = hash_part[len(prefix):]
            break

    result = await client(ImportChatInviteRequest(hash=hash_part))
    chat = result.chats[0] if result.chats else None

    info = {"status": "joined", "invite_link": invite_link}
    if chat:
        info["chat_id"] = chat.id
        info["title"] = getattr(chat, "title", None)

    return json.dumps(info, ensure_ascii=False, indent=2)


async def search_public_chats(query: str, limit: int = 20) -> str:
    """Search for public channels and groups.

    Args:
        query: Search query string.
        limit: Maximum number of results.

    Returns:
        JSON array of matching public chats.
    """
    client = await client_manager.get_client()

    result = await client(ContactsSearchRequest(q=query, limit=limit))

    chats_list = []
    for chat in result.chats:
        chat_info = {"id": chat.id}
        if isinstance(chat, Channel):
            chat_info["title"] = chat.title
            chat_info["username"] = chat.username
            chat_info["type"] = "channel" if chat.broadcast else "supergroup"
            chat_info["participants_count"] = getattr(chat, "participants_count", None)
        elif isinstance(chat, Chat):
            chat_info["title"] = chat.title
            chat_info["type"] = "group"
            chat_info["participants_count"] = chat.participants_count

        chats_list.append(chat_info)

    for user in result.users:
        chats_list.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "type": "bot" if user.bot else "user",
        })

    return json.dumps(chats_list, ensure_ascii=False, indent=2)
