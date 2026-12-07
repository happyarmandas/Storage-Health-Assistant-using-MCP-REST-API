# Storage Health Assistant (MCP + REST API)

A small Python project that shows how an AI client can use a real system through two clean layers: a **REST API** that reads disk usage from your computer, and an **MCP server** that exposes that API as a tool an AI can discover and call.

It is built to demonstrate three things: REST API design, the Model Context Protocol (MCP), and tool/system integration. The REST layer uses only the Python standard library, and the only third-party dependency is the `mcp` package.

## Demo

> **Where this output comes from:** it was captured by running the code on a **Linux** machine (Python 3.12, `mcp` 1.30.0), not on Windows. That is why it shows a single drive, `/`, instead of Windows drive letters.

**Terminal 1** starts the REST API and keeps running:

```text
$ python rest_api.py
Storage Health API running at http://127.0.0.1:8000  (Ctrl+C to stop)
127.0.0.1 - - [06/Dec/2026 23:24:08] "GET /disk/usage HTTP/1.1" 200 -
```

**Terminal 2** runs the MCP client. It launches the MCP server, asks what tools exist, and calls one:

```text
$ python test_client.py
Tools found:
  - check_disk_usage: Check total, used and free space (in GB) for every drive on this computer.

Calling check_disk_usage...

{
  "drives": [
    {
      "drive": "/",
      "total_gb": 251.97,
      "used_gb": 6.26,
      "free_gb": 9.85,
      "percent_used": 2.5
    }
  ]
}
```

(Log lines printed by the MCP library are omitted for brevity.)

**On Windows**, the code is written to report one entry per drive letter, such as `C:\` and `D:\`, using the same JSON structure. That code path was not run when capturing this output.

**If the REST API is not running**, the tool does not crash. It returns a message the AI can read and explain (also captured on Linux; the text after `Details:` differs by operating system):

```text
Could not reach the Storage Health API at http://127.0.0.1:8000. Is rest_api.py running? Details: <urlopen error [Errno 111] Connection refused>
```

## How it works

```mermaid
flowchart LR
    C[test_client.py<br/>MCP client] -- stdio --> M[mcp_server.py<br/>MCP server]
    M -- HTTP GET --> A[rest_api.py<br/>REST API]
    A -- shutil.disk_usage --> D[(Your drives)]
```

The project has three small programs, each with one job:

| File | Layer | Job |
|---|---|---|
| `rest_api.py` | REST API | Reads real disk sizes and serves them as JSON at `GET /disk/usage` |
| `mcp_server.py` | MCP server | Publishes a `check_disk_usage` tool and forwards each call to the REST API |
| `test_client.py` | MCP client | Starts the MCP server, lists its tools and calls one, like an AI app would |

One tool call travels like this:

```mermaid
sequenceDiagram
    participant C as test_client.py
    participant M as mcp_server.py
    participant A as rest_api.py
    participant D as Disk

    C->>M: start server as a subprocess (stdio)
    C->>M: initialize (handshake)
    C->>M: tools/list
    M-->>C: check_disk_usage + its description
    C->>M: tools/call check_disk_usage
    M->>A: GET /disk/usage
    A->>D: shutil.disk_usage(drive)
    D-->>A: sizes in bytes
    A-->>M: JSON in GB
    M-->>C: JSON text
```

**Why two layers?** The REST API does the real work and is useful on its own (a browser or any script can call it). The MCP server stays thin: it only translates "an AI asked for a tool" into "make an HTTP request". Each layer can be tested separately.

**The tool description matters.** The AI decides when to use `check_disk_usage` by reading its docstring, so that sentence is effectively the tool's interface.

### REST API

| Method and path | Response |
|---|---|
| `GET /` | `{"status": "ok", "endpoints": ["/disk/usage"]}` |
| `GET /disk/usage` | `{"drives": [{"drive", "total_gb", "used_gb", "free_gb", "percent_used"}]}` |
| any unknown path | `404` with `{"error": "No route for /path"}` |
| any method other than `GET` | `501` (Python's default "unsupported method" response) |

Query strings (like `?x=1`) are ignored.

### MCP tools

| Tool | Arguments | Returns |
|---|---|---|
| `check_disk_usage` | none | Pretty-printed JSON from `/disk/usage`, or a readable error message if the API is unreachable |

## Quickstart

**Requirements:** Python 3.10 or newer. Developed with VS Code on Windows. The output shown in this README was captured on Linux with Python 3.12 and `mcp` 1.30.0.

```powershell
# 1. Get the code
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>

# 2. Create and activate a virtual environment
py -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install the one dependency (note the version pin, explained below)
py -m pip install "mcp[cli]<2"
```

Then use **two terminals**, both with the virtual environment activated.

**Terminal 1** (leave it running):

```powershell
python rest_api.py
```

Open http://127.0.0.1:8000/disk/usage in a browser to check that the API returns your drives.

**Terminal 2:**

```powershell
python test_client.py
```

Press `Ctrl+C` in terminal 1 when you are done.

> **Why `mcp<2`?** The code imports `FastMCP` from `mcp.server.fastmcp`. Version 2 of the `mcp` package renamed it, so an unpinned `pip install mcp` installs a version where `mcp_server.py` fails to start. The client then reports `Connection closed`. Moving to version 2 is listed under [Next steps](#next-steps).

### Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `Could not reach the Storage Health API` | `rest_api.py` is not running. Start it in terminal 1 |
| `MCPError: Connection closed` or `No module named 'mcp.server.fastmcp'` | You have `mcp` 2.x. Run `py -m pip install "mcp[cli]<2"`. Check with `py -m pip show mcp` |
| `ModuleNotFoundError: No module named 'mcp'` | The virtual environment is not activated, or the install did not finish |
| `Address already in use` when starting the API | An old copy is still running on port 8000. Close it, or change `PORT` in `rest_api.py` and `API_BASE` in `mcp_server.py` |
| `can't open file ... No such file or directory` | The terminal is not in the project folder. Run `dir` and check the files are listed |

## Design decisions

The short version:

- **Two layers, not one.** Real work lives in a REST API; MCP is a thin adapter on top.
- **Standard library for the REST layer.** No framework to install, so every line of the server is visible.
- **Localhost only.** The API binds to `127.0.0.1` so other machines on the network cannot reach it.
- **Errors become text.** The tool returns a readable message instead of raising, so the AI can explain the problem.
- **A Python MCP client** for testing, so no Node.js tooling is needed.

Reasons and trade-offs for each are in [docs/decisions.md](docs/decisions.md).

## Limitations

- **Only reports capacity.** Despite the name, there is one read-only endpoint and one tool. There is no drive health data (such as SMART), no speed tests and no history yet.
- **Linux and macOS show only `/`.** Other mounted drives are not listed.
- **Windows drive detection is untested here.** The tests behind this README ran on Linux, so the Windows drive-letter code path has not been exercised.
- **Units are labelled GB but computed as GiB** (divided by 1024³), which matches what Windows Explorer shows but not the decimal GB on drive packaging.
- **`used` plus `free` may not equal `total`.** On the Linux machine used for testing, 6.26 + 9.85 did not add up to 251.97, because of how that filesystem reports reserved space. `percent_used` is calculated as used divided by total.
- **Unhandled edge cases.** A drive that reports a total size of zero would cause a division by zero in `rest_api.py`, and a non-JSON reply would raise an uncaught error in `mcp_server.py`. Neither was seen in testing.
- **No automated tests or CI.** `test_client.py` is a manual check: it prints results but asserts nothing.
- **Hard-coded port.** `8000` appears in both `rest_api.py` and `mcp_server.py`.
- **No authentication.** Safety relies on binding to localhost. The data exposed is only drive sizes, but any program on the same computer can read it.
- **`GET` only.** Other HTTP methods get Python's default plain 501 response, not JSON.
- **Pinned to `mcp` 1.x** and the stdio transport only.

## Next steps

- Add `pytest` tests for `get_disk_usage` and the routes, and a GitHub Actions workflow that runs them on every push.
- Add a read/write speed test endpoint and store results in SQLite, then a tool that compares the latest run with previous ones.
- Read drive health (SMART) data where available.
- Read the port from an environment variable so it is defined in one place.
- Guard the edge cases above (zero-size drives, invalid JSON).
- Migrate to `mcp` 2.x, following the [official migration guide](https://py.sdk.modelcontextprotocol.io/v2/migration/).

## Acknowledgements

- [Model Context Protocol](https://modelcontextprotocol.io/) documentation and the [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).
- The Python standard library docs for [`http.server`](https://docs.python.org/3/library/http.server.html) and [`shutil.disk_usage`](https://docs.python.org/3/library/shutil.html#shutil.disk_usage).
- Built in Visual Studio Code.
