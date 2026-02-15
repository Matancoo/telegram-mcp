"""User profile management tools."""

import json

from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.contacts import ResolveUsernameRequest
from telethon.tl.functions.photos import (
    DeletePhotosRequest,
    GetUserPhotosRequest,
    UploadProfilePhotoRequest,
)
from telethon.tl.types import Channel, InputPhoto, UserStatusEmpty

from telegram_mcp.client import client_manager


def _serialize_user_status(status) -> str:
    """Convert a Telethon UserStatus to a human-readable string."""
    if status is None or isinstance(status, UserStatusEmpty):
        return "unknown"
    status_type = type(status).__name__
    status_map = {
        "UserStatusOnline": "online",
        "UserStatusOffline": "offline",
        "UserStatusRecently": "recently",
        "UserStatusLastWeek": "last_week",
        "UserStatusLastMonth": "last_month",
    }
    return status_map.get(status_type, status_type)


async def get_me() -> str:
    """Get information about the currently logged-in user.

    Returns:
        JSON object with your own user details.
    """
    client = await client_manager.get_client()
    me = await client.get_me()

    return json.dumps({
        "id": me.id,
        "first_name": me.first_name,
        "last_name": me.last_name,
        "username": me.username,
        "phone": me.phone,
        "bot": me.bot,
        "premium": getattr(me, "premium", False),
    }, ensure_ascii=False, indent=2)


async def update_profile(
    first_name: str = "",
    last_name: str = "",
    about: str = "",
) -> str:
    """Update your own profile name and/or bio.

    Args:
        first_name: New first name (empty to keep current).
        last_name: New last name (empty to keep current).
        about: New bio/about text (empty to keep current).

    Returns:
        JSON confirmation with updated fields.
    """
    client = await client_manager.get_client()

    kwargs = {}
    if first_name:
        kwargs["first_name"] = first_name
    if last_name:
        kwargs["last_name"] = last_name
    if about:
        kwargs["about"] = about

    if not kwargs:
        return json.dumps({"error": "No fields to update. Provide first_name, last_name, or about."})

    await client(UpdateProfileRequest(**kwargs))

    return json.dumps({
        "status": "profile_updated",
        **kwargs,
    }, ensure_ascii=False, indent=2)


async def set_profile_photo(file_path: str) -> str:
    """Set your own profile photo.

    Args:
        file_path: Absolute path to the photo file.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    uploaded_file = await client.upload_file(file_path)
    await client(UploadProfilePhotoRequest(file=uploaded_file))

    return json.dumps({
        "status": "profile_photo_set",
        "file_path": file_path,
    }, ensure_ascii=False, indent=2)


async def delete_profile_photo() -> str:
    """Delete your current profile photo.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    # Get current photos
    me = await client.get_me()
    photos = await client(GetUserPhotosRequest(
        user_id=me,
        offset=0,
        max_id=0,
        limit=1,
    ))

    if not photos.photos:
        return json.dumps({"error": "No profile photos to delete"})

    photo = photos.photos[0]
    await client(DeletePhotosRequest(id=[
        InputPhoto(
            id=photo.id,
            access_hash=photo.access_hash,
            file_reference=photo.file_reference,
        )
    ]))

    return json.dumps({"status": "profile_photo_deleted"}, ensure_ascii=False, indent=2)


async def get_user_status(user_id: str) -> str:
    """Get a user's online status.

    Args:
        user_id: User ID (numeric) or username.

    Returns:
        JSON object with the user's status information.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(user_id)
    except ValueError:
        entity_key = user_id

    user = await client.get_entity(entity_key)

    status_str = _serialize_user_status(user.status)
    result = {
        "user_id": user_id,
        "id": user.id,
        "status": status_str,
    }

    # Add last seen time for offline users
    if hasattr(user.status, "was_online") and user.status.was_online:
        result["was_online"] = user.status.was_online.isoformat()

    return json.dumps(result, ensure_ascii=False, indent=2)


async def get_user_photos(user_id: str, limit: int = 20) -> str:
    """Get a user's profile photos.

    Args:
        user_id: User ID (numeric) or username.
        limit: Maximum number of photos to return.

    Returns:
        JSON object with photo metadata.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(user_id)
    except ValueError:
        entity_key = user_id

    user = await client.get_entity(entity_key)
    photos = await client(GetUserPhotosRequest(
        user_id=user,
        offset=0,
        max_id=0,
        limit=limit,
    ))

    photo_list = []
    for photo in photos.photos:
        photo_info = {
            "id": photo.id,
            "date": photo.date.isoformat() if photo.date else None,
            "has_video": getattr(photo, "has_video", False),
        }
        if photo.sizes:
            largest = photo.sizes[-1]
            photo_info["width"] = getattr(largest, "w", None)
            photo_info["height"] = getattr(largest, "h", None)
        photo_list.append(photo_info)

    return json.dumps({
        "user_id": user_id,
        "total": len(photo_list),
        "photos": photo_list,
    }, ensure_ascii=False, indent=2)


async def resolve_username(username: str) -> str:
    """Resolve a @username to an entity with its details.

    Args:
        username: Username to resolve (with or without @ prefix).

    Returns:
        JSON object with the resolved entity details.
    """
    client = await client_manager.get_client()

    # Strip the @ prefix if present
    clean_username = username.lstrip("@")

    result = await client(ResolveUsernameRequest(username=clean_username))

    info = {}
    if result.users:
        user = result.users[0]
        info = {
            "type": "bot" if user.bot else "user",
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "phone": getattr(user, "phone", None),
        }
    elif result.chats:
        chat = result.chats[0]
        info = {
            "id": chat.id,
            "title": getattr(chat, "title", None),
            "username": getattr(chat, "username", None),
        }
        if isinstance(chat, Channel):
            info["type"] = "channel" if chat.broadcast else "supergroup"
        else:
            info["type"] = "group"

    return json.dumps(info, ensure_ascii=False, indent=2)
