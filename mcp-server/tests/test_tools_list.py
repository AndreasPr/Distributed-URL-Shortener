"""Protect the complete discovery result seen by an in-process MCP client."""

import asyncio
from pathlib import Path

from mcp.shared.memory import create_connected_server_and_client_session
from mcp_server.app import server


def test_tools_list_matches_master() -> None:
    async def discover() -> bytes:
        async with create_connected_server_and_client_session(server) as client:
            result = await client.list_tools()
        return (result.model_dump_json(by_alias=True, indent=2) + "\n").encode()

    expected = Path(__file__).with_name("tools-list.json")
    assert asyncio.run(discover()) == expected.read_bytes()
