"""Message retrieval, search, send, edit, delete, forward, pin, and media info tools."""

import json
from datetime import datetime

from telethon.tl.functions.messages import SendReactionRequest
from telethon.tl.types import InputMessagesFilterPinned, ReactionEmoji

from telegram_mcp.client import client_manager


def _serialize_message(msg) -> dict:
    """Convert a Telethon Message to a JSON-serializable dict."""
    result = {
        "id": msg.id,
        "date": msg.date.isoformat() if msg.date else None,
        "sender_id": msg.sender_id,
        "text": msg.text,
        "reply_to_msg_id": msg.reply_to.reply_to_msg_id if msg.reply_to else None,
        "forward": msg.forward is not None,
        "edit_date": msg.edit_date.isoformat() if msg.edit_date else None,
        "pinned": msg.pinned,
    }

    # Media info
    if msg.media:
        result["has_media"] = True
        media_type = type(msg.media).__name__
        # Simplify common media type names
        type_map = {
            "MessageMediaPhoto": "photo",
            "MessageMediaDocument": "document",
            "MessageMediaWebPage": "webpage",
            "MessageMediaGeo": "geo",
            "MessageMediaContact": "contact",
            "MessageMediaPoll": "poll",
            "MessageMediaVenue": "venue",
            "MessageMediaDice": "dice",
        }
        result["media_type"] = type_map.get(media_type, media_type)

        # Extract document attributes for more detail (voice, video, audio, sticker)
        if media_type == "MessageMediaDocument" and msg.media.document:
            doc = msg.media.document
            result["media_mime_type"] = doc.mime_type
            result["media_size"] = doc.size
            for attr in doc.attributes:
                attr_name = type(attr).__name__
                if attr_name == "DocumentAttributeAudio":
                    result["media_type"] = "voice" if attr.voice else "audio"
                    result["media_duration"] = attr.duration
                elif attr_name == "DocumentAttributeVideo":
                    result["media_type"] = "video_note" if attr.round_message else "video"
                    result["media_duration"] = attr.duration
                elif attr_name == "DocumentAttributeSticker":
                    result["media_type"] = "sticker"
                    result["sticker_emoji"] = attr.alt
                elif attr_name == "DocumentAttributeFilename":
                    result["media_filename"] = attr.file_name
    else:
        result["has_media"] = False

    return result


async def list_messages(
    chat_id: str,
    limit: int = 50,
    offset_id: int = 0,
    min_id: int = 0,
    search: str = "",
    from_user: str = "",
    reverse: bool = False,
    offset_date: str = "",
) -> str:
    """Get messages from a chat with pagination and filtering.

    Args:
        chat_id: Chat ID (numeric), username, or phone number.
        limit: Maximum messages to return (default 50, use 0 for all — careful with large chats).
        offset_id: Message ID to start from (for pagination).
        min_id: Minimum message ID to return (messages after this ID).
        search: Search string to filter messages by text content.
        from_user: Filter messages from a specific user (ID or username).
        reverse: If true, return oldest messages first.
        offset_date: ISO-8601 date string — only return messages before this date.

    Returns:
        JSON object with total count and array of message objects.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    kwargs = {
        "entity": entity_key,
        "limit": None if limit == 0 else limit,
        "offset_id": offset_id,
        "min_id": min_id,
        "reverse": reverse,
    }

    if search:
        kwargs["search"] = search
    if from_user:
        try:
            kwargs["from_user"] = int(from_user)
        except ValueError:
            kwargs["from_user"] = from_user
    if offset_date:
        kwargs["offset_date"] = datetime.fromisoformat(offset_date)

    messages = []
    async for msg in client.iter_messages(**kwargs):
        messages.append(_serialize_message(msg))

    return json.dumps(
        {"total": len(messages), "messages": messages},
        ensure_ascii=False,
        indent=2,
    )


async def search_messages(chat_id: str, query: str, limit: int = 50) -> str:
    """Full-text search within a specific chat.

    Args:
        chat_id: Chat ID (numeric) or username.
        query: Text to search for.
        limit: Maximum results to return.

    Returns:
        JSON object with matching messages.
    """
    return await list_messages(chat_id=chat_id, limit=limit, search=query)


async def get_message_context(
    chat_id: str,
    message_id: int,
    before: int = 5,
    after: int = 5,
) -> str:
    """Get messages surrounding a specific message for context.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: The target message ID.
        before: Number of messages to retrieve before the target.
        after: Number of messages to retrieve after the target.

    Returns:
        JSON object with context messages, target message highlighted.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    # Get messages before (including target)
    before_msgs = []
    async for msg in client.iter_messages(
        entity_key, limit=before + 1, max_id=message_id + 1
    ):
        before_msgs.append(_serialize_message(msg))
    before_msgs.reverse()

    # Get messages after
    after_msgs = []
    async for msg in client.iter_messages(
        entity_key, limit=after, min_id=message_id, reverse=True
    ):
        after_msgs.append(_serialize_message(msg))

    all_messages = before_msgs + after_msgs

    return json.dumps(
        {
            "target_message_id": message_id,
            "messages": all_messages,
        },
        ensure_ascii=False,
        indent=2,
    )


async def send_message(chat_id: str, text: str, reply_to: int = 0) -> str:
    """Send a text message to a chat.

    Args:
        chat_id: Chat ID (numeric), username, or phone number.
        text: Message text to send (supports Markdown).
        reply_to: Message ID to reply to (0 for no reply).

    Returns:
        JSON object with the sent message details.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    kwargs = {"entity": entity_key, "message": text}
    if reply_to:
        kwargs["reply_to"] = reply_to

    sent = await client.send_message(**kwargs)
    return json.dumps(_serialize_message(sent), ensure_ascii=False, indent=2)


async def send_file(
    chat_id: str,
    file_path: str,
    caption: str = "",
    voice_note: bool = False,
    video_note: bool = False,
    reply_to: int = 0,
) -> str:
    """Send a file, photo, video, or voice note to a chat.

    Args:
        chat_id: Chat ID (numeric), username, or phone number.
        file_path: Absolute path to the file to send.
        caption: Optional caption text.
        voice_note: If true, send as a voice message.
        video_note: If true, send as a round video note.
        reply_to: Message ID to reply to (0 for no reply).

    Returns:
        JSON object with the sent message details.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    kwargs = {
        "entity": entity_key,
        "file": file_path,
        "voice_note": voice_note,
        "video_note": video_note,
    }
    if caption:
        kwargs["caption"] = caption
    if reply_to:
        kwargs["reply_to"] = reply_to

    sent = await client.send_file(**kwargs)
    return json.dumps(_serialize_message(sent), ensure_ascii=False, indent=2)


async def edit_message(chat_id: str, message_id: int, new_text: str) -> str:
    """Edit an existing message.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: ID of the message to edit.
        new_text: New text content.

    Returns:
        JSON object with the edited message details.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    edited = await client.edit_message(entity_key, message_id, new_text)
    return json.dumps(_serialize_message(edited), ensure_ascii=False, indent=2)


async def delete_messages(chat_id: str, message_ids: list[int], revoke: bool = True) -> str:
    """Delete one or more messages.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_ids: List of message IDs to delete.
        revoke: If true, delete for everyone (not just yourself).

    Returns:
        JSON confirmation with count of deleted messages.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    result = await client.delete_messages(entity_key, message_ids, revoke=revoke)
    return json.dumps({
        "status": "deleted",
        "deleted_count": len(message_ids),
        "affected_messages": result[0].pts_count if result else 0,
    })


async def mark_read(chat_id: str) -> str:
    """Mark all messages in a chat as read.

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

    await client.send_read_acknowledge(entity_key)
    return json.dumps({"status": "marked_read", "chat_id": chat_id})


async def send_reaction(chat_id: str, message_id: int, emoji: str) -> str:
    """React to a message with an emoji.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: Message ID to react to.
        emoji: Emoji character for the reaction (e.g. "👍", "❤️").

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    peer = await client.get_input_entity(entity_key)

    await client(SendReactionRequest(
        peer=peer,
        msg_id=message_id,
        reaction=[ReactionEmoji(emoticon=emoji)],
    ))

    return json.dumps({
        "status": "reaction_sent",
        "chat_id": chat_id,
        "message_id": message_id,
        "emoji": emoji,
    })


async def forward_message(
    from_chat_id: str,
    message_ids: list[int],
    to_chat_id: str,
) -> str:
    """Forward one or more messages from one chat to another.

    Args:
        from_chat_id: Source chat ID (numeric) or username.
        message_ids: List of message IDs to forward.
        to_chat_id: Destination chat ID (numeric) or username.

    Returns:
        JSON confirmation with forwarded message details.
    """
    client = await client_manager.get_client()

    try:
        from_key = int(from_chat_id)
    except ValueError:
        from_key = from_chat_id

    try:
        to_key = int(to_chat_id)
    except ValueError:
        to_key = to_chat_id

    result = await client.forward_messages(to_key, message_ids, from_key)

    forwarded = []
    if not isinstance(result, list):
        result = [result]
    for msg in result:
        forwarded.append(_serialize_message(msg))

    return json.dumps({
        "status": "forwarded",
        "from_chat_id": from_chat_id,
        "to_chat_id": to_chat_id,
        "forwarded_count": len(forwarded),
        "messages": forwarded,
    }, ensure_ascii=False, indent=2)


async def pin_message(chat_id: str, message_id: int, notify: bool = False) -> str:
    """Pin a message in a chat.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: ID of the message to pin.
        notify: If true, send notification to all members about the pin.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    await client.pin_message(entity_key, message_id, notify=notify)

    return json.dumps({
        "status": "pinned",
        "chat_id": chat_id,
        "message_id": message_id,
    })


async def unpin_message(chat_id: str, message_id: int = 0) -> str:
    """Unpin a message in a chat.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: ID of the message to unpin (0 to unpin the most recent pinned message).

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    await client.unpin_message(entity_key, message_id if message_id else None)

    return json.dumps({
        "status": "unpinned",
        "chat_id": chat_id,
        "message_id": message_id,
    })


async def get_pinned_messages(chat_id: str, limit: int = 50) -> str:
    """Get all pinned messages in a chat.

    Args:
        chat_id: Chat ID (numeric) or username.
        limit: Maximum number of pinned messages to return.

    Returns:
        JSON object with array of pinned messages.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    messages = []
    async for msg in client.iter_messages(
        entity_key, limit=limit, filter=InputMessagesFilterPinned
    ):
        messages.append(_serialize_message(msg))

    return json.dumps(
        {"total": len(messages), "messages": messages},
        ensure_ascii=False,
        indent=2,
    )


async def get_media_info(chat_id: str, message_id: int) -> str:
    """Get detailed media metadata from a message without downloading it.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: Message ID containing the media.

    Returns:
        JSON object with detailed media information.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    message = await client.get_messages(entity_key, ids=message_id)
    if not message:
        return json.dumps({"error": f"Message {message_id} not found"})

    if not message.media:
        return json.dumps({"error": f"Message {message_id} has no media"})

    media = message.media
    media_type = type(media).__name__

    info = {
        "message_id": message_id,
        "chat_id": chat_id,
        "media_class": media_type,
    }

    if media_type == "MessageMediaPhoto" and media.photo:
        photo = media.photo
        info["type"] = "photo"
        info["photo_id"] = photo.id
        info["date"] = photo.date.isoformat() if photo.date else None
        if photo.sizes:
            largest = photo.sizes[-1]
            info["width"] = getattr(largest, "w", None)
            info["height"] = getattr(largest, "h", None)
    elif media_type == "MessageMediaDocument" and media.document:
        doc = media.document
        info["type"] = "document"
        info["document_id"] = doc.id
        info["mime_type"] = doc.mime_type
        info["size_bytes"] = doc.size
        info["date"] = doc.date.isoformat() if doc.date else None
        for attr in doc.attributes:
            attr_name = type(attr).__name__
            if attr_name == "DocumentAttributeFilename":
                info["filename"] = attr.file_name
            elif attr_name == "DocumentAttributeAudio":
                info["type"] = "voice" if attr.voice else "audio"
                info["duration_seconds"] = attr.duration
                info["title"] = getattr(attr, "title", None)
                info["performer"] = getattr(attr, "performer", None)
            elif attr_name == "DocumentAttributeVideo":
                info["type"] = "video_note" if attr.round_message else "video"
                info["duration_seconds"] = attr.duration
                info["width"] = attr.w
                info["height"] = attr.h
            elif attr_name == "DocumentAttributeSticker":
                info["type"] = "sticker"
                info["sticker_emoji"] = attr.alt
                info["sticker_set"] = str(attr.stickerset) if attr.stickerset else None
            elif attr_name == "DocumentAttributeAnimated":
                info["animated"] = True
    elif media_type == "MessageMediaWebPage" and media.webpage:
        wp = media.webpage
        info["type"] = "webpage"
        info["url"] = getattr(wp, "url", None)
        info["display_url"] = getattr(wp, "display_url", None)
        info["site_name"] = getattr(wp, "site_name", None)
        info["title"] = getattr(wp, "title", None)
        info["description"] = getattr(wp, "description", None)
    elif media_type == "MessageMediaGeo" and media.geo:
        info["type"] = "geo"
        info["latitude"] = media.geo.lat
        info["longitude"] = media.geo.long
    elif media_type == "MessageMediaContact":
        info["type"] = "contact"
        info["phone_number"] = media.phone_number
        info["first_name"] = media.first_name
        info["last_name"] = media.last_name
        info["vcard"] = media.vcard
    elif media_type == "MessageMediaPoll":
        info["type"] = "poll"
        poll = media.poll
        info["question"] = poll.question
        info["closed"] = poll.closed
        info["answers"] = [
            {"text": a.text, "option": a.option.hex()} for a in poll.answers
        ]
    else:
        info["type"] = media_type

    return json.dumps(info, ensure_ascii=False, indent=2)
