"""Chat folder management tools."""

import json

from telethon.tl.functions.messages import (
    GetDialogFiltersRequest,
    UpdateDialogFilterRequest,
    UpdateDialogFiltersOrderRequest,
)
from telethon.tl.types import DialogFilter, DialogFilterDefault

from telegram_mcp.client import client_manager


def _serialize_folder(folder) -> dict:
    """Convert a DialogFilter to a JSON-serializable dict."""
    if isinstance(folder, DialogFilterDefault):
        return {"id": 0, "title": "All Chats", "is_default": True}

    result = {
        "id": folder.id,
        "title": folder.title,
    }

    if hasattr(folder, "emoticon") and folder.emoticon:
        result["emoticon"] = folder.emoticon

    result["include_peers_count"] = len(folder.include_peers) if hasattr(folder, "include_peers") and folder.include_peers else 0
    result["exclude_peers_count"] = len(folder.exclude_peers) if hasattr(folder, "exclude_peers") and folder.exclude_peers else 0
    result["pinned_peers_count"] = len(folder.pinned_peers) if hasattr(folder, "pinned_peers") and folder.pinned_peers else 0

    # Include filter flags
    for flag in ["contacts", "non_contacts", "groups", "broadcasts", "bots", "exclude_muted", "exclude_read", "exclude_archived"]:
        if hasattr(folder, flag):
            result[flag] = getattr(folder, flag)

    return result


async def list_folders() -> str:
    """List all chat folders.

    Returns:
        JSON array of folder objects.
    """
    client = await client_manager.get_client()

    result = await client(GetDialogFiltersRequest())

    folders = []
    for folder in result.filters if hasattr(result, "filters") else result:
        folders.append(_serialize_folder(folder))

    return json.dumps(folders, ensure_ascii=False, indent=2)


async def get_folder(folder_id: int) -> str:
    """Get detailed information about a specific folder.

    Args:
        folder_id: The folder ID to get details for.

    Returns:
        JSON object with folder details including peer lists.
    """
    client = await client_manager.get_client()

    result = await client(GetDialogFiltersRequest())

    filters = result.filters if hasattr(result, "filters") else result
    target = None
    for folder in filters:
        if hasattr(folder, "id") and folder.id == folder_id:
            target = folder
            break

    if target is None:
        return json.dumps({"error": f"Folder {folder_id} not found"})

    info = _serialize_folder(target)

    # Resolve peer names for included/excluded/pinned peers
    if hasattr(target, "include_peers") and target.include_peers:
        include_ids = []
        for peer in target.include_peers:
            if hasattr(peer, "user_id"):
                include_ids.append({"type": "user", "id": peer.user_id})
            elif hasattr(peer, "chat_id"):
                include_ids.append({"type": "chat", "id": peer.chat_id})
            elif hasattr(peer, "channel_id"):
                include_ids.append({"type": "channel", "id": peer.channel_id})
        info["include_peers"] = include_ids

    if hasattr(target, "exclude_peers") and target.exclude_peers:
        exclude_ids = []
        for peer in target.exclude_peers:
            if hasattr(peer, "user_id"):
                exclude_ids.append({"type": "user", "id": peer.user_id})
            elif hasattr(peer, "chat_id"):
                exclude_ids.append({"type": "chat", "id": peer.chat_id})
            elif hasattr(peer, "channel_id"):
                exclude_ids.append({"type": "channel", "id": peer.channel_id})
        info["exclude_peers"] = exclude_ids

    return json.dumps(info, ensure_ascii=False, indent=2)


async def create_folder(
    title: str,
    include_contacts: bool = False,
    include_non_contacts: bool = False,
    include_groups: bool = False,
    include_broadcasts: bool = False,
    include_bots: bool = False,
    exclude_muted: bool = False,
    exclude_read: bool = False,
    exclude_archived: bool = False,
    emoticon: str = "",
) -> str:
    """Create a new chat folder.

    Args:
        title: Folder name.
        include_contacts: Include contacts in this folder.
        include_non_contacts: Include non-contacts.
        include_groups: Include groups.
        include_broadcasts: Include channels.
        include_bots: Include bots.
        exclude_muted: Exclude muted chats.
        exclude_read: Exclude read chats.
        exclude_archived: Exclude archived chats.
        emoticon: Emoji icon for the folder.

    Returns:
        JSON object with the created folder details.
    """
    client = await client_manager.get_client()

    # Get existing folders to determine the next ID
    existing = await client(GetDialogFiltersRequest())
    filters = existing.filters if hasattr(existing, "filters") else existing
    max_id = 1
    for f in filters:
        if hasattr(f, "id") and f.id > max_id:
            max_id = f.id
    new_id = max_id + 1

    new_filter = DialogFilter(
        id=new_id,
        title=title,
        pinned_peers=[],
        include_peers=[],
        exclude_peers=[],
        contacts=include_contacts,
        non_contacts=include_non_contacts,
        groups=include_groups,
        broadcasts=include_broadcasts,
        bots=include_bots,
        exclude_muted=exclude_muted,
        exclude_read=exclude_read,
        exclude_archived=exclude_archived,
        emoticon=emoticon or None,
    )

    await client(UpdateDialogFilterRequest(id=new_id, filter=new_filter))

    return json.dumps({
        "status": "folder_created",
        "id": new_id,
        "title": title,
    }, ensure_ascii=False, indent=2)


async def delete_folder(folder_id: int) -> str:
    """Delete a chat folder.

    Args:
        folder_id: The folder ID to delete.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    await client(UpdateDialogFilterRequest(id=folder_id, filter=None))

    return json.dumps({
        "status": "folder_deleted",
        "folder_id": folder_id,
    })


async def reorder_folders(folder_ids: list[int]) -> str:
    """Reorder chat folders.

    Args:
        folder_ids: List of folder IDs in the desired order.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    await client(UpdateDialogFiltersOrderRequest(order=folder_ids))

    return json.dumps({
        "status": "folders_reordered",
        "order": folder_ids,
    })


async def add_chat_to_folder(folder_id: int, chat_id: str) -> str:
    """Add a chat to a folder.

    Args:
        folder_id: The folder ID to add the chat to.
        chat_id: Chat ID (numeric) or username to add.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    # Get the folder
    existing = await client(GetDialogFiltersRequest())
    filters = existing.filters if hasattr(existing, "filters") else existing
    target = None
    for f in filters:
        if hasattr(f, "id") and f.id == folder_id:
            target = f
            break

    if target is None:
        return json.dumps({"error": f"Folder {folder_id} not found"})

    # Get input peer for the chat
    peer = await client.get_input_entity(entity_key)

    # Add to include_peers
    include_peers = list(target.include_peers) if target.include_peers else []
    include_peers.append(peer)

    # Rebuild the filter with updated peers
    updated_filter = DialogFilter(
        id=target.id,
        title=target.title,
        pinned_peers=target.pinned_peers or [],
        include_peers=include_peers,
        exclude_peers=target.exclude_peers or [],
        contacts=target.contacts,
        non_contacts=target.non_contacts,
        groups=target.groups,
        broadcasts=target.broadcasts,
        bots=target.bots,
        exclude_muted=target.exclude_muted,
        exclude_read=target.exclude_read,
        exclude_archived=target.exclude_archived,
        emoticon=target.emoticon,
    )

    await client(UpdateDialogFilterRequest(id=folder_id, filter=updated_filter))

    return json.dumps({
        "status": "chat_added_to_folder",
        "folder_id": folder_id,
        "chat_id": chat_id,
    })


async def remove_chat_from_folder(folder_id: int, chat_id: str) -> str:
    """Remove a chat from a folder.

    Args:
        folder_id: The folder ID to remove the chat from.
        chat_id: Chat ID (numeric) or username to remove.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    # Get the folder
    existing = await client(GetDialogFiltersRequest())
    filters = existing.filters if hasattr(existing, "filters") else existing
    target = None
    for f in filters:
        if hasattr(f, "id") and f.id == folder_id:
            target = f
            break

    if target is None:
        return json.dumps({"error": f"Folder {folder_id} not found"})

    # Get the entity to match against peers
    entity = await client.get_entity(entity_key)
    target_id = entity.id

    # Filter out the chat from include_peers
    include_peers = []
    for peer in (target.include_peers or []):
        peer_id = None
        if hasattr(peer, "user_id"):
            peer_id = peer.user_id
        elif hasattr(peer, "chat_id"):
            peer_id = peer.chat_id
        elif hasattr(peer, "channel_id"):
            peer_id = peer.channel_id
        if peer_id != target_id:
            include_peers.append(peer)

    updated_filter = DialogFilter(
        id=target.id,
        title=target.title,
        pinned_peers=target.pinned_peers or [],
        include_peers=include_peers,
        exclude_peers=target.exclude_peers or [],
        contacts=target.contacts,
        non_contacts=target.non_contacts,
        groups=target.groups,
        broadcasts=target.broadcasts,
        bots=target.bots,
        exclude_muted=target.exclude_muted,
        exclude_read=target.exclude_read,
        exclude_archived=target.exclude_archived,
        emoticon=target.emoticon,
    )

    await client(UpdateDialogFilterRequest(id=folder_id, filter=updated_filter))

    return json.dumps({
        "status": "chat_removed_from_folder",
        "folder_id": folder_id,
        "chat_id": chat_id,
    })
