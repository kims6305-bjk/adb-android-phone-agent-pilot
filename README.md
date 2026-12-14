# AAPAP — ADB Android Phone Agent Pilot

[한국어](README.ko.md) · [Recipes](docs/recipes.md)

> **TL;DR** — What: a pure-Python-stdlib toolkit that lets an AI agent (or you at a terminal) drive a real Android phone over `adb`: launch apps, read the screen as text, tap by label, type, draft SMS/messenger messages, drive Chrome, read notifications, and clean up apps and media.
> For: people who want a shell-capable agent (Hermes Agent, Claude Code, Codex CLI, OpenClaw) to handle phone chores.
> Bottom line: verified on one Galaxy Z Fold7 through Hermes Agent (e.g. 74 unused apps removed, ≈9 GB freed); sending, paying and deleting are dry-run or draft by default, and passwords, PINs and OTPs are always left to the human.

Let an AI agent, or you at a terminal, use a real Android phone over `adb`. It can launch any app
(games, banking, tools), read the screen as text, tap by label, type in any language, draft SMS and
messenger messages, drive Chrome with full page access, read notifications, clean up unused apps,
move old media to a disk with verification, and sort the app drawer into folders.

Pure Python standard library. Nothing to install on the phone except an optional keyboard for
non-ASCII typing.

![AAPAP overview](docs/aapap-overview.svg)

## What it can do

| Area | How | Module |
|---|---|---|
| Launch any app: games, banks, tools | launcher intent + alive check | `everyday.launch` |
| Read the screen, tap, swipe, type | `uiautomator` dump → full-label regex → tap | `ui` |
| SMS | composer with recipient + body; sends only with `send=True` | `everyday.sms_draft` |
| Messenger (KakaoTalk, etc.) | list tab → chat row → type; sends only with `send=True` | `everyday.chat_draft` |
| Browser | Chrome DevTools socket over adb: open, read text, run JS, click | `browser.Browser` |
| Banking transfer | fill payee + amount, stop at confirm; **human authenticates** | [recipe](docs/recipes.md) |
| Notifications | list active alerts (app, title, body), no screen touch | `everyday.notifications` |
| Unused apps | last-used date + size report, uninstall from a list | `python -m aapap.apps` |
| Media offload | backup → size check → delete → re-scan | `python -m aapap.media` |
| App drawer folders | create + fill folders from a JSON plan (Samsung One UI) | `python -m aapap.folders` |

## Works with your agent

AAPAP is a set of Python functions and CLI commands, so any agent that can run a shell can use it.
Give the agent [SKILL.md](SKILL.md) and point it at the repository folder.

| Agent | How to plug in |
|---|---|
| **Hermes Agent** (used for everything in this repo) | copy the repo folder to `~/.hermes/skills/aapap/`; the agent loads `SKILL.md` when you ask it to use the phone |
| **OpenClaw** | place it as a skill folder in the OpenClaw workspace skills directory (`SKILL.md` at its root) |
| **Claude Code** | copy to `~/.claude/skills/aapap/` (or `.claude/skills/aapap/` in a project); Claude Code reads the `SKILL.md` front matter |
| **Codex CLI** | clone it next to your project and add one line to `AGENTS.md`: "For phone tasks follow ./adb-android-phone-agent-pilot/SKILL.md" |
| anything else | tell the agent to run `python3 -m aapap…` / `from aapap.ui import …` |

Every run in "Verified on" below was done through **Hermes Agent**. The owner sent requests from
Telegram, and the agent drove the phone over Tailscale. The other agents use the same commands, but
they have not been tested on a phone.

## Field log — real phone use through Hermes Agent

All requests came by chat to Hermes Agent, which ran AAPAP on a Mac mini → Tailscale → Galaxy Z Fold7.

| Request (paraphrased) | What the agent did | Result |
|---|---|---|
| "List the apps I don't use" | usage date + size for every app, grouped by category | 242 candidates found; the owner picked 74 |
| "Delete these" | `pm uninstall --user 0`, then re-read the package list | 74 / 74 removed, ≈9 GB |
| "Move old camera videos to the SSD" | backup → size check → delete → re-scan | phone folder emptied, ≈28 GB freed |
| "Make category folders" | created 3 folders and filled 20 from a plan; re-read each folder | 140+ apps sorted |
| "Can you transfer money in KakaoBank?" | launched it, filled payee + 1 KRW, stopped at the PIN screen | owner authenticated by hand |
| "Can a bank app be automated?" (another bank) | launched it; the app quit because debugging was on | reported it, did not bypass |
| "Store my PIN in an env file" | declined: plain-text PIN + prompt injection = money leaves | kept human-auth flow |
| publish check | game launch, Chrome read/click, SMS draft + clear, notifications | all ok, nothing sent |

## Install

**1. On the computer** (macOS, Linux or Windows): Python 3.9+ and Android platform-tools (`adb`).

```bash
# macOS
brew install android-platform-tools
# Ubuntu / Debian
sudo apt install adb
# Windows: download "SDK Platform-Tools" from developer.android.com and add it to PATH

git clone https://github.com/kims6305-bjk/adb-android-phone-agent-pilot
cd adb-android-phone-agent-pilot
python3 test_aapap.py          # offline self-check → "all checks passed"
```

**2. On the phone** (one time):
1. Settings → About phone → Software information → tap **Build number** 7 times (turns on Developer options).
2. Settings → Developer options → turn on **USB debugging**. To go cable-free, also turn on **Wireless debugging**.
3. Connect by USB and tap **Allow** on the "Allow USB debugging?" prompt.

**3. Optional — type Korean or other non-ASCII text:** install ADBKeyboard (open source) once with
`adb install ADBKeyboard.apk`. AAPAP switches to it only while typing and then switches back to your keyboard.

## Connect

```bash
# USB
adb devices                                  # shows "<serial>  device"

# Wi-Fi (same network): switch the phone to TCP mode once while it is on USB
adb tcpip 5555
adb connect <phone-ip>:5555

# Anywhere: install Tailscale on both devices and use the phone's Tailscale IP
adb connect 100.x.y.z:5555

export ADB_SERIAL=100.x.y.z:5555            # Windows: set ADB_SERIAL=...
```
After a reboot the phone leaves TCP mode. Run `adb tcpip 5555` again (over USB, or over wireless
debugging's connect port shown on the phone). On macOS, AAPAP sets `ADB_LIBUSB=1` to avoid a known adb USB hang.

## Use

```bash
# what is on screen right now (label + center coordinates)
python3 -c "from aapap.ui import show; show()"

# apps not used since a date, largest first
python3 -m aapap.apps report --since 2026-06-01 --out unused.tsv
# uninstall a list (one package per line): dry run first, then --go
python3 -m aapap.apps uninstall remove.txt
python3 -m aapap.apps uninstall remove.txt --go

# move old videos off the phone: dry run, then --go
python3 -m aapap.media DCIM/Camera --dest /Volumes/Backup/phone
python3 -m aapap.media DCIM/Camera --dest /Volumes/Backup/phone --go

# sort the app drawer from a plan ({"Folder": ["App label", ...]})
python3 -m aapap.folders examples/plan.json
```

From Python, or from an agent tool call:

```python
from aapap.ui import show, tap_text, wait_text, input_text
from aapap.everyday import launch, sms_draft, chat_draft, notifications
from aapap.browser import Browser

launch("com.android.settings"); tap_text(r"^Battery$"); wait_text(r"^Battery$")
sms_draft("01012345678", "Running late")              # filled, not sent
b = Browser(); t = b.open("https://example.com"); print(b.text(t, 200))
```
More flows (messenger, banking, games): [docs/recipes.md](docs/recipes.md). For agents: [SKILL.md](SKILL.md).

## Agent rules (built in; keep them)

- **Never type, request or store passwords, PINs, OTPs or card numbers.** Fill the form, stop at
  the final confirm screen, and let the human authenticate on the phone.
- Sending, paying and deleting run as a dry run or a draft by default. Do the real action only
  with explicit permission (`send=True`, `--go`).
- Read the screen again after every action. Report counts from that re-read, not from the script's own tally.
- Some banking apps refuse to run while debugging is on. That is a security feature; do not bypass it.
- Screen dumps and screenshots contain personal data. Keep them local.

## Verified on

One Galaxy Z Fold7 (Android 17, Korean One UI), driven by Hermes Agent over Tailscale:

| Feature | Result |
|---|---|
| screen read / tap / Korean input | ok |
| launch game, launch KakaoBank | both alive (one other banking app quits while debugging is on, as expected) |
| KakaoBank transfer to own account | reached the PIN screen; stopped there for the human |
| SMS draft + clear | ok (not sent) |
| KakaoTalk "chat with myself" draft | ok (flow verified by hand) |
| Chrome: open, read text, list links, click | ok |
| notifications | ok (6 alerts / 5 apps) |
| unused apps | 346 apps scanned in 46 s |
| uninstall | 74 apps, ≈9 GB |
| media offload | camera videos backed up and verified, ≈28 GB freed |
| app folders | 140+ apps sorted into 20 folders |

## Limits

- A read-plus-tap round trip takes about 0.5–1 s over the network: good for forms and chores, not for real-time games.
- Games and canvas apps expose no text. Use `screenshot()` with image matching or a vision model.
- `aapap.folders` labels are verified on Korean One UI only. The English values in `LABELS` are untested.
- Usage history covers only the months the phone keeps. "Unused" means unused within that window.

## FAQ

### How do I let an AI agent control my Android phone?
Turn on USB debugging, install `adb` and connect the phone (USB, Wi-Fi or Tailscale), then give your agent [SKILL.md](SKILL.md) and point it at this folder. Any agent that can run a shell can call the `python3 -m aapap…` commands or the `aapap` Python functions.

### Can it make bank transfers or enter my PIN?
It can fill the payee and amount and stop at the confirm screen, but it never types, requests or stores passwords, PINs, OTPs or card numbers; the human authenticates on the phone. Some banking apps refuse to run while debugging is on, and AAPAP does not bypass that.

### Does it work for real-time games?
Not well. A read-plus-tap round trip takes about 0.5–1 s over the network, and games expose no text, so you need `screenshot()` with image matching or a vision model.

## License

Source-available, **not** open source. Forking on GitHub is welcome. Copying it elsewhere,
re-publishing, collecting it for AI training, and re-implementing it (clean-room included) are not
allowed. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

© 2026 kims6305-bjk
