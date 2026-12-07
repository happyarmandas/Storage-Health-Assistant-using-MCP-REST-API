"""REST API layer, built with only the Python standard library.

Run:  python rest_api.py
Test: open http://127.0.0.1:8000/disk/usage in a browser
"""

import json
import os
import shutil
import string
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Setup the host and port for the server to listen on
HOST = "127.0.0.1"
# 127.0.0.1 means "this computer only", so nobody else on your network can reach it
PORT = 8000
# PORT = 8000 is the door number the server listens on. Together they make the address http://127.0.0.1:8000
GB = 1024 ** 3

# Find the drive roots to check: C:\, D:\ ... on Windows, or / elsewhere.
def list_roots():
    """Drive roots to check: C:\\, D:\\ ... on Windows, or / elsewhere."""
    if os.name == "nt":
        return [f"{letter}:\\" for letter in string.ascii_uppercase
                if os.path.exists(f"{letter}:\\")]
    return ["/"]
# On Windows (os.name == "nt"), drives are letters. 
# The function tries A:\ through Z:\ and keeps the ones that exist, such as C:\ and D:\. 
# On Mac or Linux there's one root, /

# Get disk usage for each drive root (reading the sizes in bytes and converting to GB)
def get_disk_usage():
    drives = []
    for root in list_roots():
        try:
            usage = shutil.disk_usage(root)
        except OSError:
            continue  # skip empty card readers, locked drives, etc.
        drives.append({
            "drive": root,
            "total_gb": round(usage.total / GB, 2),
            "used_gb": round(usage.used / GB, 2),
            "free_gb": round(usage.free / GB, 2),
            "percent_used": round(usage.used / usage.total * 100, 1),
        })
    return {"drives": drives}
# This code returns total, used and free space in bytes. Bytes are huge numbers, so the code divides by GB (1024³) to convert and rounds to 2 decimals. 
# The try/except OSError skips drives that can't be read, like an empty card reader, instead of crashing.

# the routes table
ROUTES = {
    "/": lambda: {"status": "ok", "endpoints": ["/disk/usage"]},
    "/disk/usage": get_disk_usage,
}
#This is a dictionary mapping a URL path to the function that handles it. 
# To add a new feature later, such as a speed test, you add a function and one line here.

# The request handler
class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        handler = ROUTES.get(path)
        if handler is None:
            self._send_json(404, {"error": f"No route for {path}"})
        else:
            self._send_json(200, handler())
# Python's built-in web server calls do_GET automatically whenever someone makes a GET request.
# The code strips any ?... part from the URL, looks the path up in ROUTES, and runs the matching function. 
# If there's no match, it replies with a 404 error.
# _send_json builds the reply: a status code (200 = OK), headers saying "this is JSON", then the data itself.

# starting it up
if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Storage Health API running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
# This creates the server and keeps it running in a loop, waiting for requests until you press Ctrl+C. 
# That's why your first terminal seems "stuck". It's supposed to stay running.
