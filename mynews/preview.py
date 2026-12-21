"""See the newspaper in the browser instead of printing it.

    python -m mynews.preview      # opens the browser; Ctrl+C to stop

Reload the page to draw it again: changes to the code, settings, logo and fonts show up without
restarting. It shows exactly the dots the printer gets, on the full paper. Only this computer can
open it. The port is [web] preview_port in config/settings.toml.
"""

from __future__ import annotations

import contextlib
import json
import subprocess
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from mynews.config import PROJECT_ROOT, load_settings
from mynews.net import THIS_COMPUTER
from mynews.paper import PAPER_NAME
from mynews.paper.output import FOLDER
from mynews.storage import saved_days

PAGE = Path(__file__).with_name("preview.html")


class PreviewHandler(BaseHTTPRequestHandler):

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        try:
            if url.path == "/":
                self.reply(200, "text/html; charset=utf-8", PAGE.read_bytes())
            elif url.path == "/info.json":
                self.reply(200, "application/json", info())
            elif url.path == "/strip.png":
                self.reply(200, "image/png", draw(parse_qs(url.query).get("date", [""])[0]))
            else:
                self.reply(404, "text/plain", b"Not found")
        except SystemExit as problem:    # e.g. a typing mistake in the settings
            self.reply(500, "text/plain; charset=utf-8", str(problem).encode())

    def reply(self, status: int, kind: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:
        pass


def info() -> bytes:
    """The size of the paper and the days to choose from."""
    settings = load_settings()
    return json.dumps({"layout": settings.layout, "days": saved_days(settings.data_dir)}).encode()


def draw(day: str) -> bytes:
    """Draw the newspaper in a new process, so it always uses the code as it is now."""
    settings = load_settings()
    command = [sys.executable, "-m", "mynews.paper"]
    if day in saved_days(settings.data_dir):
        command += ["--date", day]
    run = subprocess.run(command, cwd=PROJECT_ROOT, capture_output=True, text=True)
    if run.returncode:
        raise SystemExit(run.stderr)
    return (settings.data_dir / FOLDER / f"{PAPER_NAME}.png").read_bytes()


def main() -> None:
    port = load_settings().web["preview_port"]
    try:
        server = ThreadingHTTPServer((THIS_COMPUTER, port), PreviewHandler)
    except OSError as exc:
        raise SystemExit(f"Can't use port {port}: {exc.strerror}. Is the preview already running in another "
                         "window? Or change [web] preview_port in config/settings.toml.") from None
    address = f"http://{THIS_COMPUTER}:{port}/"
    print(f"Newspaper preview: {address} (reload to draw it again, Ctrl+C to stop)", flush=True)
    webbrowser.open(address)
    with server, contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()


if __name__ == "__main__":
    main()
