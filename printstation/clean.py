"""Empty the folder of uploaded files. The Pi runs this every night at [printstation] clear_at.

    python -m printstation.clean
"""

from printstation import config, files

if __name__ == "__main__":
    print(f"Deleted {files.clear(config.folder(config.load()))} uploaded file(s).")
