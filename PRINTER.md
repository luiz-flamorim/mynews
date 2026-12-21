# Thermal printer: Birch CV2 ("CV2-UN")

A quick reference for the My News printer: what it is, how it's connected, and what was tested.

## What it is

- **Sold as:** "58mm/80mm Thermal Receipt Printer, 300 mm/s, USB + LAN + RJ11, auto-cutter, beeper",
  model CV2-UN ([Amazon UK listing](https://www.amazon.co.uk/dp/B0FQKW3CDY)). It's the **Birch CV2**
  (retailer code BI-CV2-UN), which replaced the Birch CP-Q1.
- **Language:** ESC/POS, the Epson standard most receipt printers use.

| | 80 mm paper |
|---|---|
| Resolution | 203 dpi (8 dots per mm) |
| Printable width | 576 dots (72 mm) |
| Characters per line | 48 in the normal font, 64 in the small one |
| Speed | 300 mm/s |
| Extras | auto-cutter, beeper, cash-drawer port (not needed) |

## What was tested

| | Result |
|---|---|
| USB from a computer (macOS) | Works. No driver or printer setup needed |
| USB from the Raspberry Pi Zero 2 W | Works, through an OTG adapter. It shows up as `/dev/usb/lp0`; the user must be in the `lp` group |
| Text, accents, bold, QR code, pictures, cut | Work, with the python-escpos profile `TM-T20II` |
| Network (LAN) | Not tested |
| The printer's own QR command (`native_qr`) | Not tested. QR codes are sent as pictures, which always works |

- **USB ids:** vendor `0x1FC9` (NXP, the maker of its chip), product `0x2016`.
- **The first 1 cm of every print is blank.** That's the distance from the print head to the blade.

## Printing with it

- **`printstation/printer.py`** is a separate module with no links to the rest of My News: it works on its own
  in any project (ask first: see [LICENSE](LICENSE)). The top of the file explains how it works and has all its default settings. In short:

  ```python
  from printstation.printer import Receipt, ThermalPrinter

  receipt = Receipt(columns=48)
  receipt.center("HELLO", bold=True).rule("=")
  receipt.paragraph("A long text that wraps at the paper width", first="1. ", rest="   ")
  receipt.qr("https://example.com/").cut()

  print(receipt.to_text())                                                 # on screen, no printer
  ThermalPrinter(connection="usb", usb_device="/dev/usb/lp0").print(receipt)     # on paper
  ```

- **Test receipt:** `python -m printstation.printer` shows it on screen. `--usb /dev/usb/lp0`,
  `--usb-id 1fc9:2016` or `--network <printer-ip>` prints it.
- **The print station** (`printstation/`) prints your own photos and PDFs from a web page.
- **My News** sends the whole newspaper as one picture (`mynews/paper/`). Its printer settings are in
  `[printer]` in `config/settings.toml`.

## Good to know

- **Accents:** all the Portuguese letters are in the usual code pages (CP850, CP858, CP860), and
  python-escpos picks one by itself. If they print wrong, set `codepage` (try CP860, then CP858). Curly
  quotes and long dashes become plain ones, and emoji are dropped. The newspaper isn't affected: its text is
  drawn, not typed.
- **Profile:** don't use python-escpos's `default` profile. It assumes 42 characters per line.
- **Cache:** python-escpos writes a cache file when it's imported, by default in a new temporary folder
  each time. `printstation/printer.py` always points it at `cache_dir`.

## To use another USB printer

Every USB printer has two ids, a vendor and a product. With the printer connected and switched on:

- **On Linux or the Raspberry Pi:** `lsusb` lists them as `vendor:product`, e.g. `1fc9:2016`.
- **On macOS:** `ioreg -p IOUSB -l -w0` shows them as `idVendor` and `idProduct`, in decimal. To convert them:
  `python3 -c "print(hex(8137), hex(8214))"` gives `0x1fc9 0x2016`.

Try them with the test receipt, `python -m printstation.printer --usb-id 1fc9:2016`, then write them in
`config/settings.toml`, under `[printer]`: `usb_vendor_id = 0x1FC9` and `usb_product_id = 0x2016`. On the
Raspberry Pi the ids aren't needed: it uses `usb_device`, normally `/dev/usb/lp0`.

## To use it over the network

The Pi Zero has no network port, so the printer plugs into the router and the Pi reaches it over Wi-Fi.

1. Print the self-test page (on most models: hold FEED while switching on). It shows the IP address.
2. Reserve that address on the router, and check it: `nc -vz <printer-ip> 9100`.
3. Print the test receipt: `python -m printstation.printer --network <printer-ip>`.
4. In `config/settings.toml`, under `[printer]`, set `connection = "network"` and `host`.

## Links

- Birch CV2 (retailer): https://codeware.cz/en/cv2-pos-receipt-printer-with-autocutter-usb-lan-black_a_BI-CV2-UN.html
- Birch CP-Q1T datasheet, the older model: https://www.pcx.hu/pcx_upload/wholesalerDataSheets/5202.pdf
- python-escpos printer profiles: https://python-escpos.readthedocs.io/en/latest/printer_profiles/available-profiles.html
