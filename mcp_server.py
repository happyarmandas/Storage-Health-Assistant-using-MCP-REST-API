"""MCP layer: exposes the REST API to an AI client as a tool.

Note: this server talks to the client over stdout, so never use print()
here. Use the logging module (stderr) for debug output instead.
"""

import json
from urllib.error import URLError
from urllib.request import urlopen

from mcp.server.fastmcp import FastMCP

API_BASE = "http://127.0.0.1:8000"
# creating the server
mcp = FastMCP("storage-health")
# This creates an MCP server named storage-health. 
# FastMCP comes from the mcp package and handles the protocol details for you.

# calling the REST API
def call_api(path: str) -> dict:
    with urlopen(f"{API_BASE}{path}", timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))
# This is an ordinary web request, like your browser visiting http://127.0.0.1:8000/disk/usage. 
# It reads the reply and turns the JSON text into a Python dictionary.

# defining the tool
@mcp.tool()
def check_disk_usage() -> str:
    """Check total, used and free space (in GB) for every drive on this computer."""
    try:
        data = call_api("/disk/usage")
    except (URLError, OSError) as err:
        return (
            f"Could not reach the Storage Health API at {API_BASE}. "
            f"Is rest_api.py running? Details: {err}"
        )
    return json.dumps(data, indent=2)
# The @mcp.tool() line registers this function as a tool the AI can discover. 
# The docstring (the text in triple quotes) matters a lot, because the AI reads it to decide when to use the tool. 
# A vague docstring means the AI won't know when to call it.
# Inside, it calls the API and returns the result as text. 
# If the API isn't running, the try/except returns a friendly error message instead of crashing.

# starting the server
if __name__ == "__main__":
    mcp.run()
# By default this makes the server talk over stdio: it reads requests from standard input and writes replies to standard output. 
# That's why the file warns you never to use print(). 
# A stray print would corrupt the messages going back to the client.
# The client launches the file automatically.