"""Thermal receipt printer: build a receipt, preview it as text, or print it (ESC/POS).

A self-contained module. It imports nothing from the rest of the project, so it works on its own in
another project (ask first: see LICENSE). Written for an 80 mm ESC/POS printer (Birch CV2, see PRINTER.md), but it
works with most Epson-compatible receipt printers.

HOW IT WORKS
------------
1. Build a Receipt: a list of lines, plus QR codes, pictures and a paper cut, at a fixed width.
2. Preview it:  receipt.to_text() gives the receipt as plain text, exactly as wide as the paper.
3. Print it:    ThermalPrinter(...).print(receipt) sends it to the printer.

Text is cleaned for the printer automatically: Portuguese and other Latin accents are kept,
curly quotes / long dashes / "…" become plain characters, and emoji are dropped.

EXAMPLE
-------
    from printstation.printer import Receipt, ThermalPrinter

    receipt = Receipt(columns=48)
    receipt.rule("=")
    receipt.center("MY NEWS", bold=True)
    receipt.rule("=")
    receipt.paragraph("1. A long headline that wraps neatly at the paper width", rest="   ")
    receipt.blank()
    receipt.qr("https://example.com/", caption="Scan me")
    receipt.cut()

    print(receipt.to_text())                                     # preview, no printer needed

    printer = ThermalPrinter(connection="network", host="PRINTER-IP")
    printer.print(receipt)                                       # the real printer

TRY IT FROM THE TERMINAL
------------------------
    python -m printstation.printer                         # preview of a test receipt
    python -m printstation.printer --network <printer-ip>  # print the test receipt over the network
    python -m printstation.printer --usb /dev/usb/lp0      # print it over USB (Linux / Raspberry Pi)
    python -m printstation.printer --usb-id 1fc9:2016      # print it over USB by vendor:product id (Mac too)

NEEDS
-----
Previewing needs only Python 3.11+. Printing needs `python-escpos` (pip install python-escpos==3.1),
imported only when printing. Without it, print() says so clearly.
USB by vendor/product id also needs `pyusb` and the libusb library. `pip install libusb-package`
brings libusb along, so nothing has to be installed system-wide (this is how it works on a Mac).
To find the ids: on a Mac, `ioreg -p IOUSB -l -w0` (idVendor / idProduct, in decimal); on Linux, `lsusb`.

CONFIGURATION
-------------
The settings below are the DEFAULTS. Pass different values when you create a Receipt or a
ThermalPrinter. (My News and the print station pass their own values from [printer] in
config/settings.toml, so you change them there, not here.)
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import sys
import textwrap
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

# ── Default settings ────────────────────────────────────────────────────────────────────────

COLUMNS = 48                 # characters per line: 48 on 80 mm paper (Font A), 32 on 58 mm
CONNECTION = "network"       # "network" (LAN cable to the router) or "usb"
HOST = ""                    # the printer's IP address on the network (connection "network")
PORT = 9100                  # the standard network port for receipt printers
USB_DEVICE = "/dev/usb/lp0"  # where Linux shows a USB printer (connection "usb")
USB_VENDOR_ID = 0            # if USB_DEVICE doesn't exist on this computer (e.g. a Mac), find
USB_PRODUCT_ID = 0           # the printer by its ids: 0x1FC9 and 0x2016 for the Birch CV2
TIMEOUT = 10                 # seconds to wait for the printer before giving up
PROFILE = "TM-T20II"         # python-escpos printer profile: an Epson 80 mm, 576 dots wide
CODEPAGE = ""                # "" = chosen automatically; or force one, e.g. "CP860" or "CP858"
NATIVE_QR = False            # True = the printer draws the QR itself (sharper, if supported);
                             # False = the QR is sent as an image (works on every printer)
QR_SIZE = 6                  # QR module size, 1-16: bigger = larger code on paper
CUT = True                   # cut the paper at the end (printers with an auto-cutter)
CUT_FEED_LINES = 0           # blank lines before the cut. 0 = cut right after the print
                             # (the printer still feeds the paper up to its blade)
CACHE_DIR = ".escpos-cache"  # where python-escpos keeps its cache (see note below)

# Characters are checked against this code page: what it can't show, the printer can't print.
CHECK_CODEPAGE = "cp858"

# Note on CACHE_DIR: python-escpos writes a cache file when it's imported. Without a folder set,
# it makes a new folder in the system temp directory on every run. This module always points it
# at CACHE_DIR instead (relative paths are relative to the folder you run Python from).

# ── Text cleaning ───────────────────────────────────────────────────────────────────────────

_PLAIN = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u2032": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"', "\u2033": '"',
    "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-", "\u2015": "-",
    "\u2026": "...", "\u2022": "*", "\u00a0": " ", "\u2009": " ", "\u202f": " ",
})


def printable(text: str | None, codepage: str = CHECK_CODEPAGE) -> str:
    """Text the printer can print: one line, accents kept, plain punctuation, no emoji."""
    text = unicodedata.normalize("NFC", text or "").translate(_PLAIN)
    text = "".join(ch for ch in text if ch.isspace() or _fits(ch, codepage))
    return " ".join(text.split())


def _fits(ch: str, codepage: str) -> bool:
    try:
        ch.encode(codepage)
        return True
    except UnicodeEncodeError:
        return False


# ── The receipt ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Line:
    text: str
    bold: bool = False


@dataclass
class QR:
    data: str                  # what the code holds, e.g. a web address
    caption: str = ""          # shown in the text preview in place of the code


@dataclass
class Picture:
    image: object              # a Pillow image or an image file path, at most the paper width in dots
    caption: str = ""          # shown in the text preview in place of the picture


@dataclass
class Cut:
    pass


@dataclass
class Receipt:
    """What to print, top to bottom. Every text line already fits `columns`."""

    columns: int = COLUMNS
    items: list = field(default_factory=list)

    def line(self, text: str = "", bold: bool = False) -> Receipt:
        """One line, cut to the paper width if it's too long."""
        self.items.append(Line(printable(text)[: self.columns], bold))
        return self

    def blank(self, count: int = 1) -> Receipt:
        for _ in range(count):
            self.items.append(Line(""))
        return self

    def center(self, text: str, bold: bool = False) -> Receipt:
        self.items.append(Line(printable(text)[: self.columns].center(self.columns).rstrip(), bold))
        return self

    def rule(self, char: str = "-") -> Receipt:
        """A full-width line of `char`, e.g. "=" or "-"."""
        self.items.append(Line(char * self.columns))
        return self

    def paragraph(self, text: str | None, first: str = "", rest: str = "", bold: bool = False) -> Receipt:
        """Text wrapped at the paper width. `first` starts the first line (e.g. "1. "),
        `rest` starts the others (e.g. "   " to line up under it). Empty text adds nothing."""
        for wrapped in textwrap.wrap(printable(text), self.columns,
                                     initial_indent=first, subsequent_indent=rest):
            self.items.append(Line(wrapped, bold))
        return self

    def qr(self, data: str, caption: str = "") -> Receipt:
        """A QR code, centred. `caption` is only for the text preview."""
        self.items.append(QR(data, caption))
        return self

    def image(self, image, caption: str = "") -> Receipt:
        """A picture (a Pillow image or a file path), printed as it is. Black and white works best;
        grey is dithered. It must not be wider than the paper in dots (576 on 80 mm paper)."""
        self.items.append(Picture(image, caption))
        return self

    def cut(self) -> Receipt:
        self.items.append(Cut())
        return self

    def to_text(self) -> str:
        """The receipt as plain text, for previews and tests."""
        out = []
        for item in self.items:
            if isinstance(item, Line):
                out.append(item.text)
            elif isinstance(item, QR):
                label = f"[ QR code: {item.caption} ]" if item.caption else "[ QR code ]"
                out.append(label.center(self.columns).rstrip())
            elif isinstance(item, Picture):
                label = f"[ image: {item.caption} ]" if item.caption else "[ image ]"
                out.append(label.center(self.columns).rstrip())
            elif isinstance(item, Cut):
                out.append("- - cut " + "- " * ((self.columns - 8) // 2))
        return "\n".join(out).rstrip() + "\n"


# ── The printer ─────────────────────────────────────────────────────────────────────────────

@dataclass
class ThermalPrinter:
    """Sends a Receipt to an ESC/POS printer. Every setting defaults to the values at the top."""

    connection: str = CONNECTION
    host: str = HOST
    port: int = PORT
    usb_device: str = USB_DEVICE
    usb_vendor_id: int = USB_VENDOR_ID
    usb_product_id: int = USB_PRODUCT_ID
    timeout: float = TIMEOUT
    profile: str = PROFILE
    codepage: str = CODEPAGE
    native_qr: bool = NATIVE_QR
    qr_size: int = QR_SIZE
    cut: bool = CUT
    cut_feed_lines: int = CUT_FEED_LINES
    cache_dir: str | Path = CACHE_DIR

    def print(self, receipt: Receipt) -> None:
        """Print the receipt. Raises PrinterError with a plain message if something goes wrong."""
        device = self._open()
        try:
            if self.codepage:
                device.charcode(self.codepage)
            for item in receipt.items:
                if isinstance(item, Line):
                    device.set(bold=item.bold)
                    device.text(item.text + "\n")
                elif isinstance(item, QR):
                    device.set(align="center", bold=False)
                    device.qr(item.data, size=self.qr_size, native=self.native_qr,
                              center=not self.native_qr)
                    device.set(align="left")
                elif isinstance(item, Picture):
                    device.image(item.image)
            device.set(bold=False)
            if self.cut and any(isinstance(i, Cut) for i in receipt.items):
                if self.cut_feed_lines:
                    device.print_and_feed(self.cut_feed_lines)
                device.cut(feed=False)   # GS V 66 0: feed just to the blade, then cut
        except Exception as exc:   # python-escpos and sockets raise many kinds of errors
            raise PrinterError(f"printing failed: {exc}") from exc
        finally:
            device.close()

    def _open(self):
        if self.connection not in ("network", "usb"):
            raise PrinterError(f"unknown connection {self.connection!r}: use 'network' or 'usb'")
        if self.connection == "network" and not self.host:
            raise PrinterError("no printer address: set the host (the printer's IP)")
        escpos = _import_escpos(self.cache_dir)
        try:
            if self.connection == "network":
                return escpos.Network(self.host, port=self.port, timeout=self.timeout,
                                      profile=self.profile)
            # USB: the device file if this computer has one (Linux, the Raspberry Pi),
            # otherwise the vendor/product ids (a Mac). So one setting works on both.
            if self.usb_device and Path(self.usb_device).exists():
                return escpos.File(self.usb_device, profile=self.profile)
            if self.usb_vendor_id and self.usb_product_id:
                return escpos.Usb(self.usb_vendor_id, self.usb_product_id,
                                  usb_args=_usb_backend(), profile=self.profile)
            raise PrinterError(f"USB printer not found: no {self.usb_device} and no USB ids set. "
                               "Is it switched on and plugged in?")
        except PrinterError:
            raise
        except Exception as exc:
            raise PrinterError(f"can't reach the printer ({self.connection}): {exc}") from exc


class PrinterError(Exception):
    """Something went wrong talking to the printer. The message says what."""


def _import_escpos(cache_dir: str | Path):
    if importlib.util.find_spec("escpos") is None:
        raise PrinterError("python-escpos isn't installed: pip install python-escpos==3.1")
    # Point the library's cache at our folder BEFORE importing it (see CACHE_DIR above).
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    os.environ["ESCPOS_CAPABILITIES_PICKLE_DIR"] = str(cache.resolve())
    from escpos import printer as escpos_printer
    return escpos_printer


def _usb_backend() -> dict:
    """Use the libusb that comes with `libusb-package`, if installed; else pyusb finds its own."""
    try:
        import libusb_package
    except ImportError:
        return {}
    backend = libusb_package.get_libusb1_backend()
    return {"backend": backend} if backend else {}


# ── Test receipt (python -m printstation.printer) ─────────────────────────────────────────────────

def test_receipt(columns: int = COLUMNS) -> Receipt:
    r = Receipt(columns)
    r.rule("=").center("PRINTER TEST", bold=True).rule("=").blank()
    r.line("Normal text, then bold:").line("Bold line", bold=True).blank()
    r.line("Accents: ã õ ç á é í ó ú à â ê ô ü")
    r.line("ACENTOS: Ã Õ Ç Á É Í Ó Ú À Â Ê Ô Ü")
    r.line("Cleaned: “quotes” – dash … emoji 🙂 gone").blank()
    r.paragraph("A long paragraph wraps at the paper width, so you can check that the "
                "number of columns matches the paper.", first="1. ", rest="   ")
    r.line("|" + "-" * (columns - 2) + "|").blank()
    r.qr("https://example.com/", caption="https://example.com/").blank().cut()
    return r


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="printstation.printer", description="Preview or print a test receipt.")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--network", metavar="IP", help="print over the network to this printer IP")
    where.add_argument("--usb", metavar="DEVICE", help=f"print over USB, e.g. {USB_DEVICE}")
    where.add_argument("--usb-id", metavar="VID:PID", help="print over USB by ids, e.g. 1fc9:2016 (hex)")
    parser.add_argument("--columns", type=int, default=COLUMNS, help=f"characters per line (default {COLUMNS})")
    args = parser.parse_args(argv)

    receipt = test_receipt(args.columns)
    if not (args.network or args.usb or args.usb_id):
        sys.stdout.write(receipt.to_text())
        return 0
    if args.network:
        printer = ThermalPrinter(connection="network", host=args.network)
    elif args.usb:
        printer = ThermalPrinter(connection="usb", usb_device=args.usb)
    else:
        try:
            vid, pid = (int(part, 16) for part in args.usb_id.split(":"))
        except ValueError:
            parser.error(f"--usb-id must look like 1fc9:2016, not {args.usb_id!r}")
        printer = ThermalPrinter(connection="usb", usb_vendor_id=vid, usb_product_id=pid)
    try:
        printer.print(receipt)
    except PrinterError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print("Test receipt sent to the printer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
