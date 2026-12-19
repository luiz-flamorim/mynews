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

---
Contents: [Use](#use) · [Commands](#commands) · [Sources](#sources) · [Configurations](#configurations)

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
| `python -m mynews.server` | Start the web page for this computer and your phone (`Ctrl+C` to stop) |
| `python -m mynews.server --local` | Start the web page for this computer only |

</details>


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

   Then add your first source: see [Sources](#sources). Git ignores your settings and sources, so they're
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
| `[schedule]` `daily_at` | When the Pi collects and prints, every day |
| `[deploy]` `target`, `remote_dir` | The Pi's login, and the project's folder there |

The printer is described in `PRINTER.md`.

</details>

<details>
<summary><b>The code: what is where</b></summary>

| Where | What |
|---|---|
| `mynews/__main__.py` | Collects the day's news |
| `mynews/scrapers/` | One scraper per source, and the parts they share (`base.py`, `rss.py`) |
| `mynews/paper/` | The newspaper, one file per part: cover, spreads, games, back cover. Each has its design values at the top |
| `mynews/printer.py` | The printer. A separate module you can reuse in other projects |
| `mynews/server.py`, `web/` | The web page |
| `mynews/preview.py` | The preview |
| `mynews/config.py`, `net.py`, `storage.py`, `models.py`, `weather.py` | Settings, network, saved files, the shape of a story, weather |
| `deploy/` | Copies the project to the Raspberry Pi and sets it up |
| `data/` | The collected news: one file per day, and its pictures |

Shipped with the project: the Source Serif 4 font (OFL) and Tabler icons (MIT), each with its licence.

</details>

<details>
<summary><b>Raspberry Pi</b></summary>

<br>

The Raspberry Pi Zero 2 W is the project's real home. The printer plugs into its **USB** port (the inner
micro-USB one, through an OTG adapter). Use a good power supply (5V, at least 2.5A) and a short,
good-quality USB cable and adapter: the Pi Zero is sensitive to both.

`<pi-address>` below is the Pi's IP address. Reserve it for `mynews` on your router, so it never changes.

<details>
<summary><b>1. Prepare the SD card</b></summary>

In Raspberry Pi Imager:
- **Device:** Raspberry Pi Zero 2 W.
- **OS:** Raspberry Pi OS (other) → **Raspberry Pi OS Lite (64-bit)**. No desktop, so most of the
  512 MB of memory is free.
- **Edit settings:** hostname `mynews`, a username and password, your Wi-Fi (2.4 GHz) and Wi-Fi
  country, your time zone, and on the **Services** tab, **enable SSH**.

</details>

<details>
<summary><b>2. Connect from your computer (SSH)</b></summary>

Switch the Pi on and wait 3-5 minutes (the first start is slow). Then, on your computer:

```bash
ssh <user>@mynews.local      # "yes" the first time, then your Pi password
hostname -I                  # (on the Pi) its IP address, e.g. 192.168.1.x
exit                         # back to your computer
```

`mynews.local` can be unreliable: from now on use the IP address, `ssh <user>@<pi-address>`.

**Keep the Wi-Fi from dozing** (it makes SSH slow or drop). On the Pi, find the Wi-Fi connection's name
with `nmcli connection show`, then:

```bash
sudo nmcli connection modify "<wifi-connection-name>" wifi.powersave 2
sudo nmcli connection up "<wifi-connection-name>"
iw wlan0 get power_save      # should say: Power save: off
```

**Log in without a password** (recommended), once:

```bash
ssh-keygen -t ed25519        # only if ~/.ssh/id_ed25519.pub doesn't exist yet
cat ~/.ssh/id_ed25519.pub | ssh <user>@<pi-address> "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

</details>

<details>
<summary><b>3. Copy the project and set it up</b></summary>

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

**The same by hand:**

```bash
rsync -av --delete --exclude-from=deploy/exclude.txt ./ <user>@<pi-address>:mynews/    # on your computer
bash ~/mynews/deploy/pi/setup.sh                                                       # on the Pi
```

If the connection drops during the installation, just run it again.

</details>

<details>
<summary><b>4. Connect the printer</b></summary>

Plug the printer into the Pi's **USB** port, switch it on, then on the Pi:

```bash
lsusb                      # should list: 1fc9:2016 NXP Semiconductors USB Printer P
groups                     # should include: lp (if not, log out and in again)
cd ~/mynews
source .venv/bin/activate
python -m mynews.printer --usb /dev/usb/lp0               # the test receipt
sudo systemctl start mynews-daily                         # collect and print, like every morning
```

</details>

<details>
<summary><b>5. Update it after changes on your computer</b></summary>

```bash
deploy/deploy.sh
```

It copies your changes (code, sources and settings), updates the libraries and restarts the services. By
hand: the `rsync` command in step 3, then `bash ~/mynews/deploy/pi/update.sh` on the Pi.

The news collected on the Pi is never touched.

</details>

<details>
<summary><b>Checking on the Pi</b></summary>

| Command (on the Pi) | What it does |
|---|---|
| `systemctl status mynews-server` | Is the web page running? |
| `systemctl list-timers mynews-daily.timer` | When is the next morning run? |
| `sudo systemctl start mynews-daily` | Collect and print now |
| `cd ~/mynews && source .venv/bin/activate && python -m mynews.paper --print` | Print the newest day again |
| `journalctl -u mynews-daily -n 30` | What happened in the last morning run |
| `journalctl -u mynews-server -n 30` | The web page's recent messages |

</details>

<details>
<summary><b>Problems on the Pi</b></summary>

| What you see | What to do |
|---|---|
| `cannot resolve mynews.local` or `Operation timed out` | Use the IP address instead of `mynews.local`. If that fails too, restart the Pi, then look at what happened before: `journalctl -b -1 -n 60` |
| SSH is slow, freezes, or `closed by remote host` | Usually power or Wi-Fi power saving. Check `uptime` (a few minutes = it restarted) and `vcgencmd get_throttled` (anything but `0x0` = low voltage). Switch Wi-Fi power saving off (step 2) |
| `lsusb` doesn't list the printer, `dmesg` shows `error -71` | A bad USB cable or adapter. Change it, then restart the Pi (`sudo reboot`) |
| `Permission denied: '/dev/usb/lp0'` | Log out and in again. If it stays: `sudo usermod -aG lp $USER` |
| `No such file or directory`, or `No module named mynews` | Go to the project folder and open the environment: `cd ~/mynews && source .venv/bin/activate` |
| The QR code opens the wrong address | Set `[web] host` to the Pi's IP address, then `deploy/deploy.sh` |

</details>

</details>
