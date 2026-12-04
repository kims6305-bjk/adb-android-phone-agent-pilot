---
name: adb-android-phone-agent-pilot
description: Use when an agent must drive an Android phone over adb — read screen, tap, clean apps/media, sort folders.
---
# AAPAP — agent procedure

1. Connect: `adb connect <ip:port>`; `export ADB_SERIAL=<ip:port>`. If Wi-Fi drops, retry over Tailscale.
2. Read before acting: `python -c "from aapap.ui import show; show()"`. Tap only by full-label regex (`tap_text(r'^Label$')`).
3. After every action, re-read the screen and confirm the expected label appeared (`wait_text`).
4. Destructive jobs run dry first (`aapap.apps uninstall`, `aapap.media`), then `--go` only with the user's explicit OK. Report counts from the tool's own re-read.
5. Money / identity screens: fill fields, stop at the final confirm, hand over to the human. Never type or store passwords, PINs, OTPs, card numbers.
6. App refuses to run with developer options on → stop and report; do not bypass.
7. Text-less screens (games, canvas): screenshot + image matching; mind each app's terms.

Source-available; see LICENSE. © 2026 kims6305-bjk
