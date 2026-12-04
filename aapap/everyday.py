"""Everyday phone use: launch any app (games, banks), drive the browser, draft SMS / chat messages,
read notifications. Anything that sends or pays stops before the last button unless you pass send=True.

    from aapap.everyday import *
    launch("com.android.chrome")              # -> True if the process is alive after `wait` s
    open_url("https://example.com")           # default browser; then use aapap.ui to read/tap
    sms_draft("01012345678", "on my way")     # composer filled, NOT sent
    chat_draft("com.kakao.talk", r"^Chats tab$", r"^Mom", "hi")   # tab -> chat row -> text, NOT sent
    notifications()                           # [(pkg, title, text)]
"""
import re, time
from .adbx import adb, shell_end
from .ui import dump, raw, tap, tap_text, find, input_text, key


def running(pkg):
    return bool(adb("shell", f"pidof {pkg} || true").strip())


def launch(pkg, wait=6):
    """Start the app's launcher activity. False = it died (e.g. banking apps that refuse debug mode)."""
    adb("shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")
    time.sleep(wait)
    return running(pkg)


def open_url(url, pkg=None):
    """Open a URL in the default browser (or `pkg`). Chrome page text is NOT in ui.dump() — use aapap.browser."""
    args = ["shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url] + (["-p", pkg] if pkg else [])
    adb(*args)


def _focus_input():
    """Tap the first EditText on screen (chat inputs often have no text/label to search for)."""
    for n in raw().iter("node"):
        if n.get("class") == "android.widget.EditText":
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
            tap((x1 + x2) // 2, (y1 + y2) // 2); time.sleep(0.6)
            return True
    return False


def _send(send, pattern):
    if send:
        tap_text(pattern)
    return "sent" if send else "drafted (not sent)"


def sms_draft(number, text, send=False, send_label=r"^(Send|보내기|전송)$"):
    """Open the SMS composer with recipient + body. Sends only when send=True."""
    adb("shell", "am", "start", "-a", "android.intent.action.SENDTO", "-d", f"sms:{number}")
    time.sleep(2.5)
    assert _focus_input(), "no message input on screen"
    input_text(text)
    return _send(send, send_label)


def chat_draft(pkg, tab, row, text, send=False, send_label=r"^(Send|전송)$"):
    """Generic messenger flow: launch -> tap list tab -> tap chat row (full-label regexes) -> type."""
    launch(pkg, wait=3)
    for _ in range(4):  # app may resume inside a chat or behind a popup: back out until the tab shows
        if find(tab):
            break
        key("KEYCODE_BACK"); time.sleep(1.2)
    tap_text(tab); time.sleep(1.2)
    tap_text(row); time.sleep(1.5)
    assert _focus_input(), "no message input on screen"
    input_text(text)
    return _send(send, send_label)


def clear_input():
    """Erase what was typed in the focused field (undo a draft)."""
    prev = adb("shell", "settings", "get", "secure", "default_input_method").strip()
    adb("shell", "ime", "set", "com.android.adbkeyboard/.AdbIME")
    try:
        time.sleep(0.6)
        adb("shell", "am", "broadcast", "-a", "ADB_CLEAR_TEXT")
        time.sleep(0.4)
    finally:
        if prev and prev != "null":
            adb("shell", "ime", "set", prev)


def parse_notifications(dumpsys):
    sec = dumpsys.split("Notification List:")[1] if "Notification List:" in dumpsys else dumpsys
    sec = re.split(r"\n\s*(?:Snoozed notifications|mArchive|Ranking Config)", sec)[0]
    out = []
    for blk in re.split(r"\n\s+NotificationRecord\(", sec)[1:]:
        blk += "\n"  # the split eats the newline that ends the block's last field
        pkg = re.search(r"pkg=(\S+)", blk)
        g = lambda k: (re.search(rf"{k}=(?:String|SpannableString|CharSequence)?\s*\((.*?)\)\n", blk) or [None, ""])[1]
        title, body = g(r"android\.title").strip(), (g(r"android\.bigText") or g(r"android\.text")).strip()
        row = (pkg.group(1) if pkg else "?", title, body.replace("\n", " "))
        if (title or body) and row not in out:
            out.append(row)
    return out


def notifications():
    """Active notifications (no screen interaction)."""
    return parse_notifications(shell_end("dumpsys notification --noredact"))
