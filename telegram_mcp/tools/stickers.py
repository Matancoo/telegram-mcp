"""Sticker and GIF tools."""

import json

from telethon.tl.functions.messages import GetAllStickersRequest, GetInlineBotResultsRequest

from telegram_mcp.client import client_manager


async def get_sticker_sets() -> str:
    """List all installed sticker packs.

    Returns:
        JSON array of sticker set objects with title and count.
    """
    client = await client_manager.get_client()

    result = await client(GetAllStickersRequest(hash=0))

    sticker_sets = []
    for s in result.sets:
        sticker_sets.append({
            "id": s.id,
            "title": s.title,
            "short_name": s.short_name,
            "count": s.count,
            "archived": getattr(s, "archived", False),
            "animated": getattr(s, "animated", False),
            "videos": getattr(s, "videos", False),
        })

    return json.dumps({
        "total": len(sticker_sets),
        "sticker_sets": sticker_sets,
    }, ensure_ascii=False, indent=2)


async def send_sticker(chat_id: str, file_path: str, reply_to: int = 0) -> str:
    """Send a sticker file to a chat.

    Args:
        chat_id: Chat ID (numeric) or username.
        file_path: Path to the sticker file (.webp, .tgs, .webm).
        reply_to: Message ID to reply to (0 for no reply).

    Returns:
        JSON confirmation with sent message details.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    kwargs = {
        "entity": entity_key,
        "file": file_path,
        "force_document": False,
    }
    if reply_to:
        kwargs["reply_to"] = reply_to

    sent = await client.send_file(**kwargs)

    return json.dumps({
        "status": "sticker_sent",
        "message_id": sent.id,
        "chat_id": chat_id,
        "date": sent.date.isoformat() if sent.date else None,
    }, ensure_ascii=False, indent=2)


async def search_gifs(query: str, limit: int = 20) -> str:
    """Search for GIFs using the @gif inline bot.

    Args:
        query: Search query for GIFs.
        limit: Maximum number of results.

    Returns:
        JSON array of GIF results with document IDs and metadata.
    """
    client = await client_manager.get_client()

    # Use the @gif inline bot for searching
    gif_bot = await client.get_entity("@gif")
    result = await client(GetInlineBotResultsRequest(
        bot=gif_bot,
        peer=await client.get_input_entity("me"),
        query=query,
        offset="",
    ))

    gifs = []
    for item in result.results[:limit]:
        gif_info = {
            "id": item.id,
            "type": item.type,
        }
        if hasattr(item, "document") and item.document:
            d = item.document
            gif_info["document_id"] = d.id
            gif_info["mime_type"] = d.mime_type
            gif_info["size_bytes"] = d.size
            for attr in d.attributes:
                attr_name = type(attr).__name__
                if attr_name == "DocumentAttributeVideo":
                    gif_info["duration"] = attr.duration
                    gif_info["width"] = attr.w
                    gif_info["height"] = attr.h
                elif attr_name == "DocumentAttributeFilename":
                    gif_info["filename"] = attr.file_name
        if hasattr(item, "title") and item.title:
            gif_info["title"] = item.title
        if hasattr(item, "description") and item.description:
            gif_info["description"] = item.description
        gifs.append(gif_info)

    return json.dumps({
        "query": query,
        "total": len(gifs),
        "gifs": gifs,
    }, ensure_ascii=False, indent=2)


async def send_gif(chat_id: str, gif_document_id: int, reply_to: int = 0) -> str:
    """Send a GIF by its document ID to a chat.

    Args:
        chat_id: Chat ID (numeric) or username.
        gif_document_id: Document ID of the GIF (from search_gifs results).
        reply_to: Message ID to reply to (0 for no reply).

    Returns:
        JSON confirmation with sent message details.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    kwargs = {
        "entity": entity_key,
        "file": gif_document_id,
    }
    if reply_to:
        kwargs["reply_to"] = reply_to

    sent = await client.send_file(**kwargs)

    return json.dumps({
        "status": "gif_sent",
        "message_id": sent.id,
        "chat_id": chat_id,
        "date": sent.date.isoformat() if sent.date else None,
    }, ensure_ascii=False, indent=2)
