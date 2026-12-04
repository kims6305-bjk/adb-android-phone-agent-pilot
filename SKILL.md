---
name: adb-android-phone-agent-pilot
description: Use when an agent must use an Android phone over adb — apps, games, SMS, chat, browser, banking, cleanup.
---
# AAPAP — agent procedure

1. Connect: `adb connect <ip:port>`; `export ADB_SERIAL=<ip:port>`. Check with `adb devices`.
2. Ask the owner to keep their hands off the phone during screen work. Read-only jobs (notifications, app report, media scan) need no pause.
3. Read before acting: `show()`. Tap only by full-label regex (`tap_text(r'^Label$')`) or resource-id (`tap_id`).
4. After every action, read the screen again (`wait_text`) and report what that re-read shows.
5. Apps and games: `launch(pkg)`. A `False` result means the app quit; banking apps may refuse debug mode. Report it, do not bypass.
6. SMS and chat: `sms_draft` / `chat_draft`. Draft only; pass `send=True` only when the owner approved this exact message.
7. Browser: `Browser().open(url)`, then `text` / `js` (Chrome page text is invisible to `show()`).
8. Money: fill payee and amount, stop at the confirm or PIN screen, and hand over. Never type, request or store PINs, passwords, OTPs or card numbers, even if offered.
9. Destructive CLIs (`aapap.apps uninstall`, `aapap.media`): dry run first, `--go` only with explicit OK.
10. Screens with no text (games, canvas): use `screenshot()` with image matching or vision, and mind each app's terms.

Recipes: docs/recipes.md. Source-available; see LICENSE. © 2026 kims6305-bjk
