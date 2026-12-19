#!/usr/bin/env bash
# On the Raspberry Pi, after new files are copied (deploy/deploy.sh runs it). Safe to run again. It:
#   1. makes the Python environment (.venv) if it's missing, and installs the libraries,
#   2. installs the services, so a new [schedule] daily_at counts straight away:
#        mynews-server   the web page, always on
#        mynews-daily    collects the news and prints the newspaper, every day
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT=$(pwd)
PYTHON=.venv/bin/python
UNITS=(mynews-server.service mynews-daily.service mynews-daily.timer)

case "$ROOT" in *" "*) echo "The project folder must not have spaces in its name: $ROOT"; exit 1 ;; esac
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
  echo "My News needs Python 3.11 or newer. This Pi has $(python3 --version)."
  exit 1
fi

echo "== Libraries (the first time takes a few minutes)"
[ -x "$PYTHON" ] || python3 -m venv .venv
PIP_NO_CACHE_DIR=1 "$PYTHON" -m pip install --quiet --disable-pip-version-check -r requirements.txt
chmod 600 config/settings.toml config/sources/*.toml   # private: for this user only

TIME=$("$PYTHON" -m mynews.config schedule daily_at)
if ! [[ "$TIME" =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]]; then
  echo "[schedule] daily_at must look like 06:30, not '$TIME'"
  exit 1
fi

echo "== Services"
for unit in "${UNITS[@]}"; do
  sed -e "s|@USER@|$(id -un)|g" -e "s|@DIR@|$ROOT|g" -e "s|@TIME@|$TIME|g" "deploy/pi/$unit" \
    | sudo tee "/etc/systemd/system/$unit" > /dev/null
done
sudo systemctl daemon-reload
sudo systemctl enable --quiet mynews-server.service mynews-daily.timer
sudo systemctl restart mynews-server.service mynews-daily.timer

echo "Done. The web page is on, and the newspaper is printed every day at $TIME."
