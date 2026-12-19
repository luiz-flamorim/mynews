#!/usr/bin/env bash
# On the Raspberry Pi, the first time (deploy/deploy.sh --setup runs it). Safe to run again. It:
#   1. installs what Python needs to make its environment,
#   2. lets your user print (the "lp" group owns the USB printer),
#   3. makes the Pi wait for the correct time before the morning run (it has no clock battery),
#   4. runs update.sh, which does the rest.
set -euo pipefail
cd "$(dirname "$0")"

echo "== System packages"
sudo apt-get update -qq
sudo apt-get install -y -qq python3-venv

echo "== Printer and clock"
sudo usermod -aG lp "$(id -un)"
sudo systemctl enable systemd-time-wait-sync.service 2>/dev/null || echo "(no time service to wait for; skipped)"

bash update.sh

echo
echo "Useful commands on the Pi:"
echo "  systemctl status mynews-server        is the web page running?"
echo "  sudo systemctl start mynews-daily     collect and print now"
echo "  journalctl -u mynews-daily -n 30      what happened in the last morning run"
