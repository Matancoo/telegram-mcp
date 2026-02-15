"""Reaction management tools (remove_reaction, get_message_reactions)."""

import json

from telethon.tl.functions.messages import (
    GetMessageReactionsListRequest,
    SendReactionRequest,
)

from telegram_mcp.client import client_manager


async def remove_reaction(chat_id: str, message_id: int) -> str:
    """Remove your reaction from a message.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: Message ID to remove the reaction from.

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
        reaction=[],
    ))

    return json.dumps({
        "status": "reaction_removed",
        "chat_id": chat_id,
        "message_id": message_id,
    }, ensure_ascii=False, indent=2)


async def get_message_reactions(
    chat_id: str,
    message_id: int,
    limit: int = 50,
) -> str:
    """Get all reactions on a specific message with who reacted.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: Message ID to get reactions for.
        limit: Maximum number of reactions to return.

    Returns:
        JSON object with reaction details.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    peer = await client.get_input_entity(entity_key)

    result = await client(GetMessageReactionsListRequest(
        peer=peer,
        id=message_id,
        limit=limit,
    ))

    reactions = []
    for reaction in result.reactions:
        reaction_info = {
            "peer_id": reaction.peer_id.user_id if hasattr(reaction.peer_id, "user_id") else str(reaction.peer_id),
            "date": reaction.date.isoformat() if reaction.date else None,
        }
        if hasattr(reaction.reaction, "emoticon"):
            reaction_info["emoji"] = reaction.reaction.emoticon
        elif hasattr(reaction.reaction, "document_id"):
            reaction_info["custom_emoji_id"] = reaction.reaction.document_id
        reactions.append(reaction_info)

    return json.dumps({
        "chat_id": chat_id,
        "message_id": message_id,
        "total": len(reactions),
        "reactions": reactions,
    }, ensure_ascii=False, indent=2)
