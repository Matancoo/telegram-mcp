#!/usr/bin/env python3
"""Standalone authentication script for Telegram MCP.

Usage:
    python scripts/authenticate.py

This creates a .session file that the MCP server uses for automatic auth.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path so we can import the auth module
sys.path.insert(0, str(Path(__file__).parent.parent))

from telegram_mcp.auth import authenticate_interactively

if __name__ == "__main__":
    asyncio.run(authenticate_interactively())
