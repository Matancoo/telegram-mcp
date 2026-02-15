"""Inline button inspection and interaction tools."""

import json

from telethon.tl.functions.messages import GetBotCallbackAnswerRequest

from telegram_mcp.client import client_manager


async def list_inline_buttons(
    chat_id: str,
    message_id: int = 0,
    limit: int = 20,
) -> str:
    """Inspect inline keyboard buttons on a message.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: Specific message ID to inspect. If 0, searches recent messages for one with buttons.
        limit: Number of recent messages to search when message_id is 0.

    Returns:
        JSON object with button details including text, indices, callback status, and URLs.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    entity = await client.get_entity(entity_key)

    target_message = None
    if message_id:
        target_message = await client.get_messages(entity, ids=message_id)
    else:
        recent = await client.get_messages(entity, limit=limit)
        for msg in recent:
            if getattr(msg, "buttons", None):
                target_message = msg
                break

    if not target_message:
        return json.dumps({"error": "No message with inline buttons found"})

    buttons_attr = getattr(target_message, "buttons", None)
    if not buttons_attr:
        return json.dumps({"error": f"Message {target_message.id} has no inline buttons"})

    rows = []
    flat_index = 0
    for row_idx, row in enumerate(buttons_attr):
        row_buttons = []
        for btn in row:
            raw_button = getattr(btn, "button", None)
            btn_info = {
                "index": flat_index,
                "row": row_idx,
                "text": getattr(btn, "text", "") or "",
                "has_callback": bool(getattr(btn, "data", None)),
            }
            if raw_button:
                url = getattr(raw_button, "url", None)
                if url:
                    btn_info["url"] = url
            row_buttons.append(btn_info)
            flat_index += 1
        rows.append(row_buttons)

    return json.dumps({
        "message_id": target_message.id,
        "date": target_message.date.isoformat() if target_message.date else None,
        "total_buttons": flat_index,
        "rows": rows,
    }, ensure_ascii=False, indent=2)


async def press_inline_button(
    chat_id: str,
    message_id: int = 0,
    button_text: str = "",
    button_index: int = -1,
) -> str:
    """Press/click an inline button on a message.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: Message ID containing the button. If 0, searches recent messages.
        button_text: Exact text of the button to press (case-insensitive).
        button_index: Zero-based flat index of the button to press (alternative to button_text).

    Returns:
        JSON object with the bot's callback response.
    """
    client = await client_manager.get_client()

    if not button_text and button_index < 0:
        return json.dumps({"error": "Provide button_text or button_index"})

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    entity = await client.get_entity(entity_key)

    target_message = None
    if message_id:
        target_message = await client.get_messages(entity, ids=message_id)
    else:
        recent = await client.get_messages(entity, limit=20)
        for msg in recent:
            if getattr(msg, "buttons", None):
                target_message = msg
                break

    if not target_message:
        return json.dumps({"error": "No message with inline buttons found"})

    buttons_attr = getattr(target_message, "buttons", None)
    if not buttons_attr:
        return json.dumps({"error": f"Message {target_message.id} has no inline buttons"})

    # Flatten buttons
    buttons = [btn for row in buttons_attr for btn in row]
    if not buttons:
        return json.dumps({"error": "No buttons found"})

    target_button = None

    # Find by text
    if button_text:
        normalized = button_text.strip().lower()
        for btn in buttons:
            if (getattr(btn, "text", "") or "").strip().lower() == normalized:
                target_button = btn
                break

    # Find by index
    if target_button is None and button_index >= 0:
        if button_index >= len(buttons):
            return json.dumps({
                "error": f"button_index {button_index} out of range. Valid: 0-{len(buttons) - 1}"
            })
        target_button = buttons[button_index]

    if not target_button:
        available = [
            {"index": i, "text": getattr(btn, "text", "") or ""}
            for i, btn in enumerate(buttons)
        ]
        return json.dumps({"error": "Button not found", "available_buttons": available})

    # Check if it's a callback button
    if not getattr(target_button, "data", None):
        raw_button = getattr(target_button, "button", None)
        url = getattr(raw_button, "url", None) if raw_button else None
        if url:
            return json.dumps({"status": "url_button", "url": url})
        return json.dumps({"error": "Button has no callback data"})

    # Press the button
    callback_result = await client(GetBotCallbackAnswerRequest(
        peer=entity,
        msg_id=target_message.id,
        data=target_button.data,
    ))

    result = {"status": "button_pressed", "message_id": target_message.id}
    if getattr(callback_result, "message", None):
        result["response"] = callback_result.message
    if getattr(callback_result, "alert", None):
        result["alert"] = True

    return json.dumps(result, ensure_ascii=False, indent=2)
