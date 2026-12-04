"""Organise the Samsung One UI app drawer into category folders from a JSON plan.

python -m aapap.folders plan.json [Folder ...]      # all folders in the plan if none given

plan.json = {"Folder name": ["App label", ...], ...}. Missing folders are created by dragging the
first two apps together (they must sit on the same drawer page). Each folder is re-read afterwards.
Verified on Korean One UI; other locales: adjust LABELS (English values are unverified guesses).
"""
import json, re, sys, time
from .adbx import adb
from .ui import dump, raw, tap, input_text, key, drag_hold, screen_size

LABELS = {
    "ko": {"folder": ", 폴더", "page": r"\d+ 페이지 중 (\d+) 페이지", "add": "폴더에 앱 추가"},
    "en": {"folder": ", Folder", "page": r"Page (\d+) of \d+", "add": "Add apps"},
}
L = LABELS["ko"]


def center(n):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
    return (x1 + x2) // 2, (y1 + y2) // 2


def rows(root):
    """[(title, checked, (x, y))] on the 'add apps' picker. The checkbox is a sibling on the same row."""
    cks = [(center(m)[1], m.get("checked") == "true") for m in root.iter("node") if m.get("checkable") == "true"]
    out = []
    for n in root.iter("node"):
        if n.get("resource-id", "").endswith("/title") and n.get("text"):
            y = center(n)[1]
            near = [c for cy, c in cks if abs(cy - y) < 60]
            out.append((n.get("text"), near[0] if near else None, center(n)))
    return out


def page_dots(ns, only=None):
    """Drawer/folder page indicators (the home-screen indicator starts differently and never matches)."""
    out = []
    for t, d, r, c, b in ns:
        m = re.match(L["page"], d)
        if m and (only is None or m.group(1) == only):
            out.append(c)
    return out


def drawer_page1():
    for _ in range(4):
        key("KEYCODE_HOME"); time.sleep(1.2)
        w, h = screen_size()
        adb("shell", "input", "swipe", str(w // 2), str(int(h * .6)), str(w // 2), str(int(h * .15)), "300"); time.sleep(1.5)
        ns = dump()
        dots = page_dots(ns, only="1")
        if dots:
            tap(*dots[0]); time.sleep(1.0); return
        if any(r.endswith("app_search_edit_text") for t, d, r, c, b in ns):
            return  # single-page drawer: no page indicator at all
    raise RuntimeError("could not open the app drawer")


def goto(label, folder=True):
    """Search every drawer page for an icon; stays on that page and returns its center."""
    drawer_page1()
    ns = dump()
    for i, p in enumerate(page_dots(ns) or [None]):
        if i:
            tap(*p); time.sleep(1.0); ns = dump()
        hit = [c for t, d, r, c, b in ns if r.endswith("icon_container") and
               (d.startswith(label + L["folder"]) if folder else d == label)]
        if hit:
            return hit[0]
    return None


def new_folder(name, a, b):
    pa = goto(a, folder=False); assert pa, f"app not found: {a}"
    pb = [c for t, d, r, c, bb in dump() if d == b and r.endswith("icon_container")]
    assert pb, f"{b} is not on the same page as {a}"
    drag_hold(pa, pb[0]); time.sleep(2)
    t = [c for tt, d, r, c, bb in dump() if r.endswith("folder_title")]
    assert t, "folder was not created"
    tap(*t[0]); time.sleep(0.8); input_text(name); key("KEYCODE_ENTER"); time.sleep(1)
    key("KEYCODE_BACK"); time.sleep(0.8)


def check(name):
    """Search the picker and tick the exact label. Returns ok / already / missing (missing = already inside or not installed)."""
    ns = dump()
    cl = [c for t, d, r, c, b in ns if r.endswith("search_close_btn")]
    tap(*(cl or [c for t, d, r, c, b in ns if r.endswith("searchIcon")])[0]); time.sleep(0.8)  # close btn clears old query
    input_text(name); time.sleep(1.2)
    hit = [x for x in rows(raw()) if x[0] == name]
    if not hit:
        return "missing"
    if hit[0][1]:
        return "already"
    tap(*hit[0][2]); time.sleep(0.6)
    h2 = [x for x in rows(raw()) if x[0] == name]
    return "ok" if h2 and h2[0][1] else "tap-unverified"


def folder_items(folder):
    f = goto(folder); assert f, f"no folder: {folder}"
    tap(*f); time.sleep(1.2)
    items, ns = [], dump()
    for p in page_dots(ns) or [None]:
        if p:
            tap(*p); time.sleep(0.9); ns = dump()
        items += [d for t, d, r, c, b in ns if r.endswith("icon_container")]
    key("KEYCODE_BACK"); time.sleep(0.6)
    return sorted(set(items))


def apply(folder, apps, log=print):
    if not goto(folder):
        new_folder(folder, apps[0], apps[1])
    f = goto(folder); assert f, f"no folder: {folder}"
    tap(*f); time.sleep(1.2)
    tap(*[c for t, d, r, c, b in dump() if d == L["add"]][0]); time.sleep(1.5)
    res = {a: check(a) for a in apps}
    tap(*[c for t, d, r, c, b in dump() if r.endswith("doneButton")][0]); time.sleep(1.5)
    got = folder_items(folder)
    rec = {"folder": folder, "check": res, "missing_after": [a for a in apps if a not in got]}
    log(json.dumps(rec, ensure_ascii=False))
    return rec


if __name__ == "__main__":
    plan = json.load(open(sys.argv[1], encoding="utf-8"))
    for name in sys.argv[2:] or list(plan):
        apply(name, plan[name])
    key("KEYCODE_HOME")
