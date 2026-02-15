"""Group and channel management tools."""

import json
import random
from datetime import datetime

from telethon.tl.functions.channels import (
    CreateChannelRequest,
    EditAdminRequest,
    EditBannedRequest,
    EditTitleRequest,
    InviteToChannelRequest,
    JoinChannelRequest,
    LeaveChannelRequest,
)
from telethon.tl.functions.messages import (
    AddChatUserRequest,
    CreateChatRequest,
    DeleteChatUserRequest,
    EditChatAboutRequest,
    EditChatTitleRequest,
    ExportChatInviteRequest,
    ImportChatInviteRequest,
    SendMediaRequest,
)
from telethon.tl.types import (
    Channel,
    ChannelParticipantAdmin,
    ChannelParticipantCreator,
    ChannelParticipantsAdmins,
    ChannelParticipantsKicked,
    Chat,
    ChatAdminRights,
    ChatBannedRights,
    ChatParticipantAdmin,
    ChatParticipantCreator,
    InputMediaPoll,
    Poll,
    PollAnswer,
)

from telegram_mcp.client import client_manager


async def get_group_participants(
    group_id: str,
    limit: int = 200,
    search: str = "",
) -> str:
    """List members of a group or supergroup.

    Args:
        group_id: Group/supergroup/channel ID (numeric) or username.
        limit: Maximum participants to return.
        search: Filter participants by name.

    Returns:
        JSON array of participant objects with id, name, username, status.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    kwargs = {"entity": entity_key, "limit": limit}
    if search:
        kwargs["search"] = search

    participants = []
    async for user in client.iter_participants(**kwargs):
        participant_data = {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "phone": user.phone,
            "bot": user.bot,
        }

        # Determine admin status from participant object
        p = getattr(user, "participant", None)
        if isinstance(p, (ChannelParticipantCreator, ChatParticipantCreator)):
            participant_data["role"] = "creator"
        elif isinstance(p, (ChannelParticipantAdmin, ChatParticipantAdmin)):
            participant_data["role"] = "admin"
        else:
            participant_data["role"] = "member"

        participants.append(participant_data)

    return json.dumps(participants, ensure_ascii=False, indent=2)


async def create_group(
    title: str,
    user_ids: list[str],
    supergroup: bool = False,
) -> str:
    """Create a new group or supergroup chat.

    Args:
        title: Group title/name.
        user_ids: List of user IDs or usernames to add as initial members.
        supergroup: If true, create a supergroup (channel with megagroup flag).

    Returns:
        JSON object with the created group details.
    """
    client = await client_manager.get_client()

    if supergroup:
        result = await client(CreateChannelRequest(
            title=title,
            about="",
            megagroup=True,
        ))
        # Get the created channel
        channel = result.chats[0]
        group_info = {
            "id": channel.id,
            "title": channel.title,
            "type": "supergroup",
        }

        # Add members if provided
        if user_ids:
            users = []
            for uid in user_ids:
                try:
                    users.append(await client.get_input_entity(int(uid)))
                except ValueError:
                    users.append(await client.get_input_entity(uid))
            await client(InviteToChannelRequest(
                channel=channel,
                users=users,
            ))
            group_info["members_added"] = len(user_ids)
    else:
        # Regular group
        users = []
        for uid in user_ids:
            try:
                users.append(await client.get_input_entity(int(uid)))
            except ValueError:
                users.append(await client.get_input_entity(uid))

        result = await client(CreateChatRequest(
            title=title,
            users=users,
        ))
        chat = result.chats[0]
        group_info = {
            "id": chat.id,
            "title": chat.title,
            "type": "group",
            "members_added": len(user_ids),
        }

    return json.dumps(group_info, ensure_ascii=False, indent=2)


async def add_group_members(group_id: str, user_ids: list[str]) -> str:
    """Add users to a group or supergroup.

    Args:
        group_id: Group/supergroup ID (numeric) or username.
        user_ids: List of user IDs or usernames to add.

    Returns:
        JSON confirmation with count of added members.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    entity = await client.get_entity(entity_key)


    if isinstance(entity, Channel):
        users = []
        for uid in user_ids:
            try:
                users.append(await client.get_input_entity(int(uid)))
            except ValueError:
                users.append(await client.get_input_entity(uid))
        await client(InviteToChannelRequest(channel=entity, users=users))
    elif isinstance(entity, Chat):
        for uid in user_ids:
            try:
                user_entity = await client.get_input_entity(int(uid))
            except ValueError:
                user_entity = await client.get_input_entity(uid)
            await client(AddChatUserRequest(
                chat_id=entity.id,
                user_id=user_entity,
                fwd_limit=50,
            ))

    return json.dumps({
        "status": "members_added",
        "group_id": group_id,
        "added_count": len(user_ids),
    })


async def remove_group_members(group_id: str, user_ids: list[str]) -> str:
    """Remove users from a group or supergroup.

    Args:
        group_id: Group/supergroup ID (numeric) or username.
        user_ids: List of user IDs or usernames to remove.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    entity = await client.get_entity(entity_key)


    for uid in user_ids:
        try:
            user_entity = await client.get_input_entity(int(uid))
        except ValueError:
            user_entity = await client.get_input_entity(uid)

        if isinstance(entity, Channel):
            await client(EditBannedRequest(
                channel=entity,
                participant=user_entity,
                banned_rights=ChatBannedRights(
                    until_date=0,
                    view_messages=True,
                ),
            ))
        elif isinstance(entity, Chat):
            await client(DeleteChatUserRequest(
                chat_id=entity.id,
                user_id=user_entity,
            ))

    return json.dumps({
        "status": "members_removed",
        "group_id": group_id,
        "removed_count": len(user_ids),
    })


async def promote_to_admin(
    group_id: str,
    user_id: str,
    title: str = "",
) -> str:
    """Promote a user to admin in a supergroup or channel.

    Args:
        group_id: Supergroup/channel ID (numeric) or username.
        user_id: User ID or username to promote.
        title: Custom admin title (e.g. "Moderator").

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    try:
        user_key = int(user_id)
    except ValueError:
        user_key = user_id

    entity = await client.get_input_entity(entity_key)
    user_entity = await client.get_input_entity(user_key)

    admin_rights = ChatAdminRights(
        change_info=True,
        delete_messages=True,
        ban_users=True,
        invite_users=True,
        pin_messages=True,
        manage_call=True,
    )

    await client(EditAdminRequest(
        channel=entity,
        user_id=user_entity,
        admin_rights=admin_rights,
        rank=title,
    ))

    return json.dumps({
        "status": "promoted",
        "group_id": group_id,
        "user_id": user_id,
        "title": title,
    })


async def demote_admin(group_id: str, user_id: str) -> str:
    """Remove admin rights from a user in a supergroup or channel.

    Args:
        group_id: Supergroup/channel ID (numeric) or username.
        user_id: User ID or username to demote.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    try:
        user_key = int(user_id)
    except ValueError:
        user_key = user_id

    entity = await client.get_input_entity(entity_key)
    user_entity = await client.get_input_entity(user_key)

    # Empty admin rights = regular member
    await client(EditAdminRequest(
        channel=entity,
        user_id=user_entity,
        admin_rights=ChatAdminRights(),
        rank="",
    ))

    return json.dumps({
        "status": "demoted",
        "group_id": group_id,
        "user_id": user_id,
    })


async def leave_group(group_id: str) -> str:
    """Leave a group or channel.

    Args:
        group_id: Group/supergroup/channel ID (numeric) or username.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    entity = await client.get_entity(entity_key)


    if isinstance(entity, Channel):
        await client(LeaveChannelRequest(channel=entity))
    elif isinstance(entity, Chat):
        await client(DeleteChatUserRequest(
            chat_id=entity.id,
            user_id=await client.get_me(),
        ))

    return json.dumps({"status": "left", "group_id": group_id})


async def update_group(
    group_id: str,
    title: str = "",
    about: str = "",
) -> str:
    """Update group title and/or description.

    Args:
        group_id: Group/supergroup/channel ID (numeric) or username.
        title: New group title (leave empty to keep current).
        about: New group description/about text (leave empty to keep current).

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    entity = await client.get_entity(entity_key)


    updated = {}

    if isinstance(entity, Channel):
        if title:
            await client(EditTitleRequest(channel=entity, title=title))
            updated["title"] = title
        if about:
            await client(EditChatAboutRequest(peer=entity, about=about))
            updated["about"] = about
    elif isinstance(entity, Chat):
        if title:
            await client(EditChatTitleRequest(chat_id=entity.id, title=title))
            updated["title"] = title

    return json.dumps({
        "status": "updated",
        "group_id": group_id,
        **updated,
    })


async def subscribe_public_channel(channel_id: str) -> str:
    """Join a public channel or supergroup by username or ID.

    Args:
        channel_id: Channel username (e.g. @channel) or numeric ID.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(channel_id)
    except ValueError:
        entity_key = channel_id

    entity = await client.get_entity(entity_key)
    await client(JoinChannelRequest(channel=entity))
    title = getattr(entity, "title", getattr(entity, "username", "Unknown"))

    return json.dumps({
        "status": "subscribed",
        "channel_id": channel_id,
        "title": title,
    })


async def create_channel(
    title: str,
    about: str = "",
    megagroup: bool = False,
) -> str:
    """Create a new broadcast channel or supergroup.

    Args:
        title: Channel/supergroup title.
        about: Channel description.
        megagroup: If true, create a supergroup (discussion group) instead of a broadcast channel.

    Returns:
        JSON object with the created channel details.
    """
    client = await client_manager.get_client()

    result = await client(CreateChannelRequest(
        title=title,
        about=about,
        megagroup=megagroup,
    ))
    channel = result.chats[0]

    return json.dumps({
        "id": channel.id,
        "title": channel.title,
        "type": "supergroup" if megagroup else "channel",
    }, ensure_ascii=False, indent=2)


async def ban_user(
    group_id: str,
    user_id: str,
) -> str:
    """Ban a user from a supergroup or channel.

    Args:
        group_id: Supergroup/channel ID (numeric) or username.
        user_id: User ID or username to ban.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    try:
        user_key = int(user_id)
    except ValueError:
        user_key = user_id

    entity = await client.get_input_entity(entity_key)
    user_entity = await client.get_input_entity(user_key)

    await client(EditBannedRequest(
        channel=entity,
        participant=user_entity,
        banned_rights=ChatBannedRights(
            until_date=0,
            view_messages=True,
            send_messages=True,
            send_media=True,
            send_stickers=True,
            send_gifs=True,
            send_games=True,
            send_inline=True,
            embed_links=True,
        ),
    ))

    return json.dumps({
        "status": "banned",
        "group_id": group_id,
        "user_id": user_id,
    })


async def unban_user(
    group_id: str,
    user_id: str,
) -> str:
    """Unban a user from a supergroup or channel.

    Args:
        group_id: Supergroup/channel ID (numeric) or username.
        user_id: User ID or username to unban.

    Returns:
        JSON confirmation.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    try:
        user_key = int(user_id)
    except ValueError:
        user_key = user_id

    entity = await client.get_input_entity(entity_key)
    user_entity = await client.get_input_entity(user_key)

    await client(EditBannedRequest(
        channel=entity,
        participant=user_entity,
        banned_rights=ChatBannedRights(until_date=0),
    ))

    return json.dumps({
        "status": "unbanned",
        "group_id": group_id,
        "user_id": user_id,
    })


async def get_admins(group_id: str) -> str:
    """List all admins of a group or supergroup.

    Args:
        group_id: Group/supergroup/channel ID (numeric) or username.

    Returns:
        JSON array of admin user objects with their roles.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    admins = []
    async for user in client.iter_participants(
        entity_key, filter=ChannelParticipantsAdmins
    ):
        admin_data = {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
        }
        if hasattr(user, "participant"):
            p_type = type(user.participant).__name__
            if p_type == "ChannelParticipantCreator":
                admin_data["role"] = "creator"
            else:
                admin_data["role"] = "admin"
                if hasattr(user.participant, "rank") and user.participant.rank:
                    admin_data["title"] = user.participant.rank
        admins.append(admin_data)

    return json.dumps(admins, ensure_ascii=False, indent=2)


async def get_banned_users(group_id: str, limit: int = 200) -> str:
    """List banned/kicked users from a supergroup or channel.

    Args:
        group_id: Supergroup/channel ID (numeric) or username.
        limit: Maximum number of banned users to return.

    Returns:
        JSON array of banned user objects.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(group_id)
    except ValueError:
        entity_key = group_id

    banned = []
    async for user in client.iter_participants(
        entity_key, limit=limit, filter=ChannelParticipantsKicked(q="")
    ):
        banned.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
        })

    return json.dumps(banned, ensure_ascii=False, indent=2)


async def get_invite_link(chat_id: str) -> str:
    """Get the current invite link for a group or channel.

    Args:
        chat_id: Group/supergroup/channel ID (numeric) or username.

    Returns:
        JSON object with the invite link.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    entity = await client.get_input_entity(entity_key)
    result = await client(ExportChatInviteRequest(peer=entity))

    return json.dumps({
        "chat_id": chat_id,
        "invite_link": result.link,
    }, ensure_ascii=False, indent=2)


async def export_chat_invite(
    chat_id: str,
    title: str = "",
    expire_date: str = "",
    usage_limit: int = 0,
) -> str:
    """Create a new invite link for a group or channel.

    Args:
        chat_id: Group/supergroup/channel ID (numeric) or username.
        title: Optional title for the invite link.
        expire_date: Optional ISO-8601 expiration date.
        usage_limit: Maximum number of uses (0 for unlimited).

    Returns:
        JSON object with the new invite link details.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    entity = await client.get_input_entity(entity_key)

    kwargs = {"peer": entity}
    if title:
        kwargs["title"] = title
    if expire_date:
        kwargs["expire_date"] = datetime.fromisoformat(expire_date)
    if usage_limit:
        kwargs["usage_limit"] = usage_limit

    result = await client(ExportChatInviteRequest(**kwargs))

    return json.dumps({
        "chat_id": chat_id,
        "invite_link": result.link,
        "title": getattr(result, "title", None),
        "expire_date": result.expire_date.isoformat() if getattr(result, "expire_date", None) else None,
        "usage_limit": getattr(result, "usage_limit", None),
    }, ensure_ascii=False, indent=2)


async def import_chat_invite(invite_hash: str) -> str:
    """Join a chat using an invite link hash.

    Args:
        invite_hash: The invite hash (the part after t.me/+ or t.me/joinchat/).

    Returns:
        JSON object with the joined chat details.
    """
    client = await client_manager.get_client()

    # Clean up the hash — handle full URLs
    hash_part = invite_hash
    for prefix in ["https://t.me/+", "https://t.me/joinchat/", "t.me/+", "t.me/joinchat/"]:
        if hash_part.startswith(prefix):
            hash_part = hash_part[len(prefix):]
            break

    result = await client(ImportChatInviteRequest(hash=hash_part))
    chat = result.chats[0] if result.chats else None

    info = {"status": "joined", "invite_hash": invite_hash}
    if chat:
        info["chat_id"] = chat.id
        info["title"] = getattr(chat, "title", None)

    return json.dumps(info, ensure_ascii=False, indent=2)


async def create_poll(
    chat_id: str,
    question: str,
    answers: list[str],
    anonymous: bool = True,
    multiple_choice: bool = False,
    quiz_mode: bool = False,
    correct_answer_index: int = -1,
) -> str:
    """Create a poll in a chat.

    Args:
        chat_id: Chat ID (numeric) or username.
        question: The poll question.
        answers: List of answer options (2-10 options).
        anonymous: If true, votes are anonymous.
        multiple_choice: If true, allow multiple answers.
        quiz_mode: If true, create a quiz with one correct answer.
        correct_answer_index: Index of the correct answer (only for quiz mode, 0-based).

    Returns:
        JSON confirmation with poll details.
    """
    client = await client_manager.get_client()

    try:
        entity_key = int(chat_id)
    except ValueError:
        entity_key = chat_id

    entity = await client.get_input_entity(entity_key)

    poll_answers = []
    for i, answer_text in enumerate(answers):
        poll_answers.append(PollAnswer(
            text=answer_text,
            option=bytes([i]),
        ))

    poll = Poll(
        id=random.randrange(-2**63, 2**63),
        question=question,
        answers=poll_answers,
        public_voters=not anonymous,
        multiple_choice=multiple_choice,
        quiz=quiz_mode,
    )

    kwargs = {
        "peer": entity,
        "media": InputMediaPoll(
            poll=poll,
            correct_answers=[bytes([correct_answer_index])] if quiz_mode and correct_answer_index >= 0 else None,
        ),
        "message": "",
        "random_id": random.randrange(-2**63, 2**63),
    }

    await client(SendMediaRequest(**kwargs))

    return json.dumps({
        "status": "poll_created",
        "chat_id": chat_id,
        "question": question,
        "answers": answers,
        "anonymous": anonymous,
    }, ensure_ascii=False, indent=2)
