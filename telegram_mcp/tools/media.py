"""Media download tools."""

import json
from datetime import datetime
from pathlib import Path

from telegram_mcp.client import client_manager
from telegram_mcp.tools.messages import _serialize_message


async def download_media(
    chat_id: str,
    message_id: int,
    output_dir: str = "",
) -> str:
    """Download media (photo, video, document, voice) from a specific message.

    Args:
        chat_id: Chat ID (numeric) or username.
        message_id: Message ID containing the media.
        output_dir: Directory to save the file (defaults to TELEGRAM_DOWNLOAD_DIR).

    Returns:
        JSON object with the downloaded file path, size, and type.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    # Fetch the specific message
    message = await client.get_messages(entity_key, ids=message_id)
    if not message:
        return json.dumps({"error": f"Message {message_id} not found in chat {chat_id}"})

    if not message.media:
        return json.dumps({"error": f"Message {message_id} has no media"})

    # Determine download directory
    if output_dir:
        download_dir = Path(output_dir)
    else:
        download_dir = client_manager.get_download_directory()
    download_dir.mkdir(parents=True, exist_ok=True)

    # Download the media
    file_path = await message.download_media(file=str(download_dir))

    if not file_path:
        return json.dumps({"error": "Failed to download media"})

    file_path = Path(file_path)
    return json.dumps({
        "status": "downloaded",
        "file_path": str(file_path.resolve()),
        "file_name": file_path.name,
        "file_size_bytes": file_path.stat().st_size,
        "message_id": message_id,
        "chat_id": chat_id,
    }, ensure_ascii=False, indent=2)


async def download_profile_photo(
    entity_id: str,
    output_dir: str = "",
) -> str:
    """Download the profile photo of a user, group, or channel.

    Args:
        entity_id: User/group/channel ID (numeric) or username.
        output_dir: Directory to save the photo (defaults to TELEGRAM_DOWNLOAD_DIR).

    Returns:
        JSON object with the downloaded photo path.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(entity_id)
    except ValueError:
        entity_key = entity_id

    if output_dir:
        download_dir = Path(output_dir)
    else:
        download_dir = client_manager.get_download_directory()
    download_dir.mkdir(parents=True, exist_ok=True)

    file_path = await client.download_profile_photo(
        entity_key,
        file=str(download_dir),
    )

    if not file_path:
        return json.dumps({"error": "No profile photo found or download failed"})

    file_path = Path(file_path)
    return json.dumps({
        "status": "downloaded",
        "file_path": str(file_path.resolve()),
        "file_name": file_path.name,
        "file_size_bytes": file_path.stat().st_size,
        "entity_id": entity_id,
    }, ensure_ascii=False, indent=2)


async def export_full_chat_history(
    chat_id: str,
    output_dir: str = "",
    include_media: bool = True,
    media_types: str = "all",
) -> str:
    """Export complete chat history with all messages and optionally all media.

    Iterates ALL messages from the beginning of the conversation through today.
    Downloads all media files if requested. Saves structured JSON output.

    WARNING: This can be very slow for large chats. Telethon handles rate limits
    automatically with FloodWaitError retries.

    Args:
        chat_id: Chat ID (numeric) or username.
        output_dir: Directory for output files (defaults to TELEGRAM_DOWNLOAD_DIR/export_<chat_id>).
        include_media: If true, download all media files.
        media_types: Comma-separated media types to download: "all", "photo", "video",
                     "voice", "audio", "document", "sticker". Default "all".

    Returns:
        JSON object with export summary and output file path.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    # Setup output directory
    if output_dir:
        export_dir = Path(output_dir)
    else:
        export_dir = client_manager.get_download_directory() / f"export_{chat_id}"
    export_dir.mkdir(parents=True, exist_ok=True)
    media_dir = export_dir / "media"
    if include_media:
        media_dir.mkdir(parents=True, exist_ok=True)

    # Get entity info for the export header
    entity = await client.get_entity(entity_key)
    entity_name = getattr(entity, "title", None) or getattr(entity, "first_name", "Unknown")

    # Parse allowed media types
    allowed_types = None
    if media_types != "all":
        allowed_types = set(t.strip() for t in media_types.split(","))

    # Iterate ALL messages (oldest first)
    messages_data = []
    media_downloaded = 0
    media_failed = 0
    media_summary = {
        "photo": 0, "video": 0, "voice": 0, "audio": 0,
        "document": 0, "sticker": 0, "video_note": 0, "other": 0,
    }

    async for msg in client.iter_messages(entity_key, limit=None, reverse=True):
        msg_data = _serialize_message(msg)

        # Handle media download
        if include_media and msg.media and msg_data.get("has_media"):
            media_type = msg_data.get("media_type", "other")
            if media_type in media_summary:
                media_summary[media_type] += 1
            else:
                media_summary["other"] += 1

            should_download = allowed_types is None or media_type in allowed_types
            if should_download:
                try:
                    file_path = await msg.download_media(file=str(media_dir))
                    if file_path:
                        msg_data["media_local_path"] = str(Path(file_path).resolve())
                        media_downloaded += 1
                    else:
                        media_failed += 1
                except Exception as e:
                    msg_data["media_download_error"] = str(e)
                    media_failed += 1

        messages_data.append(msg_data)

    # Build export JSON
    export_data = {
        "chat_name": entity_name,
        "chat_id": str(chat_id),
        "export_timestamp": datetime.now().isoformat(),
        "total_messages": len(messages_data),
        "media_summary": media_summary,
        "media_downloaded": media_downloaded,
        "media_failed": media_failed,
        "messages": messages_data,
    }

    # Save to file
    output_file = export_dir / "chat_export.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2)

    return json.dumps({
        "status": "export_complete",
        "chat_name": entity_name,
        "output_file": str(output_file.resolve()),
        "media_directory": str(media_dir.resolve()) if include_media else None,
        "total_messages": len(messages_data),
        "media_downloaded": media_downloaded,
        "media_failed": media_failed,
        "media_summary": media_summary,
    }, ensure_ascii=False, indent=2)
