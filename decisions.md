# Design decisions

This file records why the Storage Health Assistant is built the way it is, and what each choice costs. The project is a learning and portfolio piece about **REST APIs, MCP and tool integration**, so most decisions favor "easy to read and explain" over "feature-rich".

## 1. Two layers: a REST API and a thin MCP server

**Decision:** The real work (reading disks) lives in `rest_api.py`. `mcp_server.py` contains no disk logic; it only calls the REST API over HTTP and returns the text.

**Why:**
- The REST API is useful on its own. A browser, a script or another program can call it without MCP.
- Each layer can be tested separately: the browser for the API, `test_client.py` for the MCP part.
- It mirrors how MCP is used in practice, where a tool often wraps an existing service.

**Trade-offs:** An extra process must be running, and the MCP server fails if the API is down. (It reports that clearly instead of crashing, see decision 5.)

## 2. Standard library only for the REST layer

**Decision:** Use `http.server`, `shutil`, `json` and `os` instead of a framework such as FastAPI or Flask.

**Why:** There is nothing to install, and every step is visible: how a URL is matched, how JSON is written, how a status code is sent. That makes it a good way to learn what frameworks do for you.

**Trade-offs:**
- No automatic input validation, API docs page or async support.
- Only `GET` is implemented. Other methods get Python's default 501 response, which is not JSON.
- Routes are a plain dictionary, which is fine for two paths but would get awkward for many.

**Would change with more time:** FastAPI, once the API has more endpoints, for typed responses and a generated `/docs` page.

## 3. Bind to localhost

**Decision:** The server listens on `127.0.0.1`, not `0.0.0.0`.

**Why:** The API has no authentication. Binding to the loopback address means only programs on the same computer can reach it.

**Trade-offs:** It cannot be queried from another machine. Any local program can still read it, but the data exposed is only drive sizes.

## 4. MCP over stdio, launched by the client

**Decision:** `mcp_server.py` uses `FastMCP` and runs with the default stdio transport. The client starts it as a subprocess and talks to it through standard input and output.

**Why:** It is the simplest transport, needs no network port, and is what desktop AI apps use for local servers.

**Trade-offs:** Standard output belongs to the protocol, so the server must never use `print()`. A stray print would corrupt the messages. The file warns about this in its docstring.

## 5. Errors become readable text, not exceptions

**Decision:** If the REST API cannot be reached, `check_disk_usage` catches the error and returns a sentence such as "Could not reach the Storage Health API... Is rest_api.py running?"

**Why:** The reader of a tool result is an AI model. A clear message lets it tell the user what is wrong and what to do, whereas a crashed server tells it nothing.

**Trade-offs:** Only network-type errors (`URLError`, `OSError`) are caught. A reply that is not valid JSON would still raise an exception.

## 6. The tool's docstring is its interface

**Decision:** The description "Check total, used and free space (in GB) for every drive on this computer." is written for the AI, not only for humans.

**Why:** MCP sends the docstring to the client as the tool's description. The model reads it to decide when the tool is relevant, so a vague docstring means the tool is used at the wrong time or not at all.

## 7. Routes in a dictionary

**Decision:** `ROUTES = {"/": ..., "/disk/usage": get_disk_usage}` maps each path to a function.

**Why:** Adding a feature means writing one function and adding one line. The handler class stays the same.

**Trade-offs:** No support for URL parameters or different methods per route.

## 8. Finding drives by trying letters on Windows

**Decision:** On Windows, try `A:\` to `Z:\` and keep the ones that exist. On other systems, report only `/`.

**Why:** It needs no extra library and works on any Windows machine.

**Trade-offs:** Mounted volumes on Linux and macOS are missed. Probing letters might also be slow for disconnected network drives. The `psutil` library would list partitions properly on all systems, at the cost of a dependency.

## 9. GB means 1024³

**Decision:** Sizes are divided by `1024 ** 3` and labelled `_gb`.

**Why:** This matches what Windows Explorer reports.

**Trade-offs:** Strictly, these are gibibytes (GiB). A drive sold as "256 GB" will show a smaller number. Renaming the fields to `_gib` would be more precise.

## 10. A Python test client instead of the MCP Inspector

**Decision:** Test with `test_client.py`, a short script using the MCP Python SDK.

**Why:** The Inspector needs Node.js. A Python client keeps the whole project in one language and shows exactly what an MCP client does: initialize, list tools, call a tool.

**Trade-offs:** It is a manual check that prints output and asserts nothing. It does not replace automated tests.

## 11. Pin `mcp` below version 2

**Decision:** Install with `"mcp[cli]<2"`.

**Why:** The code imports `FastMCP` from `mcp.server.fastmcp`. In `mcp` 2.x that name was removed (renamed to `MCPServer`), so the server fails at startup and the client reports `Connection closed`. This was found while preparing this README, by running the project against the latest release.

**Trade-offs:** The project stays on the older line until it is migrated. The fix is to follow the official migration guide and update the import and server creation.
