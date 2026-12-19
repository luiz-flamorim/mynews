"""The news page's web server, with only the standard library.

    python -m mynews.server            # for every device on your home network
    python -m mynews.server --local    # for this computer only

It serves two folders and nothing else, so your settings stay private:

    /          web/    the page
    /data/     data/   the collected news

The port is [web] port in config/settings.toml. The QR codes use the same one.
Only for your home network: never open it to the internet (there's no password).
"""

from __future__ import annotations

import argparse
import contextlib
import posixpath
import socket
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from mynews.config import PROJECT_ROOT, SETTINGS_FILE, load_settings
from mynews.net import THIS_COMPUTER, lan_ip

WEB_DIR = PROJECT_ROOT / "web"
DATA_PATH = "/data"
NOT_FOUND = str(WEB_DIR / "not-found")   # doesn't exist, so the answer is "404"
EVERY_IPV6, EVERY_IPV4 = "::", "0.0.0.0"


class NewsHandler(SimpleHTTPRequestHandler):

    def __init__(self, *args, data_dir: Path, **kwargs):
        self.data_dir = data_dir
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def translate_path(self, path: str) -> str:
        """The file for an address."""
        clean = posixpath.normpath(unquote(urlsplit(path).path))
        if clean != DATA_PATH and not clean.startswith(f"{DATA_PATH}/"):
            return super().translate_path(path)
        file = (self.data_dir / clean.removeprefix(DATA_PATH).lstrip("/")).resolve()
        return str(file) if file.is_relative_to(self.data_dir) else NOT_FOUND   # nothing outside data/

    def list_directory(self, path: str) -> None:
        self.send_error(404)             # never show what's in a folder

    def end_headers(self) -> None:
        if urlsplit(self.path).path.endswith(".json"):
            self.send_header("Cache-Control", "no-cache")   # new stories show up straight away
        super().end_headers()


class EveryAddressServer(ThreadingHTTPServer):
    """Listens on IPv6 and IPv4 at once. Safari often tries IPv6 first for "localhost"."""

    address_family = socket.AF_INET6

    def server_bind(self) -> None:
        with contextlib.suppress(OSError, AttributeError):
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def make_server(port: int, local: bool, handler) -> ThreadingHTTPServer:
    if local:
        return ThreadingHTTPServer((THIS_COMPUTER, port), handler)
    if socket.has_ipv6:
        with contextlib.suppress(socket.gaierror):
            return EveryAddressServer((EVERY_IPV6, port), handler)
    return ThreadingHTTPServer((EVERY_IPV4, port), handler)


def main() -> None:
    parser = argparse.ArgumentParser(prog="mynews.server", description="Serve the news page.")
    parser.add_argument("--local", action="store_true", help="for this computer only, not your phone")
    args = parser.parse_args()

    settings = load_settings()
    port = settings.web["port"]
    data_dir = settings.data_dir.resolve()
    if SETTINGS_FILE.resolve().is_relative_to(data_dir):
        raise SystemExit("output_dir in config/settings.toml can't be a folder that holds your settings.")
    handler = partial(NewsHandler, data_dir=data_dir)
    try:
        server = make_server(port, args.local, handler)
    except OSError as exc:
        raise SystemExit(f"Can't use port {port}: {exc.strerror}. Is the server already running in another "
                         "window? Or change [web] port in config/settings.toml.") from None

    print("The news page is running. Open it at:")
    print(f"  on this computer:           http://localhost:{port}/")
    if not args.local:
        print(f"  on your phone (same Wi-Fi): http://{lan_ip()}:{port}/")
    print("Press Ctrl+C to stop.", flush=True)
    with server, contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()


if __name__ == "__main__":
    main()
