"""Bot information and management tools."""

import json

from telethon.tl.functions.bots import GetBotInfoRequest, SetBotCommandsRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import BotCommand, BotCommandScopeDefault

from telegram_mcp.client import client_manager


async def get_bot_info(bot_id: str) -> str:
    """Get detailed information about a Telegram bot.

    Args:
        bot_id: Bot username (e.g. @BotFather) or numeric ID.

    Returns:
        JSON object with bot details including description and commands.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(bot_id)
    except ValueError:
        entity_key = bot_id

    entity = await client.get_entity(entity_key)
    full_result = await client(GetFullUserRequest(id=entity))
    full_user = full_result.full_user
    user = next((u for u in full_result.users if u.id == full_user.id), None)
    if user is None:
        return json.dumps({"error": f"Bot {bot_id} not found in response"})

    info = {
        "id": user.id,
        "first_name": user.first_name,
        "username": user.username,
        "bot": user.bot,
        "verified": user.verified,
        "about": full_user.about,
    }

    # Try to get bot-specific info
    if hasattr(full_user, "bot_info") and full_user.bot_info:
        bot_info = full_user.bot_info
        info["description"] = getattr(bot_info, "description", None)
        if hasattr(bot_info, "commands") and bot_info.commands:
            info["commands"] = [
                {"command": cmd.command, "description": cmd.description}
                for cmd in bot_info.commands
            ]

    return json.dumps(info, ensure_ascii=False, indent=2)


async def set_bot_commands(commands: list[dict], lang_code: str = "en") -> str:
    """Set bot commands for your own bot.

    Args:
        commands: List of command dicts, each with 'command' and 'description' keys.
                  Example: [{"command": "start", "description": "Start the bot"}]
        lang_code: Language code for the commands (default: "en").

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    bot_commands = []
    for cmd in commands:
        bot_commands.append(BotCommand(
            command=cmd["command"],
            description=cmd["description"],
        ))

    await client(SetBotCommandsRequest(
        scope=BotCommandScopeDefault(),
        lang_code=lang_code,
        commands=bot_commands,
    ))

    return json.dumps({
        "status": "commands_set",
        "commands": commands,
        "lang_code": lang_code,
    }, ensure_ascii=False, indent=2)
