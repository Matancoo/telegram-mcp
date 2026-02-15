"""Contact listing, search, import/export, and management tools."""

import json

from telethon.tl.functions.contacts import (
    AddContactRequest,
    BlockRequest,
    DeleteContactsRequest,
    GetBlockedRequest,
    GetContactIDsRequest,
    ImportContactsRequest,
    ResolveUsernameRequest,
    SearchRequest,
    UnblockRequest,
)
from telethon.tl.functions.messages import GetCommonChatsRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import Channel, Chat, InputPhoneContact

from telegram_mcp.client import client_manager


async def list_contacts() -> str:
    """List all Telegram contacts.

    Returns:
        JSON array of contact objects with id, first_name, last_name, username, phone.
    """
    client = await client_manager.get_client()
    contacts_result = await client.get_contacts()

    contacts = []
    for user in contacts_result:
        contacts.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "phone": user.phone,
            "bot": user.bot,
        })

    return json.dumps(contacts, ensure_ascii=False, indent=2)


async def search_contacts(query: str) -> str:
    """Search contacts by name or username.

    Args:
        query: Search string to match against contact names and usernames.

    Returns:
        JSON array of matching contact objects.
    """
    client = await client_manager.get_client()
    result = await client(SearchRequest(q=query, limit=50))

    contacts = []
    for user in result.users:
        contacts.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "phone": getattr(user, "phone", None),
            "bot": user.bot,
        })

    return json.dumps(contacts, ensure_ascii=False, indent=2)


async def get_contact_details(user_id: str) -> str:
    """Get detailed information about a specific user.

    Args:
        user_id: User ID (numeric), username (@username), or phone number.

    Returns:
        JSON object with detailed user info including bio, photo, common chats count.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(user_id)
    except ValueError:
        entity_key = user_id

    full_user_result = await client(GetFullUserRequest(entity_key))
    full_user = full_user_result.full_user
    user = next((u for u in full_user_result.users if u.id == full_user.id), None)
    if user is None:
        return json.dumps({"error": f"User {user_id} not found in response"})

    info = {
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "username": user.username,
        "phone": user.phone,
        "bot": user.bot,
        "verified": user.verified,
        "about": full_user.about,
        "common_chats_count": full_user.common_chats_count,
        "blocked": full_user.blocked,
        "has_photo": full_user.profile_photo is not None,
    }

    return json.dumps(info, ensure_ascii=False, indent=2)


async def block_user(user_id: str) -> str:
    """Block a user.

    Args:
        user_id: User ID (numeric) or username to block.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()
    try:
        entity_key = int(user_id)
    except ValueError:
        entity_key = user_id
    entity = await client.get_input_entity(entity_key)
    await client(BlockRequest(id=entity))
    return json.dumps({"status": "blocked", "user_id": user_id})


async def unblock_user(user_id: str) -> str:
    """Unblock a user.

    Args:
        user_id: User ID (numeric) or username to unblock.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()
    try:
        entity_key = int(user_id)
    except ValueError:
        entity_key = user_id
    entity = await client.get_input_entity(entity_key)
    await client(UnblockRequest(id=entity))
    return json.dumps({"status": "unblocked", "user_id": user_id})


async def get_blocklist(limit: int = 100) -> str:
    """Get list of blocked users.

    Args:
        limit: Maximum number of blocked users to return.

    Returns:
        JSON array of blocked user objects.
    """
    client = await client_manager.get_client()
    result = await client(GetBlockedRequest(offset=0, limit=limit))

    blocked = []
    for user in result.users:
        blocked.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
        })

    return json.dumps(blocked, ensure_ascii=False, indent=2)


async def add_contact(
    phone: str = "",
    username: str = "",
    first_name: str = "",
    last_name: str = "",
) -> str:
    """Add a contact by phone number or username.

    Args:
        phone: Phone number (with country code, e.g. +1234567890).
        username: Username to add (alternative to phone).
        first_name: Contact's first name.
        last_name: Contact's last name.

    Returns:
        JSON confirmation with added contact info.
    """
    client = await client_manager.get_client()

    if username:
        clean_username = username.lstrip("@")
        resolved = await client(ResolveUsernameRequest(username=clean_username))
        if resolved.users:
            user = resolved.users[0]
            await client(AddContactRequest(
                id=user,
                first_name=first_name or user.first_name or "",
                last_name=last_name or user.last_name or "",
                phone=user.phone or "",
                add_phone_privacy_exception=False,
            ))
            return json.dumps({
                "status": "contact_added",
                "id": user.id,
                "username": user.username,
                "first_name": first_name or user.first_name,
            }, ensure_ascii=False, indent=2)
        return json.dumps({"error": f"Username @{clean_username} not found"})

    if phone:
        result = await client(ImportContactsRequest(
            contacts=[InputPhoneContact(
                client_id=0,
                phone=phone,
                first_name=first_name,
                last_name=last_name,
            )]
        ))
        if result.users:
            user = result.users[0]
            return json.dumps({
                "status": "contact_added",
                "id": user.id,
                "first_name": first_name,
                "phone": phone,
            }, ensure_ascii=False, indent=2)
        return json.dumps({"error": "Could not add contact. User may not be on Telegram."})

    return json.dumps({"error": "Provide either phone or username"})


async def delete_contact(user_id: str) -> str:
    """Delete a contact.

    Args:
        user_id: User ID (numeric) or username of the contact to delete.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(user_id)
    except ValueError:
        entity_key = user_id

    user = await client.get_entity(entity_key)
    await client(DeleteContactsRequest(id=[user]))

    return json.dumps({
        "status": "contact_deleted",
        "user_id": user_id,
    })


async def get_contact_ids() -> str:
    """Get numeric IDs of all contacts.

    Returns:
        JSON array of contact IDs.
    """
    client = await client_manager.get_client()
    result = await client(GetContactIDsRequest(hash=0))

    return json.dumps({
        "total": len(result),
        "contact_ids": list(result),
    }, ensure_ascii=False, indent=2)


async def get_direct_chat_by_contact(user_id: str) -> str:
    """Find the direct message chat with a specific contact.

    Args:
        user_id: User ID (numeric) or username.

    Returns:
        JSON object with the DM chat details and last message.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(user_id)
    except ValueError:
        entity_key = user_id

    entity = await client.get_entity(entity_key)

    # Get the most recent messages from the DM
    messages = await client.get_messages(entity, limit=1)

    result = {
        "user_id": user_id,
        "id": entity.id,
        "first_name": getattr(entity, "first_name", None),
        "last_name": getattr(entity, "last_name", None),
        "username": getattr(entity, "username", None),
    }

    if messages:
        msg = messages[0]
        result["last_message"] = {
            "id": msg.id,
            "date": msg.date.isoformat() if msg.date else None,
            "text": msg.text,
            "sender_id": msg.sender_id,
        }
    else:
        result["last_message"] = None

    return json.dumps(result, ensure_ascii=False, indent=2)


async def get_contact_chats(user_id: str) -> str:
    """Get all chats shared with a specific contact.

    Args:
        user_id: User ID (numeric) or username.

    Returns:
        JSON array of common chat objects.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(user_id)
    except ValueError:
        entity_key = user_id

    user = await client.get_entity(entity_key)
    result = await client(GetCommonChatsRequest(
        user_id=user,
        max_id=0,
        limit=100,
    ))

    chats = []
    for chat in result.chats:
        chat_info = {
            "id": chat.id,
            "title": getattr(chat, "title", None),
        }
        if isinstance(chat, Channel):
            chat_info["type"] = "channel" if chat.broadcast else "supergroup"
        elif isinstance(chat, Chat):
            chat_info["type"] = "group"
        chats.append(chat_info)

    return json.dumps(chats, ensure_ascii=False, indent=2)


async def get_last_interaction(user_id: str) -> str:
    """Get the date of the last message exchanged with a contact.

    Args:
        user_id: User ID (numeric) or username.

    Returns:
        JSON object with last interaction details.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(user_id)
    except ValueError:
        entity_key = user_id

    messages = await client.get_messages(entity_key, limit=1)

    if messages:
        msg = messages[0]
        return json.dumps({
            "user_id": user_id,
            "last_message_id": msg.id,
            "last_message_date": msg.date.isoformat() if msg.date else None,
            "last_message_text": msg.text,
            "sender_id": msg.sender_id,
        }, ensure_ascii=False, indent=2)

    return json.dumps({
        "user_id": user_id,
        "last_message_id": None,
        "last_message_date": None,
    })


async def import_contacts(contacts_data: list[dict]) -> str:
    """Bulk import contacts from a list.

    Args:
        contacts_data: List of contact dicts, each with 'phone', 'first_name', and optionally 'last_name'.

    Returns:
        JSON object with import results.
    """
    client = await client_manager.get_client()

    input_contacts = []
    for i, contact in enumerate(contacts_data):
        input_contacts.append(InputPhoneContact(
            client_id=i,
            phone=contact.get("phone", ""),
            first_name=contact.get("first_name", ""),
            last_name=contact.get("last_name", ""),
        ))

    result = await client(ImportContactsRequest(contacts=input_contacts))

    imported_users = []
    for user in result.users:
        imported_users.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "phone": user.phone,
        })

    return json.dumps({
        "status": "import_complete",
        "imported_count": len(result.imported),
        "retry_contacts": len(result.retry_contacts),
        "users": imported_users,
    }, ensure_ascii=False, indent=2)


async def export_contacts() -> str:
    """Export all contacts as a JSON list.

    Returns:
        JSON array of all contacts with full details.
    """
    client = await client_manager.get_client()
    contacts_result = await client.get_contacts()

    contacts_list = []
    for user in contacts_result:
        contacts_list.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "phone": user.phone,
            "bot": user.bot,
        })

    return json.dumps({
        "total": len(contacts_list),
        "contacts": contacts_list,
    }, ensure_ascii=False, indent=2)
