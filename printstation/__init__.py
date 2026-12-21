"""The print station: a web page on your home network to print your own files on the thermal printer.

    python -m printstation              # start the page (the port is [printstation] port)
    python -m printstation.clean        # empty the folder of uploaded files (the Pi does it every night)
    python -m printstation.printer      # the printer's test receipt

It stands on its own: it uses nothing from the rest of the project except config/settings.toml
([printer] and [printstation]), so the whole folder can be moved into another project.

    config.py     its settings
    files.py      the uploaded files: kept, found, and cleared
    render.py     a photo or a PDF turned into black and white dots, with the options from the page
    server.py     the web page's server
    printer.py    talks to the printer (ESC/POS)
    web/          the page
"""

from pillow_heif import register_heif_opener

register_heif_opener()                   # lets Pillow open iPhone photos (HEIC)
