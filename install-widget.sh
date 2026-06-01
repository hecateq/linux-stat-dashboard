#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USER_SYSTEMD_DIR="$HOME/.config/systemd/user"
SERVICE_NAME="linux-status-dashboard.service"
PLASMOID_ID="com.berkay.linuxstatuswidget"
PLASMOID_DIR="$SCRIPT_DIR/plasmoid/$PLASMOID_ID"
PYTHON_BIN="$(command -v python3)"

escape_sed_replacement() {
    printf '%s' "$1" | sed 's/[&|\\]/\\&/g'
}

WORKDIR_ESCAPED="$(escape_sed_replacement "$SCRIPT_DIR")"
PYTHON_ESCAPED="$(escape_sed_replacement "$PYTHON_BIN")"

mkdir -p "$USER_SYSTEMD_DIR"

systemctl --user disable --now "$SERVICE_NAME" >/dev/null 2>&1 || true
pkill -f "$SCRIPT_DIR/app.py" >/dev/null 2>&1 || true
pkill -f "python3 -u $SCRIPT_DIR/app.py" >/dev/null 2>&1 || true
pkill -f "python3 $SCRIPT_DIR/app.py" >/dev/null 2>&1 || true

sed -e "s|@@WORKDIR@@|$WORKDIR_ESCAPED|g" \
    -e "s|@@PYTHON@@|$PYTHON_ESCAPED|g" \
    "$SCRIPT_DIR/systemd/$SERVICE_NAME" > "$USER_SYSTEMD_DIR/$SERVICE_NAME"

systemctl --user import-environment DISPLAY WAYLAND_DISPLAY XAUTHORITY XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS XDG_SESSION_TYPE >/dev/null 2>&1 || true

systemctl --user daemon-reload
systemctl --user enable --now "$SERVICE_NAME"

kpackagetool6 --type Plasma/Applet --remove "$PLASMOID_ID" >/dev/null 2>&1 || true
kpackagetool6 --type Plasma/Applet --install "$PLASMOID_DIR"

printf '\nInstalled widget package: %s\n' "$PLASMOID_ID"
printf 'Backend service status:\n'
systemctl --user --no-pager --lines=3 status "$SERVICE_NAME" || true
printf '\nNow add "Linux Status Widget" from KDE Add Widgets.\n'
