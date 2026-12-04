"""Screen-level UI automation: read the screen as text (uiautomator dump) and tap by label.

    from aapap.ui import *
    show()                      # print every labelled element with its center
    tap_text(r'^OK$')           # find by full-label regex and tap
    wait_text(r'^Done$', 15)    # wait until it appears
"""
import base64, re, time, xml.etree.ElementTree as ET
from .adbx import adb


def _adb(*a):
    return adb(*a, text=False)


def nodes(xml_text):
    """[(text, desc, res_id, (cx, cy), (x1, y1, x2, y2))] — only nodes with text or content-desc."""
    out = []
    for n in ET.fromstring(xml_text).iter("node"):
        t, d = n.get("text", ""), n.get("content-desc", "")
        if not (t or d):
            continue
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds", "[0,0][0,0]")))
        out.append((t, d, n.get("resource-id", ""), ((x1 + x2) // 2, (y1 + y2) // 2), (x1, y1, x2, y2)))
    return out


def raw():
    """Full XML tree (needed for checkable/checked flags)."""
    _adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    return ET.fromstring(_adb("exec-out", "cat", "/sdcard/ui.xml").decode("utf-8"))


def dump():
    # dump to a file and read bytes: printing to the tty garbles non-ASCII labels
    _adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    return nodes(_adb("exec-out", "cat", "/sdcard/ui.xml").decode("utf-8"))


def find(pattern, ns=None, y_range=None, last=False):
    """Use full-label regexes (^...$) to avoid partial-match mis-taps. y_range=(ymin, ymax) limits the area."""
    hits = [n for n in (ns if ns is not None else dump())
            if (re.search(pattern, n[0]) or re.search(pattern, n[1]))
            and (not y_range or y_range[0] <= n[3][1] <= y_range[1])]
    return (hits[-1] if last else hits[0]) if hits else None


def tap(x, y):
    _adb("shell", "input", "tap", str(x), str(y))


def tap_text(pattern, **kw):
    n = find(pattern, **kw)
    if not n:
        raise LookupError(f"not on screen: {pattern}")
    tap(*n[3])
    return n


def tap_id(suffix, ns=None):
    """Tap the first element whose resource-id ends with `suffix` (e.g. 'transferConfirmButton')."""
    hits = [n for n in (ns if ns is not None else dump()) if n[2].endswith(suffix)]
    if not hits:
        raise LookupError(f"no element id: {suffix}")
    tap(*hits[0][3])
    return hits[0]


def wait_text(pattern, timeout=15, interval=1.0, **kw):
    end = time.time() + timeout
    while time.time() < end:
        n = find(pattern, **kw)
        if n:
            return n
        time.sleep(interval)
    raise TimeoutError(f"did not appear within {timeout}s: {pattern}")


def screen_size():
    return tuple(map(int, re.findall(r"(\d+)x(\d+)", _adb("shell", "wm", "size").decode())[-1]))  # override size wins


def swipe(direction="up", ms=300):
    w, h = screen_size()
    cx, a, b = w // 2, int(h * 0.75), int(h * 0.25)
    y1, y2 = (a, b) if direction == "up" else (b, a)
    _adb("shell", "input", "swipe", str(cx), str(y1), str(cx), str(y2), str(ms))


def drag_hold(a, b, hold=1.5, steps=8):
    """Long-press a, move to b, hover `hold` s, release. Launchers need the hover to create a folder
    (`input draganddrop` drops instantly and only swaps icons)."""
    sh = f"input motionevent DOWN {a[0]} {a[1]}; sleep 1.2; " + "".join(
        f"input motionevent MOVE {a[0] + (b[0] - a[0]) * i // steps} {a[1] + (b[1] - a[1]) * i // steps}; "
        for i in range(1, steps + 1)) + f"sleep {hold}; input motionevent UP {b[0]} {b[1]}"
    _adb("shell", sh)


def input_text(s):
    """Unicode input: switch to ADBKeyboard briefly, inject base64, restore the user's keyboard."""
    prev = _adb("shell", "settings", "get", "secure", "default_input_method").decode().strip()
    _adb("shell", "ime", "set", "com.android.adbkeyboard/.AdbIME")
    try:
        time.sleep(0.8)
        _adb("shell", "am", "broadcast", "-a", "ADB_INPUT_B64", "--es", "msg", base64.b64encode(s.encode()).decode())
        time.sleep(0.8)
    finally:
        if prev and prev != "null":
            _adb("shell", "ime", "set", prev)


def key(name):
    _adb("shell", "input", "keyevent", name)


def screenshot(path):
    open(path, "wb").write(_adb("exec-out", "screencap", "-p"))


def show():
    for t, d, rid, c, _ in dump():
        print(f"{c[0]:>5},{c[1]:<5} {t or '[' + d + ']'}  {rid.split('/')[-1]}")
