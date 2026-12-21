#!/usr/bin/env bash
# On the Raspberry Pi, after new files are copied (deploy/deploy.sh runs it). Safe to run again. It:
#   1. makes the Python environment (.venv) if it's missing, and installs the libraries,
#   2. installs the services, so a change in [schedule] counts straight away:
#        mynews-server   the web page, always on
#        mynews-daily    collects the news and prints the newspaper, every day at daily_at
#        mynews-restart  restarts the Pi every day at restart_at (empty = never)
#        printstation    the print station's page, always on; its folder is emptied every day at clear_at
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT=$(pwd)
PYTHON=.venv/bin/python
UNITS=(mynews-server.service mynews-daily.service mynews-daily.timer mynews-restart.service mynews-restart.timer
       printstation.service printstation-clean.service printstation-clean.timer)
HH_MM='^([01][0-9]|2[0-3]):[0-5][0-9]$'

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
RESTART=$("$PYTHON" -m mynews.config schedule restart_at)
CLEAR=$("$PYTHON" -m mynews.config printstation clear_at)
if ! [[ "$TIME" =~ $HH_MM ]]; then
  echo "[schedule] daily_at must look like 06:30, not '$TIME'"
  exit 1
fi
if ! [[ "$CLEAR" =~ $HH_MM ]]; then
  echo "[printstation] clear_at must look like 03:00, not '$CLEAR'"
  exit 1
fi
if [ -n "$RESTART" ] && ! [[ "$RESTART" =~ $HH_MM ]]; then
  echo "[schedule] restart_at must look like 06:00, or be empty, not '$RESTART'"
  exit 1
fi

echo "== Services"
for unit in "${UNITS[@]}"; do
  sed -e "s|@USER@|$(id -un)|g" -e "s|@DIR@|$ROOT|g" -e "s|@TIME@|$TIME|g" -e "s|@RESTART@|${RESTART:-00:00}|g" -e "s|@CLEAR@|$CLEAR|g" "deploy/pi/$unit" \
    | sudo tee "/etc/systemd/system/$unit" > /dev/null
done
sudo systemctl daemon-reload
sudo systemctl enable --quiet mynews-server.service mynews-daily.timer printstation.service printstation-clean.timer
sudo systemctl restart mynews-server.service mynews-daily.timer printstation.service printstation-clean.timer
if [ -n "$RESTART" ]; then
  sudo systemctl enable --quiet mynews-restart.timer
  sudo systemctl restart mynews-restart.timer
  echo "Done. The web page is on, the Pi restarts at $RESTART, and the newspaper is printed every day at $TIME."
else
  sudo systemctl disable --quiet --now mynews-restart.timer
  echo "Done. The web page is on, and the newspaper is printed every day at $TIME."
fi
