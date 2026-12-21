<div align="center">

# My News

**A small folded newspaper, printed at home every morning.**

![Python 3.11+](https://img.shields.io/badge/Python-3.11+-black?logo=python&logoColor=white)
![Raspberry Pi Zero 2 W](https://img.shields.io/badge/Raspberry%20Pi-Zero%202%20W-black?logo=raspberrypi&logoColor=white)
![Thermal printer, 80 mm](https://img.shields.io/badge/Thermal%20printer-80%20mm-black)

<img src="docs/newspaper.png" alt="The newspaper's pages: the cover, one paper's double page, the games and the back cover" width="820">

<sub>A sample with made-up stories: the cover, one paper's double page, the games and the back cover.</sub>

</div>

**A morning newspaper, the old-fashioned way.** Every morning, My News collects the front pages of your
favourite papers and prints them as a small folded newspaper on a thermal receipt printer: a cover, a
double page for each paper, a Sudoku and a word search, and a back cover. The QR code on the back opens
a simple web page on your phone with every story of the day and its link. It's written in Python and
runs on a Raspberry Pi Zero 2 W at home; a computer is used for testing and layout.

The aim is **the front page, not the news feed**: each paper's own selection of its most important
stories, in the editors' order, with no AI picking or ranking. It is **simple and modular**: a news
source is one settings file and one small scraper. It is **small and private**: it works on a 512 MB
Raspberry Pi, the web page is only reachable on your home Wi-Fi, and your sources and settings stay out
of git. And it keeps **two languages, no translation**: English and Portuguese stories are printed as
they are, accents included.

<table align="center">
  <tr>
    <td align="center"><img src="docs/photo-cover.jpg" alt="The cover" width="190"><br><sub>The cover</sub></td>
    <td align="center"><img src="docs/photo-spread.jpg" alt="A paper's double page" width="190"><br><sub>A paper's double page</sub></td>
    <td align="center"><img src="docs/photo-games.jpg" alt="Sudoku and word search" width="190"><br><sub>Sudoku and word search</sub></td>
    <td align="center"><img src="docs/photo-unfolded.jpg" alt="Folded, and before folding" width="190"><br><sub>Folded, and before folding</sub></td>
  </tr>
</table>

## The news belongs to its publishers

This project is for personal use at home. The stories and pictures it collects belong to the papers that
published them: print them for yourself, and please don't republish, share or sell them. If you enjoy a paper,
consider subscribing to it.

---
Contents: [Use](#use) · [Personalisation](#personalisation) · [Commands](#commands) · [Print station](#print-station) · [Sources](#sources) · [Configurations](#configurations) · [Licence](#licence)

---

## Use

On the Raspberry Pi it runs by itself: **every day at 06:30 it collects the news and prints the
newspaper.** Fold it like a W with the cover outside; small ticks mark the folds. Scan the QR code on the
back to read every story on your phone (same Wi-Fi). The web page is always on, at
`http://<pi-address>:8000`.

**Print it again**, from your computer:

```bash
ssh <user>@<pi-address> "cd mynews && source .venv/bin/activate && python -m mynews.paper --print"
```

**On your computer** (for testing and layout), from the project folder:

```bash
source .venv/bin/activate          # open the environment, once per terminal window
python -m mynews                   # collect today's news
python -m mynews.preview           # see the newspaper in your browser (Ctrl+C to stop)
python -m mynews.paper --print     # print it
python -m mynews.server            # the web page, at http://localhost:8000 (Ctrl+C to stop)
```

The preview always runs on your computer, because the Pi has no screen. It shows exactly the dots the printer would print. Reload it after changing the code, settings,
logo or fonts. You can pick a day, show the margins (they never print) or see all the pages unfolded.

While the environment is open, the terminal shows `(.venv)`. To close it, type `deactivate`.


## Personalisation

Make the newspaper yours in `config/settings.toml`. Everything here is optional: without it, the cover shows
the name "My News" and the back cover only the QR code and the games' answers.

<details>
<summary><b>What you can personalise</b></summary>

| What | Settings | Good to know |
|---|---|---|
| **The name** | `[cover]` `title` | Printed as text, when there's no logo |
| **Your logo** | `[cover]` `logo` | Replaces the name. Printed 58 mm wide and up to 20 mm high |
| **The back cover** | `[back]` `logo`, `title`, `picture`, `note` | A small logo (14 mm wide), a closing line, a drawing (29 mm wide) and the text under the QR code |
| **The fonts** | `[fonts]` `headline`, `text`, `numerals` | Font files (`.ttf` or `.otf`) whose licence allows it |
| **The weather** | `[weather]` `enabled`, `latitude`, `longitude` | Your place's coordinates |
| **The games** | `[games]` `enabled`, `sudoku_title`, `words_title`, `words_note` | Switch them off, or write the texts in your language |
| **The photos** | `[spread]` `photos` | Up to how many per paper |
| **The time** | `[schedule]` `daily_at` | When it's printed every morning |

</details>

**To use your own logo:** put the file in a `logo/` folder inside the project, and write its path in the
settings:

```toml
[cover]
logo = "logo/my-logo.svg"
```

Logos and drawings are **SVG files in black**, with any text converted to outlines. If a file is missing, the
newspaper is printed without it. Git ignores the `logo/` folder, so your logo is never published.

See the result before printing:

```bash
source .venv/bin/activate
python -m mynews.preview
```

### The font

The newspaper is set in **Source Serif 4**, designed by Frank Grießhammer for Adobe: bold for the headlines and
regular for the text. It's free and open source, so it comes with the project, in `mynews/paper/fonts/`.

- **The font:** [Source Serif on GitHub](https://github.com/adobe-fonts/source-serif), or
  [on Google Fonts](https://fonts.google.com/specimen/Source+Serif+4) to see it and try it
- **Its licence:** [SIL Open Font License](https://openfontlicense.org), with a copy next to the font files

**To use another font,** put its files (`.ttf` or `.otf`) in a `fonts/` folder inside the project, and write
their paths in the settings:

```toml
[fonts]
headline = "fonts/my-font-bold.otf"
text = "fonts/my-font-regular.otf"
numerals = "fonts/my-font-regular.otf"     # for figures that stand alone, like the temperature
```

Check that its licence allows this: fonts from a subscription often can't be copied to a Raspberry Pi. Git
ignores the `fonts/` folder, so your fonts are never published.

## Commands

**Print the newspaper:**

```bash
source .venv/bin/activate
python -m mynews.paper --print
```

It prints the newest collected day. The Raspberry Pi does this by itself every day at 06:30, right after
collecting the news.

<details>
<summary><b>All other commands</b></summary>

Open the environment first, once per terminal window. Every command has `--help`.

```bash
source .venv/bin/activate
```

| Command | What it does |
|---|---|
| `python -m mynews` | Collect every source that's on, the weather and the pictures |
| `python -m mynews --list` | Show every source and section, on or off |
| `python -m mynews --source folha` | Collect only this source, even if it's off. Repeat `--source` for more |
| `python -m mynews --stdout` | Show the news on screen instead of saving it |
| `python -m mynews.preview` | Preview the newspaper in your browser (on your computer, not the Pi) |
| `python -m mynews.paper` | Save the newspaper as an image: `data/print/paper.png` |
| `python -m mynews.paper --print --date 2026-12-18` | Print an older day |
| `python -m mynews.sudoku --count 6 --print` | Print 6 Sudokus, one per page, with the answers at the end. `--level 1` (easy) to `7` (hard) |
| `python -m mynews.server` | Start the web page for this computer and your phone (`Ctrl+C` to stop) |
| `python -m mynews.server --local` | Start the web page for this computer only |
| `python -m printstation` | Start the print station, to print your own files (`Ctrl+C` to stop) |
| `python -m printstation.clean` | Delete the files sent to the print station |

</details>


## Print station

A second, separate page on the Raspberry Pi to print **your own files**: photos and PDFs. Open
`http://<pi-address>:8002` on your phone or computer (same Wi-Fi), choose a file, and see exactly what will
print. Pick the size, turn it, choose photo or text style, make it lighter or darker, choose a PDF's pages and
the number of copies, then press **Print**.

Uploaded files stay on the Pi only until the night: the folder is emptied every day at `[printstation]
clear_at`, and never grows past `max_folder_mb` (50 MB). On your computer, start it with:

```bash
source .venv/bin/activate
python -m printstation
```

It's its own module, `printstation/`, which doesn't depend on the news: the whole folder can move to another
project. Its settings are `[printer]` and `[printstation]` in `config/settings.toml`.

## Sources

Collected now:

| Source | Sections | How |
|---|---|---|
| BBC News (`bbc_news`) | UK, Technology | RSS feeds |
| Folha de S.Paulo (`folha`) | Primeira página (front page) | The homepage, in the editors' order |

**A source is two files with the same name:**

| File | What it says |
|---|---|
| `config/sources/<name>.toml` | What to collect: the sections, each on or off, and how many stories. Private |
| `mynews/scrapers/<name>.py` | How to read that paper |

## Configurations

<details>
<summary><b>Install</b></summary>

1. **Python and the environment**

   You need Python 3.11 or newer. Check with `python3 --version`. Some computers come with an older
   one: if so, install a newer one (e.g. `brew install python@3.14`) and use it by name.

   ```bash
   cd "path/to/My News"     # the project folder; keep the quotes if the path has spaces
   python3.14 -m venv .venv
   source .venv/bin/activate
   PIP_NO_CACHE_DIR=1 pip install -r requirements.txt
   ```

   `.venv` is a folder inside the project that holds the libraries; nothing else has to be installed. If it
   breaks (e.g. after moving the project), delete it with `rm -rf .venv` and install again.

2. **Your private settings and sources**

   ```bash
   cp config/examples/settings.example.toml config/settings.toml
   ```

   Then add your first source: see **Adding a new source**, below. Git ignores your settings and sources, so they're
   never published.

3. **Check that it works**

   ```bash
   source .venv/bin/activate
   python -m mynews --list      # your sources and sections, each [on ] or [off]
   python -m mynews             # collect the news
   python -m mynews.preview     # see the newspaper
   ```

4. **The privacy check before commits**

   `tools/guardian.py` looks for secrets, personal details and private files before every commit. Switch it
   on once, and list your personal words (name, street, ...) in its private file:

   ```bash
   git config core.hooksPath .githooks
   cp config/examples/guardian.local.example.toml config/guardian.local.toml
   ```

   Check everything at any time with `python tools/guardian.py --all`.

</details>

<details>
<summary><b>Adding a new source</b></summary>

**To add one**, copy the two templates, change them, and check:

```bash
source .venv/bin/activate
cp config/examples/sources/example_paper.toml config/sources/my_paper.toml
cp config/examples/sources/example_paper.py mynews/scrapers/my_paper.py
python -m mynews --list
python -m mynews --source my_paper --stdout
```

Nothing else changes: the newspaper gets a new double page, and the web page a new section. If the paper
has RSS feeds, the scraper is ready as it is. If its front page has no feed, the scraper reads the
homepage: `mynews/scrapers/folha.py` is the example to follow.

**Top stories** are the ones printed. Choose how many with `top_items` in the source's file. It means
*up to*: with `top_items = 20`, a paper with only 8 stories gives 8. Several sections take turns
(UK 1, Technology 1, UK 2, ...).

</details>

<details>
<summary><b>Newspaper configuration</b></summary>

These settings are in `config/settings.toml`. Each one is explained in the file itself. Leave one out to use its default value, from
`config/examples/settings.example.toml`.

| Setting | What it does |
|---|---|
| `output_dir` | The folder for the collected news |
| `timeout_seconds`, `user_agent` | How long to wait for a website, and the name the app gives itself |
| `max_items_per_feed` | How many stories to read from each section |
| `top_items_per_source` | Up to how many top stories per source are printed |
| `[web]` `port`, `preview_port` | The ports of the web page and of the preview |
| `[web]` `host` | The address in the QR code: the Pi's IP address |
| `[printer]` `connection` | `"usb"` or `"network"` |
| `[printer]` `usb_device`, `usb_vendor_id`, `usb_product_id` | USB: the device on the Pi, or the printer's ids on a computer |
| `[printer]` `host`, `port` | Network: the printer's address |
| `[printer]` `timeout`, `profile`, `cut`, `cut_feed_lines`, `cache_dir` | Printer details |
| `[layout]` `page_mm`, `margin_mm`, `paper_mm`, `paper_dots`, `dots_per_mm` | The pages and the paper |
| `[fonts]` `headline`, `text`, `numerals` | The font files. Put your own in `fonts/` |
| `[cover]` `title`, `logo` | The newspaper's name, or your logo as an SVG |
| `[weather]` `enabled`, `latitude`, `longitude`, `api_url` | Today's weather on the cover (Open-Meteo, free, no key) |
| `[spread]` `photos` | Up to how many stories per source get a photo |
| `[games]` `enabled`, `sudoku_title`, `words_title`, `words_note` | The games' double page |
| `[back]` `logo`, `title`, `picture`, `note`, `answers_title` | The back cover |
| `[schedule]` `daily_at`, `wait_minutes` | When the Pi collects and prints, every day, and how long it keeps trying if there's no internet. Without any news, nothing is printed |
| `[schedule]` `restart_at` | Restart the Pi every day at this time, e.g. `"06:00"`. It cures a Wi-Fi that froze in the night. Empty = never |
| `[printstation]` `port`, `folder`, `max_folder_mb`, `clear_at`, `max_upload_mb`, `max_length_mm` | The print station: its port, where files are kept and for how long, and the biggest file and print |
| `[printstation]` `paper_dots`, `dots_per_mm` | The printer's printable width and resolution, for the print station |
| `[deploy]` `target`, `remote_dir` | The Pi's login, and the project's folder there |

</details>

<details>
<summary><b>The printer</b></summary>

My News was made for a Birch CV2, an 80 mm thermal receipt printer with an automatic cutter, connected by USB.
Yours may be different: most 80 mm receipt printers that understand ESC/POS, the usual language for these
printers, should work after changing a few settings. [PRINTER.md](PRINTER.md) has the details: what was
tested, how to find your printer's USB ids, and how to connect it over the network.

**To set up another printer**, change these in `config/settings.toml`; the code stays the same:
- `[printer]`: how it's connected (USB or network), its ids or address, its python-escpos `profile`, and the cut.
- `[layout]`: `dots_per_mm` and `paper_dots`, if its resolution or printable width is different.

Then print the test receipt, e.g. `python -m printstation.printer --usb-id <vendor>:<product>`. The code that talks to
the printer is all in `printstation/printer.py`. The pages are designed for 80 mm paper: for 58 mm, the sizes at the
top of the files in `mynews/paper/` would have to change too.

</details>

<details>
<summary><b>The code: what is where</b></summary>

| Where | What |
|---|---|
| `mynews/__main__.py` | Collects the day's news |
| `mynews/scrapers/` | One scraper per source, and the parts they share (`base.py`, `rss.py`) |
| `mynews/paper/` | The newspaper, one file per part, each with its design values at the top: |
| · `cover.py`, `spread.py`, `back.py` | The cover, a paper's double page, the back cover |
| · `sudoku.py`, `word_search.py` | The games, one file each. `games.py` puts them on their double page |
| · `output.py` | Saves the pages as an image and sends them to the printer |
| `mynews/sudoku.py` | A booklet of Sudokus, printed on its own |
| · `pictures.py` | Turns photos into black and white dots |
| · `layout.py`, `inside.py` | How to draw on the paper, and what the inside pages share |
| `mynews/weather.py` | Today's weather |
| `mynews/qr.py` | The QR code |
| `printstation/` | The print station, a module of its own: its page (`web/`), server, file handling and rendering |
| `printstation/printer.py` | The printer. Used by the newspaper and the print station, and works on its own |
| `mynews/server.py`, `web/` | The web page |
| `mynews/preview.py` | The preview |
| `mynews/config.py`, `net.py`, `storage.py`, `models.py` | Settings, network, saved files, the shape of a story |
| `deploy/` | Copies the project to the Raspberry Pi and sets it up |
| `data/` | The collected news: one file per day, and its pictures |

Shipped with the project: the Source Serif 4 font (OFL) and Tabler icons (MIT), each with its licence.

> **Reminder: two parts may become projects of their own.** Keep them self-contained, so they can be lifted out:
>
> - **The print station** (`printstation/`, with the printer): uses nothing from `mynews/`, only its own
>   `[printer]` and `[printstation]` settings.
> - **The Sudoku** (`mynews/sudoku.py` and the puzzle maker `mynews/paper/sudoku.py`): for now it borrows the
>   newspaper's page layout and fonts (`mynews/paper/`) and prints through the printer. To split it, take those along.

</details>

<details>
<summary><b>Raspberry Pi</b></summary>

<br>

The Raspberry Pi Zero 2 W is the project's real home. The printer plugs into its **USB** port (the inner
micro-USB one, through an OTG adapter). Use a good power supply (5V, at least 2.5A) and a short,
good-quality USB cable and adapter: the Pi Zero is sensitive to both.

The Pi needs Raspberry Pi OS Lite (64-bit), connected to your Wi-Fi, with SSH switched on.
`<pi-address>` below is its IP address. Reserve it for `mynews` on your router, so it never changes.

<details>
<summary><b>1. Copy the project and set it up</b></summary>

**On your computer**, in `config/settings.toml`:

```toml
[web]
host = "<pi-address>"            # the address in the QR code

[deploy]
target = "<user>@<pi-address>"
```

Then, from the project folder:

```bash
deploy/deploy.sh --setup
```

It copies the project to `~/mynews` on the Pi, installs the libraries (a few minutes), lets your user
print, and starts two services:
- `mynews-server`: the web page, always on.
- `mynews-daily`: collects the news and prints the newspaper every day at `[schedule] daily_at`. If the
  Pi is off at that time, it doesn't print later that day.
- `mynews-restart`: restarts the Pi every day at `[schedule] restart_at`, if it's set.
- `printstation`: the print station's page, always on. Its folder is emptied every day at `[printstation] clear_at`.

**The same by hand:**

```bash
rsync -av --delete --exclude-from=deploy/exclude.txt ./ <user>@<pi-address>:mynews/    # on your computer
bash ~/mynews/deploy/pi/setup.sh                                                       # on the Pi
```

If the connection drops during the installation, just run it again.

</details>

<details>
<summary><b>2. Connect the printer</b></summary>

Plug the printer into the Pi's **USB** port, switch it on, then on the Pi:

```bash
lsusb                      # should list: 1fc9:2016 NXP Semiconductors USB Printer P
groups                     # should include: lp (if not, log out and in again)
cd ~/mynews
source .venv/bin/activate
python -m printstation.printer --usb /dev/usb/lp0               # the test receipt
sudo systemctl start mynews-daily                         # collect and print, like every morning
```

</details>

</details>

<details>
<summary><b>Updating the Raspberry Pi</b></summary>

Change the code, sources and settings on your computer, never on the Pi. Try them there with the preview, then
sync the project to the Pi. The Pi gets an exact copy, so anything changed directly on it is replaced. The news
it has collected is never touched.

1. **Sync the files.** On your computer, from the project folder:

   ```bash
   rsync -av --delete --exclude-from=deploy/exclude.txt ./ <user>@<pi-address>:mynews/
   ```

2. **Update the Pi.** On the Pi (`ssh <user>@<pi-address>`):

   ```bash
   bash ~/mynews/deploy/pi/update.sh
   ```

   It updates the libraries and the services. It worked if it ends with a line like:

   ```
   Done. The web page is on, the Pi restarts at 06:00, and the newspaper is printed every day at 06:30.
   ```

3. **Print one now** (optional). On the Pi, this collects fresh news and prints it:

   ```bash
   sudo systemctl start mynews-daily
   ```

`deploy/deploy.sh` does steps 1 and 2 with one command, once `[deploy]` `target` is set to `<user>@<pi-address>`.

</details>

## Licence

**Please ask before using this project.** You're welcome to read the code and learn from it, but to use, copy,
change or publish it, you need permission first:
[open an issue](https://github.com/luiz-flamorim/mynews/issues) and say what you'd like to do. The details are
in [LICENSE](LICENSE). The font and the icons have their own, open licences.
