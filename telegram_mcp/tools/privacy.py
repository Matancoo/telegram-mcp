"""Privacy settings management tools."""

import json

from telethon.tl.functions.account import GetPrivacyRequest, SetPrivacyRequest
from telethon.tl.types import (
    InputPrivacyKeyAbout,
    InputPrivacyKeyChatInvite,
    InputPrivacyKeyForwards,
    InputPrivacyKeyPhoneCall,
    InputPrivacyKeyPhoneNumber,
    InputPrivacyKeyPhoneP2P,
    InputPrivacyKeyProfilePhoto,
    InputPrivacyKeyStatusTimestamp,
    InputPrivacyValueAllowAll,
    InputPrivacyValueAllowContacts,
    InputPrivacyValueDisallowAll,
)

from telegram_mcp.client import client_manager

# Mapping of human-readable key names to Telethon types
_PRIVACY_KEY_MAP = {
    "status": InputPrivacyKeyStatusTimestamp,
    "phone": InputPrivacyKeyPhoneNumber,
    "profile_photo": InputPrivacyKeyProfilePhoto,
    "forwards": InputPrivacyKeyForwards,
    "calls": InputPrivacyKeyPhoneCall,
    "calls_p2p": InputPrivacyKeyPhoneP2P,
    "chat_invite": InputPrivacyKeyChatInvite,
    "about": InputPrivacyKeyAbout,
}

_PRIVACY_RULE_MAP = {
    "allow_all": InputPrivacyValueAllowAll,
    "allow_contacts": InputPrivacyValueAllowContacts,
    "disallow_all": InputPrivacyValueDisallowAll,
}


def _serialize_privacy_rule(rule) -> str:
    """Convert a Telethon privacy rule to a human-readable string."""
    type_name = type(rule).__name__
    rule_map = {
        "PrivacyValueAllowAll": "allow_all",
        "PrivacyValueAllowContacts": "allow_contacts",
        "PrivacyValueDisallowAll": "disallow_all",
        "PrivacyValueAllowUsers": "allow_specific_users",
        "PrivacyValueDisallowUsers": "disallow_specific_users",
        "PrivacyValueAllowChatParticipants": "allow_chat_participants",
        "PrivacyValueDisallowChatParticipants": "disallow_chat_participants",
    }
    return rule_map.get(type_name, type_name)


async def get_privacy_settings(key: str) -> str:
    """Get privacy settings for a specific category.

    Args:
        key: Privacy key — one of: status, phone, profile_photo, forwards, calls, calls_p2p, chat_invite, about.

    Returns:
        JSON object with the current privacy rules.
    """
    client = await client_manager.get_client()

    key_class = _PRIVACY_KEY_MAP.get(key)
    if not key_class:
        return json.dumps({
            "error": f"Unknown privacy key: {key}. Valid keys: {', '.join(_PRIVACY_KEY_MAP.keys())}"
        })

    result = await client(GetPrivacyRequest(key=key_class()))

    rules = []
    for rule in result.rules:
        rule_info = {"type": _serialize_privacy_rule(rule)}
        if hasattr(rule, "users") and rule.users:
            rule_info["users"] = rule.users
        if hasattr(rule, "chats") and rule.chats:
            rule_info["chats"] = rule.chats
        rules.append(rule_info)

    return json.dumps({
        "key": key,
        "rules": rules,
    }, ensure_ascii=False, indent=2)


async def set_privacy_settings(key: str, rule: str) -> str:
    """Update privacy settings for a specific category.

    Args:
        key: Privacy key — one of: status, phone, profile_photo, forwards, calls, calls_p2p, chat_invite, about.
        rule: Privacy rule — one of: allow_all, allow_contacts, disallow_all.

    Returns:
        JSON confirmation with updated rules.
    """
    client = await client_manager.get_client()

    key_class = _PRIVACY_KEY_MAP.get(key)
    if not key_class:
        return json.dumps({
            "error": f"Unknown privacy key: {key}. Valid keys: {', '.join(_PRIVACY_KEY_MAP.keys())}"
        })

    rule_class = _PRIVACY_RULE_MAP.get(rule)
    if not rule_class:
        return json.dumps({
            "error": f"Unknown privacy rule: {rule}. Valid rules: {', '.join(_PRIVACY_RULE_MAP.keys())}"
        })

    result = await client(SetPrivacyRequest(
        key=key_class(),
        rules=[rule_class()],
    ))

    updated_rules = [_serialize_privacy_rule(r) for r in result.rules]

    return json.dumps({
        "status": "privacy_updated",
        "key": key,
        "rules": updated_rules,
    }, ensure_ascii=False, indent=2)
