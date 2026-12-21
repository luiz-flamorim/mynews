"""The print station's web server, with only the standard library.

    python -m printstation            # for every device on your home network
    python -m printstation --local    # for this computer only

    GET  /                     the page (web/)
    POST /upload               a file, as the request's body -> {"id", "kind", "pages"}
    GET  /preview.png?id=...   what will print, with the options in the address
    POST /print                {"id", options...} -> prints it

Only for your home network: never open it to the internet (there's no password).
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from printstation import config, files, render
from printstation.printer import PrinterError, Receipt, ThermalPrinter

WEB = Path(__file__).with_name("web")
PAGES = {"/": ("index.html", "text/html; charset=utf-8"), "/style.css": ("style.css", "text/css"),
         "/app.js": ("app.js", "text/javascript")}
PREVIEW_PAGES = 10                       # the preview shows at most this many pages
MB = 1024 * 1024
EVERY_IPV6, EVERY_IPV4, THIS_COMPUTER = "::", "0.0.0.0", "127.0.0.1"
OUTSIDE = ("192.0.2.1", 80)              # reserved for documentation: never contacted
printing = threading.Lock()              # one print at a time


class Handler(BaseHTTPRequestHandler):
    settings: dict

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        if url.path in PAGES:
            name, kind = PAGES[url.path]
            self.reply(200, (WEB / name).read_bytes(), kind)
        elif url.path == "/preview.png":
            self.answer(lambda: self.preview(dict(parse_qsl(url.query))))
        else:
            self.reply(404, b"Not found", "text/plain")

    def do_POST(self) -> None:
        if self.path == "/upload":
            self.answer(self.upload)
        elif self.path == "/print":
            self.answer(lambda: self.print(json.loads(self.body(MB) or b"{}")))
        else:
            self.reply(404, b"Not found", "text/plain")

    # --- What each address does ---

    def upload(self) -> dict:
        station = self.settings["printstation"]
        data = self.body(station["max_upload_mb"] * MB)
        if not data:
            raise ValueError("The file is empty.")
        path = files.keep(config.folder(self.settings), data, station["max_folder_mb"])
        return {"id": path.stem, "kind": path.suffix[1:], "pages": render.page_count(path)}

    def preview(self, values: dict) -> tuple[bytes, dict]:
        """The picture, with the page heights (for the page lines) and the paper length (for the Print bar)."""
        pages = self.pages(values)
        copies = render.Options.read({k: v for k, v in values.items() if k != "id"}).copies
        length = sum(page.height for page in pages) * copies / self.settings["printstation"]["dots_per_mm"]
        shown = pages[:PREVIEW_PAGES]
        png = io.BytesIO()
        render.stacked(shown).save(png, "PNG")
        return png.getvalue(), {"X-Pages": ",".join(str(page.height) for page in shown), "X-Length-Mm": f"{length:.0f}"}

    def print(self, values: dict) -> dict:
        options = render.Options.read({k: v for k, v in values.items() if k != "id"})
        pages = self.pages(values) * options.copies
        receipt = Receipt()
        for page in pages:
            receipt.image(page)
        printer = {**self.settings["printer"], "cache_dir": config.PROJECT_ROOT / self.settings["printer"]["cache_dir"]}
        with printing:
            ThermalPrinter(**printer).print(receipt.cut())
        return {"message": f"Printed: {len(pages)} page(s)."}

    # --- Shared ---

    def pages(self, values: dict) -> list:
        """The file's pages as they'll print. Raises ValueError if they're too long."""
        station = self.settings["printstation"]
        path = files.find(config.folder(self.settings), values.get("id", ""))
        options = render.Options.read({k: v for k, v in values.items() if k != "id"})
        pages = render.render(path, options, station["paper_dots"])
        length = sum(page.height for page in pages) * options.copies / station["dots_per_mm"]
        if length > station["max_length_mm"]:
            raise ValueError(f"That's {length / 10:.0f} cm of paper: more than {station['max_length_mm'] / 10:g} cm. "
                             "Make it smaller, or choose fewer pages or copies.")
        return pages

    def body(self, limit: float) -> bytes:
        size = int(self.headers.get("Content-Length") or 0)
        if size > limit:
            raise ValueError(f"The file is too big: {size / MB:.1f} MB, more than {limit / MB:g} MB.")
        return self.rfile.read(size)

    def answer(self, work) -> None:
        """Run it, and reply with its result, or with a plain message if something's wrong."""
        try:
            result = work()
        except KeyError:
            self.reply(404, json.dumps({"error": "That file is gone. Choose it again."}).encode(), "application/json")
        except (ValueError, PrinterError) as problem:
            self.reply(400, json.dumps({"error": str(problem)}).encode(), "application/json")
        else:
            if isinstance(result, tuple):
                self.reply(200, result[0], "image/png", result[1])
            else:
                self.reply(200, json.dumps(result).encode(), "application/json")

    def reply(self, status: int, body: bytes, kind: str, headers: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:
        pass


class EveryAddressServer(ThreadingHTTPServer):
    """Listens on IPv6 and IPv4 at once."""

    address_family = socket.AF_INET6

    def server_bind(self) -> None:
        with contextlib.suppress(OSError, AttributeError):
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def lan_ip() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(OUTSIDE)           # sends nothing: it only picks the address that would be used
            return s.getsockname()[0]
        except OSError:
            return THIS_COMPUTER


def main() -> None:
    parser = argparse.ArgumentParser(prog="printstation", description="A web page to print your own files.")
    parser.add_argument("--local", action="store_true", help="for this computer only, not your phone")
    args = parser.parse_args()

    Handler.settings = config.load()
    config.folder(Handler.settings)      # stops now if the folder is outside data/
    port = Handler.settings["printstation"]["port"]
    try:
        if args.local:
            server = ThreadingHTTPServer((THIS_COMPUTER, port), Handler)
        else:
            try:
                server = EveryAddressServer((EVERY_IPV6, port), Handler)
            except OSError:
                server = ThreadingHTTPServer((EVERY_IPV4, port), Handler)
    except OSError as exc:
        raise SystemExit(f"Can't use port {port}: {exc.strerror}. Is it already running? "
                         "Or change [printstation] port in config/settings.toml.") from None
    print("The print station is running. Open it at:")
    print(f"  on this computer:           http://localhost:{port}/")
    if not args.local:
        print(f"  on your phone (same Wi-Fi): http://{lan_ip()}:{port}/")
    print("Press Ctrl+C to stop.", flush=True)
    with server, contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()
