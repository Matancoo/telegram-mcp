"""Draft message management tools."""

import json

from telethon.tl.functions.messages import GetAllDraftsRequest, SaveDraftRequest
from telethon.tl.types import InputReplyToMessage

from telegram_mcp.client import client_manager


async def save_draft(
    chat_id: str,
    message: str,
    reply_to_msg_id: int = 0,
    no_webpage: bool = False,
) -> str:
    """Save a message draft in a chat.

    Args:
        chat_id: Chat ID (numeric) or username.
        message: Draft message text.
        reply_to_msg_id: Message ID to reply to (0 for no reply).
        no_webpage: If true, disable link preview in the draft.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    peer = await client.get_input_entity(entity_key)

    kwargs = {
        "peer": peer,
        "message": message,
        "no_webpage": no_webpage,
    }
    if reply_to_msg_id:
        kwargs["reply_to"] = InputReplyToMessage(reply_to_msg_id=reply_to_msg_id)

    await client(SaveDraftRequest(**kwargs))

    return json.dumps({
        "status": "draft_saved",
        "chat_id": chat_id,
        "message": message,
    }, ensure_ascii=False, indent=2)


async def get_drafts() -> str:
    """Get all saved message drafts across all chats.

    Returns:
        JSON array of draft objects with chat and message info.
    """
    client = await client_manager.get_client()

    result = await client(GetAllDraftsRequest())

    drafts = []
    # The result is an Updates object containing UpdateDraftMessage updates
    if hasattr(result, "updates"):
        for update in result.updates:
            if hasattr(update, "draft") and hasattr(update.draft, "message"):
                draft_info = {
                    "message": update.draft.message,
                    "date": update.draft.date.isoformat() if hasattr(update.draft, "date") and update.draft.date else None,
                    "no_webpage": getattr(update.draft, "no_webpage", False),
                }
                if hasattr(update, "peer"):
                    peer = update.peer
                    if hasattr(peer, "user_id"):
                        draft_info["peer_id"] = peer.user_id
                        draft_info["peer_type"] = "user"
                    elif hasattr(peer, "chat_id"):
                        draft_info["peer_id"] = peer.chat_id
                        draft_info["peer_type"] = "chat"
                    elif hasattr(peer, "channel_id"):
                        draft_info["peer_id"] = peer.channel_id
                        draft_info["peer_type"] = "channel"
                if hasattr(update.draft, "reply_to") and update.draft.reply_to:
                    draft_info["reply_to_msg_id"] = getattr(
                        update.draft.reply_to, "reply_to_msg_id", None
                    )
                drafts.append(draft_info)

    return json.dumps({
        "total": len(drafts),
        "drafts": drafts,
    }, ensure_ascii=False, indent=2)


async def clear_draft(chat_id: str) -> str:
    """Clear/delete the draft message in a chat.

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

    await client(SaveDraftRequest(
        peer=peer,
        message="",
    ))

    return json.dumps({
        "status": "draft_cleared",
        "chat_id": chat_id,
    })
