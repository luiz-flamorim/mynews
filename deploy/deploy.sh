#!/usr/bin/env bash
# Copy My News from this computer to the Raspberry Pi, then update it there.
# Run it from the project folder:
#
#   deploy/deploy.sh --setup     the first time
#   deploy/deploy.sh             after any change (code, sources, settings)
#   deploy/deploy.sh --dry-run   only show what would be copied
#
# Where to: [deploy] in config/settings.toml. What's never copied: deploy/exclude.txt.
set -euo pipefail
cd "$(dirname "$0")/.."

MODE=${1:-}
SCRIPT=update.sh
OPTIONS=(-a --delete --exclude-from=deploy/exclude.txt)
case "$MODE" in
  "") ;;
  --setup) SCRIPT=setup.sh ;;
  --dry-run) OPTIONS+=(-n -v) ;;
  *) echo "Unknown option: $MODE (use --setup or --dry-run)"; exit 1 ;;
esac

TARGET=$(.venv/bin/python -m mynews.config deploy target)
DIR=$(.venv/bin/python -m mynews.config deploy remote_dir)
if [ -z "$TARGET" ]; then
  echo "Set the Pi's login first: [deploy] target in config/settings.toml, e.g. \"<user>@mynews.local\""
  exit 1
fi
# Copying deletes whatever isn't in the project from this folder, so it must be a plain folder name
# inside the home folder: never ".", "..", "~" or a full path.
if ! [[ "$DIR" =~ ^[A-Za-z0-9_-][A-Za-z0-9._-]*$ ]]; then
  echo "[deploy] remote_dir must be a simple folder name, e.g. \"mynews\""
  exit 1
fi

echo "Copying to $DIR on the Pi ..."
rsync "${OPTIONS[@]}" ./ "$TARGET:$DIR/"
if [ "$MODE" = "--dry-run" ]; then
  echo "Nothing was copied."
else
  ssh -t "$TARGET" "bash $DIR/deploy/pi/$SCRIPT"
fi
