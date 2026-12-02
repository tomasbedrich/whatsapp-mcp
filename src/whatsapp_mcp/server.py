#!/usr/bin/env python3
"""
WhatsApp MCP Server

A Model Context Protocol server that connects Claude to your WhatsApp.
Read messages and search contacts - all through natural conversation.

Usage:
    python -m whatsapp_mcp                    # Run MCP server (stdio)
    python -m whatsapp_mcp --transport sse    # Run with SSE transport

Requires:
    - macOS with WhatsApp desktop app installed and logged in
"""

from __future__ import annotations

import logging
import sys
from typing import Optional

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from whatsapp_mcp.db import refresh_db

# Annotations for tool hints
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False)
from whatsapp_mcp.tools import (
    search_contacts,
    list_recent_chats,
    get_messages,
    search_messages,
    get_unread_summary,
)

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger("whatsapp-mcp")

mcp = FastMCP(
    "WhatsApp",
    instructions=(
        "Read-only WhatsApp MCP server. Search contacts and read messages from the local "
        "WhatsApp Desktop database. Sending messages is not supported."
    ),
)


# ──────────────────────────────────────────────────────────────────────────────
# Tools
# ──────────────────────────────────────────────────────────────────────────────


@mcp.tool(annotations=READ_ONLY)
def whatsapp_search_contacts(query: str) -> str:
    """Search WhatsApp contacts by name or phone number.

    Returns matching contacts with their JID, display name, and phone number.
    Use this to find a contact before reading their messages.

    Args:
        query: Name or phone number to search for (partial match supported).
    """
    refresh_db()
    return search_contacts(query)


@mcp.tool(annotations=READ_ONLY)
def whatsapp_list_chats(limit: int = 20, chat_type: str = "all") -> str:
    """List recent WhatsApp chats ordered by last message time.

    Args:
        limit: Number of chats to return (max 50).
        chat_type: Filter by 'dm', 'group', or 'all'.
    """
    refresh_db()
    return list_recent_chats(limit=limit, chat_type=chat_type)


@mcp.tool(annotations=READ_ONLY)
def whatsapp_get_messages(
    chat_jid: str,
    after: Optional[str] = None,
    before: Optional[str] = None,
    limit: int = 50,
    search_text: Optional[str] = None,
) -> str:
    """Get messages from a specific WhatsApp chat.

    Args:
        chat_jid: JID of the chat (from whatsapp_search_contacts or whatsapp_list_chats).
        after: Only messages after this datetime (ISO 8601). Defaults to 24h ago.
        before: Only messages before this datetime (ISO 8601). Defaults to now.
        limit: Max messages to return (max 200).
        search_text: Optional text to filter messages.
    """
    refresh_db()
    return get_messages(
        chat_jid=chat_jid,
        after=after,
        before=before,
        limit=limit,
        search_text=search_text,
    )


@mcp.tool(annotations=READ_ONLY)
def whatsapp_search_messages(
    query: str,
    chat_jid: Optional[str] = None,
    limit: int = 20,
) -> str:
    """Search for messages containing specific text across all chats.

    Args:
        query: Text to search for (case-insensitive).
        chat_jid: Optional - restrict search to a specific chat.
        limit: Max results (max 50).
    """
    refresh_db()
    return search_messages(query=query, chat_jid=chat_jid, limit=limit)


@mcp.tool(annotations=READ_ONLY)
def whatsapp_unread() -> str:
    """Get a summary of all unread WhatsApp messages.

    Returns chats with unread messages and recent message previews.
    Great for "catch me up" or "what did I miss" requests.
    """
    refresh_db()
    return get_unread_summary()


# ──────────────────────────────────────────────────────────────────────────────
# Resources
# ──────────────────────────────────────────────────────────────────────────────


@mcp.resource("whatsapp://unread")
def resource_unread() -> str:
    """Summary of unread WhatsApp messages."""
    refresh_db()
    return get_unread_summary()


@mcp.resource("whatsapp://chats")
def resource_chats() -> str:
    """Recent WhatsApp chats."""
    refresh_db()
    return list_recent_chats(limit=20)


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


def main():
    """Run the MCP server."""
    import argparse

    parser = argparse.ArgumentParser(description="WhatsApp MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse"],
        default="stdio",
        help="Transport protocol (default: stdio)",
    )
    args = parser.parse_args()

    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
