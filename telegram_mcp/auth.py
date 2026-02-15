"""Interactive authentication flow for Telethon.

Run this module directly to authenticate:
    python -m telegram_mcp.auth
"""

import asyncio
import os
import sys

from dotenv import load_dotenv
from telethon import TelegramClient


async def authenticate_interactively() -> None:
    """Run the interactive Telegram authentication flow.

    Prompts for phone number, verification code, and optional 2FA password.
    Saves a .session file for future automatic authentication.
    """
    load_dotenv()

    api_id = os.environ.get("TELEGRAM_API_ID")
    api_hash = os.environ.get("TELEGRAM_API_HASH")
    session_path = os.environ.get("TELEGRAM_SESSION_PATH", "./telegram")

    if not api_id or not api_hash:
        print("ERROR: TELEGRAM_API_ID and TELEGRAM_API_HASH must be set in .env")
        print("Get them from https://my.telegram.org")
        sys.exit(1)

    phone = os.environ.get("TELEGRAM_PHONE_NUMBER")
    if not phone:
        phone = input("Enter your phone number (international format, e.g. +972...): ").strip()

    client = TelegramClient(session_path, int(api_id), api_hash)
    await client.connect()

    if await client.is_user_authorized():
        me = await client.get_me()
        print(f"Already authenticated as: {me.first_name} (@{me.username})")
        await client.disconnect()
        return

    print(f"Sending verification code to {phone}...")
    await client.send_code_request(phone)

    code = input("Enter the verification code from Telegram: ").strip()

    try:
        await client.sign_in(phone, code)
    except Exception:
        # 2FA is enabled
        password = input("Enter your 2FA password: ").strip()
        await client.sign_in(password=password)

    me = await client.get_me()
    print(f"Authenticated as: {me.first_name} (@{me.username})")
    print(f"Session saved to: {session_path}.session")
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(authenticate_interactively())
