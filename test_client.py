"""A tiny MCP client written in Python

It starts mcp_server.py, lists its tools, and calls check_disk_usage.
Make sure rest_api.py is already running in another terminal.

Run:  python test_client.py
"""

import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])
# This describes how to launch the server: "run mcp_server.py with the same Python I'm using." 
# sys.executable is the path to your venv's Python, so the right packages are available.
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
    # The first line starts mcp_server.py as a background process and connects to it through two channels (read and write). 
    # The second wraps those channels in a session that understands MCP messages.
            await session.initialize() # handshake

            tools = await session.list_tools() # "what do you offer"
            print("Tools found:")
            for tool in tools.tools: 
                print(f"  - {tool.name}: {tool.description}")

            print("\nCalling check_disk_usage...\n")
            result = await session.call_tool("check_disk_usage", {}) # run this one
            print(result.content[0].text)
# These are the three core steps of every MCP conversation: introduce yourself, ask for the menu, order something. 
# Behind the scenes the messages are in a format called JSON-RPC, with names like tools/list and tools/call.
# The async/await keywords are there because the client waits on another process. asyncio.run(main()) at the bottom starts the whole thing.


if __name__ == "__main__":
    asyncio.run(main())