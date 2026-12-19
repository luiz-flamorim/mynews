"""Everything about the network: fetching from websites, and this computer's own address."""

from __future__ import annotations

import socket

import httpx

from mynews.config import Settings

# Asking how to reach this address tells us our own. It's reserved for documentation: never contacted.
OUTSIDE = ("192.0.2.1", 80)
THIS_COMPUTER = "127.0.0.1"


def http_client(settings: Settings) -> httpx.Client:
    """The client for every request: the same timeout and name everywhere."""
    return httpx.Client(timeout=settings.timeout_seconds, follow_redirects=True,
                        headers={"User-Agent": settings.user_agent})


def lan_ip() -> str:
    """This computer's address on the home network."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(OUTSIDE)   # sends nothing: it only picks the address that would be used
            return s.getsockname()[0]
        except OSError:
            return THIS_COMPUTER


def page_url(settings: Settings, day: str) -> str:
    """A day's web page, for the QR code."""
    return f"http://{settings.web['host'] or lan_ip()}:{settings.web['port']}/?date={day}"
