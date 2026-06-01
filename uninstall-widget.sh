#!/usr/bin/env bash
set -euo pipefail

SERVICE_NAME="linux-status-dashboard.service"
PLASMOID_ID="com.berkay.linuxstatuswidget"

systemctl --user disable --now "$SERVICE_NAME" >/dev/null 2>&1 || true
rm -f "$HOME/.config/systemd/user/$SERVICE_NAME"
systemctl --user daemon-reload

kpackagetool6 --type Plasma/Applet --remove "$PLASMOID_ID" >/dev/null 2>&1 || true

printf 'Removed widget package %s and disabled %s.\n' "$PLASMOID_ID" "$SERVICE_NAME"
