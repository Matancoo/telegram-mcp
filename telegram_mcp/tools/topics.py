"""Forum topics tools.

Note: Telethon 1.42.0 (latest) does not expose GetForumTopicsRequest.
We use GetFullChannelRequest to verify forum status and iter_messages to
discover topic threads by their reply_to_top_id headers.
"""

import json

from telethon.tl.functions.channels import GetFullChannelRequest

from telegram_mcp.client import client_manager


async def list_topics(
    group_id: str,
    limit: int = 50,
    search_query: str = "",
    offset_topic: int = 0,
) -> str:
    """List forum topics in a supergroup with forum mode enabled.

    Discovers topics by scanning recent messages for unique reply_to_top_id
    values (each top_id corresponds to a forum topic thread).

    Args:
        group_id: Supergroup ID (numeric) or username.
        limit: Maximum number of topics to return.
        search_query: Optional search query to filter topics by title.
        offset_topic: Topic ID offset for pagination (skip topics with id <= this).

    Returns:
        JSON object with topic list.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    entity = await client.get_entity(entity_key)

    is_forum = getattr(entity, "forum", False)
    if not is_forum:
        return json.dumps({
            "error": "This group does not have forum/topics enabled",
            "group_id": group_id,
        }, ensure_ascii=False, indent=2)

    # Scan messages to discover topic thread IDs
    seen_topic_ids: set[int] = set()
    topics = []

    # Iterate recent messages — each forum reply has reply_to.reply_to_top_id
    # pointing to the topic's root message. Topic root messages have id == top_id.
    scan_limit = max(limit * 20, 500)  # scan enough messages to find topics
    async for msg in client.iter_messages(entity, limit=scan_limit):
        top_id = None
        if msg.reply_to and hasattr(msg.reply_to, "reply_to_top_id") and msg.reply_to.reply_to_top_id:
            top_id = msg.reply_to.reply_to_top_id
        elif msg.reply_to and hasattr(msg.reply_to, "forum_topic") and msg.reply_to.forum_topic:
            top_id = msg.id

        if top_id is None or top_id in seen_topic_ids:
            continue

        if offset_topic and top_id <= offset_topic:
            continue

        seen_topic_ids.add(top_id)

        # Try to fetch the topic root message for its title/action
        root_msg = await client.get_messages(entity, ids=top_id)
        topic_title = None
        if root_msg and root_msg.action:
            action = root_msg.action
            topic_title = getattr(action, "title", None)

        if search_query and topic_title:
            if search_query.lower() not in topic_title.lower():
                continue

        topics.append({
            "id": top_id,
            "title": topic_title or f"Topic #{top_id}",
            "date": root_msg.date.isoformat() if root_msg and root_msg.date else None,
        })

        if len(topics) >= limit:
            break

    return json.dumps({
        "group_id": group_id,
        "is_forum": True,
        "total": len(topics),
        "topics": topics,
    }, ensure_ascii=False, indent=2)
