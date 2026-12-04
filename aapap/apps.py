"""Unused-app report and verified uninstall. No screen taps.

python -m aapap.apps report [--since YYYY-MM-DD] [--out unused_apps.tsv]
python -m aapap.apps uninstall pkgs.txt [--go]      # one package per line; dry-run without --go
"""
import argparse, json, re, sys
from .adbx import adb, shell_end


def parse_last_used(usagestats):
    """dumpsys usagestats -> {pkg: latest lastTimeUsed string 'YYYY-MM-DD HH:MM:SS'}."""
    last = {}
    for m in re.finditer(r'package=(\S+) totalTimeUsed="?[^" ]+"? lastTimeUsed="([^"]+)"', usagestats):
        p, t = m.groups()
        if t > last.get(p, ""):
            last[p] = t
    return last


def parse_sizes(diskstats):
    """dumpsys diskstats -> {pkg: app+data+cache bytes}."""
    arr = lambda k: json.loads(re.search(k + r": (\[.*?\])", diskstats).group(1))
    names, a, d, c = arr("Package Names"), arr("App Sizes"), arr("App Data Sizes"), arr("Cache Sizes")
    return {n: a[i] + d[i] + c[i] for i, n in enumerate(names)}


def packages(user=None):
    flag = f" --user {user}" if user is not None else ""
    return sorted(l[8:].strip() for l in shell_end("pm list packages -3" + flag).splitlines() if l.startswith("package:"))


def report(since, out):
    pkgs = packages()
    assert pkgs, "0 third-party packages — device not reachable?"
    us = shell_end("dumpsys usagestats")
    last, size = parse_last_used(us), parse_sizes(shell_end("dumpsys diskstats"))
    real = [t for t in last.values() if not t.startswith("1970")]  # 1970 = never recorded
    oldest = min(real) if real else "-"
    rows = []
    for p in pkgs:
        inst = re.search(r"firstInstallTime=(\S+ \S+)", shell_end(f"dumpsys package {p} | grep -m1 firstInstallTime"))
        rows.append((p, last.get(p, "-"), size.get(p, 0), inst.group(1) if inst else "-"))
    unused = [r for r in rows if r[1] == "-" or r[1] < since or r[1].startswith("1970")]
    with open(out, "w", encoding="utf-8") as f:
        f.write("package\tlast_used\tbytes\tfirst_install\n")
        for r in sorted(unused, key=lambda r: -r[2]):
            f.write("\t".join(map(str, r)) + "\n")
    print(f"{len(pkgs)} apps | usage history starts ~{oldest} (earlier use is unknown) | "
          f"not used since {since}: {len(unused)} apps, {sum(r[2] for r in unused) / 1e9:.1f} GB -> {out}")


def uninstall(listfile, go):
    want = [l.split()[0] for l in open(listfile, encoding="utf-8") if l.strip() and not l.startswith("#")]
    assert len(want) == len(set(want)), "duplicate packages in list"
    before = set(packages(0))
    todo = [p for p in want if p in before]
    print(f"listed {len(want)} | installed {len(todo)} | not installed {[p for p in want if p not in before]}")
    if not go:
        return print("dry-run; add --go to uninstall")
    for p in todo:  # --user 0: apps also present in a work/secure profile fail without it
        print(p, adb("shell", "pm", "uninstall", "--user", "0", p).strip())
    after = set(packages(0))
    left = [p for p in todo if p in after]
    print(f"removed {len(todo) - len(left)}/{len(todo)} | still installed {left}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report"); r.add_argument("--since", default="1971-01-01"); r.add_argument("--out", default="unused_apps.tsv")
    u = sub.add_parser("uninstall"); u.add_argument("listfile"); u.add_argument("--go", action="store_true")
    a = ap.parse_args()
    report(a.since, a.out) if a.cmd == "report" else uninstall(a.listfile, a.go)
