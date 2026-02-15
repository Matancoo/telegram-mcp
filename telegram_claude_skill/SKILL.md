---
name: telegram
description: This skill should be used when the user asks to "extract Telegram conversations", "download Telegram media", "list Telegram chats", "search Telegram messages", "send Telegram message", "show Telegram conversation", or wants to interact with their personal Telegram account data. Supports full conversation extraction with media downloads and optional audio transcription via /openai_whisper.
argument-hint: <show conversation with "David" for past 7 days>
model: sonnet
disable-model-invocation: true
---

# Telegram MCP Integration

Task: **$ARGUMENTS**

## Overview

This skill provides natural language access to Telegram through the telegram-mcp server (Telethon + FastMCP, 89+ tools). It handles conversation extraction with media downloads, contact search, group management, message search, sending, polls, stickers, folders, privacy, and more.

## Prerequisites & Bootstrap

Before ANY Telegram operation, run this bootstrap sequence:

### Step 1: Verify MCP Server is Available

Test that the Telegram MCP tools are accessible:
```
mcp__telegram__list_dialogs(limit=3)
```

If this fails with a connection error, the MCP server is not running. Check:
1. The server is registered in Claude Code MCP settings
2. The env vars `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, and `TELEGRAM_SESSION_PATH` are set in the MCP config
3. Run authentication if needed: `python -m telegram_mcp.auth`

### Step 2: Verify Authentication

If the MCP server starts but tools fail with auth errors:
> The Telegram session is invalid or expired. Re-authenticate:
> ```bash
> python -m telegram_mcp.auth
> ```
> Then restart Claude Code to reload the MCP server.

## Phase 1: Parse User Intent

Analyze `$ARGUMENTS` to determine which operation the user wants:

| Intent | Trigger Keywords | Example |
|--------|-----------------|---------|
| `show_conversation` | "show conversation", "show me", "what's happening in", "extract all" | "show conversation with David for past 3 days" |
| `extract_messages` | "extract", "get messages", "export" | "extract messages from group Family for past week" |
| `download_media` | "download all", "download attachments", "download images/audio/files" | "download all audio from group X" |
| `export_full_history` | "export full", "export everything", "all history", "from the beginning" | "export full chat history with Alice" |
| `list_chats` | "list chats", "show chats", "my conversations" | "list all my chats" |
| `list_groups` | "list groups", "show groups", "my groups" | "list all my groups" |
| `list_participants` | "who is in", "members of", "participants" | "who is in group Project Team?" |
| `search_messages` | "search for", "find messages" | "search for 'meeting' in group Work" |
| `find_contact` | "find contact", "search contact" | "find contact Alice" |
| `send_message` | "send", "message to", "tell" | "send 'Hello!' to David" |
| `recent_activity` | "latest", "recent", "what's new" | "what's the latest in group Alpha?" |

Extract from the user's request:
- **Target**: Group name, contact name, username, or phone number
- **Time range**: "past N days/hours/weeks/months", "since DATE", "today", "yesterday" (none = all history)
- **Media filter**: "all", "images/photo", "audio", "video", "documents"
- **Search query**: Text to search for
- **Message content** (for send): The message text

## Phase 2: Compute Date Range

When a time range is specified, compute the ISO-8601 `offset_date` using Bash:

```bash
# "past 3 days"
python3 -c "from datetime import datetime, timedelta; print((datetime.now() - timedelta(days=3)).strftime('%Y-%m-%dT%H:%M:%S'))"

# "past 6 hours"
python3 -c "from datetime import datetime, timedelta; print((datetime.now() - timedelta(hours=6)).strftime('%Y-%m-%dT%H:%M:%S'))"

# "past 2 weeks"
python3 -c "from datetime import datetime, timedelta; print((datetime.now() - timedelta(weeks=2)).strftime('%Y-%m-%dT%H:%M:%S'))"

# "today"
python3 -c "from datetime import datetime; print(datetime.now().strftime('%Y-%m-%dT00:00:00'))"
```

**Important**: Telegram stores full history server-side. Unlike WhatsApp, there is no sync limitation — all messages from the beginning of a conversation are accessible.

## Phase 3: Resolve Target (Group or Contact)

### For Group Targets
1. `mcp__telegram__list_dialogs(limit=100)` → scan for matching group names
2. Or `mcp__telegram__search_contacts(query="<group name>")` for username-based search
3. Extract the `id` from the matching dialog
4. If multiple matches, show them to the user and ask which one

### For Contact Targets
1. `mcp__telegram__search_contacts(query="<contact name>")`
2. Or `mcp__telegram__list_contacts()` and scan results
3. If multiple matches, show them and ask the user to pick
4. Store the `id` for subsequent calls

### Entity ID Format
- Telegram uses **numeric IDs** for all entities (users, groups, channels)
- Usernames work too (e.g., `@username` or just `username`)
- Phone numbers in international format (e.g., `+972501234567`)

## Phase 4: Execute Operation

### Operation: `show_conversation` (PRIMARY USE CASE)

Full conversation extraction with media download and optional audio transcription.

**Step 1**: Retrieve all messages.

For time-ranged queries, use pagination:
```
page_messages = []
offset_id = 0
loop:
  result = mcp__telegram__list_messages(
    chat_id=ID,
    limit=100,
    offset_id=offset_id,
    reverse=true  # oldest first
  )
  # Parse JSON, append messages
  # If result has fewer than 100 messages, break
  # Otherwise, set offset_id to last message's ID and continue
```

For time-filtered queries, use `offset_date` parameter to limit to messages before a certain date, combined with `min_id` from a message at the start date.

**Step 2**: Identify media messages. Scan results for messages with `has_media: true`.

**Step 3**: Download ALL media files:

For each media message:
```
mcp__telegram__download_media(
  chat_id=ID,
  message_id=MSG_ID,
  output_dir="~/Downloads/telegram_export_<name>"
)
```

**Step 4**: Handle audio files — **ASK THE USER FIRST**:

If audio/voice messages were found and downloaded, **STOP and ask**:
> "I found N audio/voice messages in this conversation. Would you like me to transcribe them? Or should I just include them as file paths?"

- **If user wants transcription**: Use your preferred transcription tool/API for each audio file, then update the export JSON with transcript text.
- **If user declines**: Include audio messages with just the `media_path` field.

**Step 5**: Build structured JSON output (oldest first). Save to file:

```json
{
  "contact_name": "<name or group_name>",
  "chat_id": "<id>",
  "extraction_timestamp": "<now>",
  "time_range": {
    "from": "<start date or earliest message>",
    "to": "<now>",
    "note": "Complete server-side history — no sync limitations"
  },
  "total_messages": "<count>",
  "messages": [
    {
      "index": 1,
      "id": "<msg_id>",
      "timestamp": "YYYY-MM-DDTHH:MM:SS",
      "sender_id": "<sender_id>",
      "type": "text",
      "content": "<message text>"
    },
    {
      "index": 2,
      "id": "<msg_id>",
      "timestamp": "YYYY-MM-DDTHH:MM:SS",
      "sender_id": "<sender_id>",
      "type": "voice",
      "media_path": "<local file path>",
      "media_duration": 15,
      "transcript": "<transcribed text or null>"
    },
    {
      "index": 3,
      "id": "<msg_id>",
      "timestamp": "YYYY-MM-DDTHH:MM:SS",
      "sender_id": "<sender_id>",
      "type": "photo",
      "media_path": "<local file path>",
      "content": "[Photo]"
    }
  ],
  "media_summary": {
    "photo": "<n>",
    "video": "<n>",
    "voice": "<n>",
    "audio": "<n>",
    "document": "<n>",
    "sticker": "<n>",
    "total_media_downloaded": "<n>"
  },
  "audio_files": ["<path1>", "<path2>"]
}
```

Save to `~/Downloads/telegram_export_<name>_<date>.json` and inform the user of the path.

---

### Operation: `export_full_history`

Use the dedicated bulk export tool:
```
mcp__telegram__export_full_chat_history(
  chat_id=ID,
  output_dir="~/Downloads/telegram_export_<name>",
  include_media=true,
  media_types="all"
)
```

This handles the full iteration + media download automatically and saves structured JSON.

**WARNING**: This can be very slow for large chats (thousands of messages with media). Inform the user about expected duration for large chats.

---

### Operation: `extract_messages`

Same as `show_conversation` but output as formatted text without automatic media download:

```
[2026-02-14 08:15:30] John Smith: Good morning everyone
[2026-02-14 08:16:45] Alice Cohen: [Voice message, 15s]
[2026-02-14 08:20:00] Bob Lee: [Photo]
```

For large results (>50 messages), save to file.

---

### Operation: `download_media`

1. Resolve target chat ID
2. Get messages with media: `mcp__telegram__list_messages(chat_id=ID, limit=0)` (all messages)
3. Filter by media type if specified
4. For each media message: `mcp__telegram__download_media(chat_id=ID, message_id=MSG_ID, output_dir="~/Downloads/telegram_media_<name>")`
5. Report summary of downloaded files

---

### Operation: `list_chats`

```
mcp__telegram__list_dialogs(limit=100)
```

Display as formatted table:
```
Name                     | Type        | Unread | Last Active
-------------------------|-------------|--------|---------------------
Family Group             | group       | 3      | 2026-02-14T18:30:00
David Cohen              | user        | 0      | 2026-02-14T17:45:00
Tech News                | channel     | 12     | 2026-02-14T16:00:00
```

---

### Operation: `list_groups`

Same as `list_chats` but filter results where `type` is "group" or "supergroup":
```
mcp__telegram__list_dialogs(limit=100)
# Filter for type == "group" or "supergroup"
```

---

### Operation: `list_participants`

1. Resolve group ID
2. `mcp__telegram__get_group_participants(chat_id=ID)`
3. Display:
   ```
   Group: Project Team (15 participants)

   Name                | Username       | Role
   --------------------|----------------|-------------
   John Smith          | @johnsmith     | creator
   Alice Cohen         | @alicec        | admin
   Bob Lee             | @boblee        | member
   ```

---

### Operation: `search_messages`

1. Resolve target chat ID (if specified)
2. `mcp__telegram__search_messages(chat_id=ID, query="<search text>", limit=50)`
3. Display matching messages with context

---

### Operation: `find_contact`

1. `mcp__telegram__search_contacts(query="<name>")`
2. Display results with name, username, phone, ID

---

### Operation: `send_message`

**CRITICAL: ALWAYS ask user for explicit confirmation before sending.**

1. Resolve recipient: `mcp__telegram__search_contacts(query="<name>")` or `mcp__telegram__list_dialogs`
2. Show the user exactly what will be sent:
   > "I will send the following message to **<recipient name>** (ID: <id>):\n\n<message text>\n\nConfirm?"
3. Only after explicit confirmation: `mcp__telegram__send_message(chat_id=ID, message=TEXT)`
4. Report success/failure

---

### Operation: `recent_activity`

1. Resolve target chat ID
2. `mcp__telegram__list_messages(chat_id=ID, limit=20)`
3. Display the most recent 20 messages formatted chronologically

## Phase 5: Report Results

After completing the operation:
1. Summarize what was done (messages extracted, files downloaded, etc.)
2. Provide file paths for any saved outputs
3. For conversation exports, show the media summary
4. For errors, explain what went wrong and suggest fixes

## Error Handling

| Error | Likely Cause | Fix |
|-------|-------------|-----|
| "Not authenticated" | Session file missing or expired | Re-authenticate with `python -m telegram_mcp.auth` |
| "TELEGRAM_API_ID must be set" | Missing env credentials | Set API_ID and API_HASH in MCP config (from https://my.telegram.org) |
| FloodWaitError | Too many API calls | Telethon handles this automatically — it waits and retries |
| "Could not find entity" | Invalid chat ID or username | Verify the ID/username via `list_dialogs` or `search_contacts` |
| "No media found" | Message has no attachments | Check `has_media` field in message data |
| PeerIdInvalidError | Wrong entity type for operation | Use numeric ID from `list_dialogs` instead of username |
| ChatAdminRequiredError | Insufficient permissions | User lacks admin rights for the operation |

## Examples

```
/telegram show conversation with "David" for past 7 days
/telegram download all audio from group "Work Team" for past week
/telegram list all my chats
/telegram who is in group "Project Alpha"?
/telegram extract messages from "Alice" since January 15th
/telegram search for "deadline" in group "Marketing"
/telegram export full chat history with "Mom"
/telegram find contact Sarah
/telegram send "Meeting moved to 3pm" to group "Team Standup"
/telegram what's the latest in group "Updates"?
/telegram download all files from "Documents Share" for past 2 weeks
/telegram export everything from "Best Friend" from the beginning
```
