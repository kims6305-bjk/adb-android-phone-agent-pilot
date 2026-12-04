# AAPAP — ADB Android Phone Agent Pilot

[한국어](README.ko.md)

Let an AI agent (or you, from a terminal) drive a real Android phone over `adb`:
read the screen as text, tap by label, clean up unused apps, move old media off the
phone with verification, and sort the app drawer into folders. Pure Python, no
phone-side app required (ADBKeyboard optional for non-ASCII input).

## What it does

| Module | Job | Safety |
|---|---|---|
| `aapap.ui` | read screen (`dump`/`show`), `tap_text`, `wait_text`, swipe, Unicode `input_text`, screenshot | full-label regexes, no partial-match taps |
| `aapap.apps` | report apps unused since a date (with size), uninstall a list | dry-run by default, re-reads package list after |
| `aapap.media` | back up folders to a disk, delete only size-verified copies | dry-run default, resumable, per-file log |
| `aapap.folders` | create drawer folders and fill them from a JSON plan (Samsung One UI) | ticks verified, folder re-read after |

## Quick start

```bash
# USB, or Wi-Fi/Tailscale (enable Wireless debugging first)
adb connect 100.x.y.z:5555
export ADB_SERIAL=100.x.y.z:5555
python test_aapap.py                      # offline self-check
python -c "from aapap.ui import show; show()"
python -m aapap.apps report --since 2026-06-01
python -m aapap.media DCIM/Old --dest /Volumes/Backup/phone          # dry-run
python -m aapap.folders examples/plan.json
```

## Agent rules (keep these)

- **Never enter passwords, PINs, OTPs or card numbers.** Fill the form, stop at the
  final confirmation screen, let the human authenticate. Do not store them in env files.
- Delete only after a verified backup; uninstall only from an explicit list.
- Some banking/security apps refuse to run while developer options or wireless
  debugging are on. That is by design — do not try to bypass it.
- Games and canvas apps expose no text to `uiautomator`; use screenshots and
  image matching. Respect each game's terms (macros can get accounts banned).

## Known limits

- `uiautomator dump` + tap round-trip is about 0.5–1 s over the network: fine for
  forms and daily chores, not for real-time games.
- `aapap.folders` is verified on Korean One UI; English labels in `LABELS` are unverified.
- Usage history (`dumpsys usagestats`) only covers recent months; "never used"
  means "not used within the history the phone keeps".

## License

Source-available, **not** open source. Forking on GitHub is allowed; copying out,
re-publishing, AI-training collection and re-implementation (clean-room included)
are not. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

© 2026 kims6305-bjk
