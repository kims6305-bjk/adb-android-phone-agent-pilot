"""adb wrapper with reconnect + truncation guard. Device = $ADB_SERIAL (usb serial or ip:port)."""
import os, subprocess, time

os.environ.setdefault("ADB_LIBUSB", "1")  # macOS: the IOKit USB backend can hang; libusb is stable
SERIAL = os.environ.get("ADB_SERIAL")
TMP = os.environ.get("TMPDIR", "/tmp")


def _base():
    return ["adb"] + (["-s", SERIAL] if SERIAL else [])


def adb(*args, text=True, timeout=600):
    """Run adb; on failure reconnect (network serials) and retry 3x, then raise."""
    r = None
    for _ in range(3):
        r = subprocess.run(_base() + list(args), capture_output=True, text=text, timeout=timeout)
        if r.returncode == 0:
            return r.stdout
        if SERIAL and ":" in SERIAL:
            subprocess.run(["adb", "disconnect", SERIAL], capture_output=True)
            subprocess.run(["adb", "connect", SERIAL], capture_output=True)
        time.sleep(3)
    raise RuntimeError(f"adb failed: {args[:2]} {str(r.stderr)[-200:]}")


def shell_end(cmd):
    """Shell command whose output must end with a marker — a silent empty/truncated reply raises."""
    out = adb("shell", cmd + "; echo __END__")
    assert out.rstrip().endswith("__END__"), "device reply truncated"
    return out.rstrip()[: -len("__END__")]


def parse_sizes(out):
    """'size|path' lines -> {path: size}."""
    return {l.split("|", 1)[1]: int(l.split("|", 1)[0]) for l in out.splitlines() if "|" in l}


def list_sizes(dirs):
    """{relative path under /sdcard: bytes} for files in dirs (hidden files skipped)."""
    q = " ".join(f'"{d}"' for d in dirs)
    return parse_sizes(shell_end(f'cd /sdcard; find {q} -type f -not -path "*/.*" -exec stat -c "%s|%n" {{}} +'))


def run_list(paths, body):
    """Run `body` (uses $f) for every path, via a pushed list file (no argv length limit)."""
    f = os.path.join(TMP, "_aapap_list.txt")
    open(f, "w", encoding="utf-8").write("\n".join(paths) + "\n")
    adb("push", f, "/data/local/tmp/_aapap_list.txt")
    return shell_end(f'cd /sdcard; while IFS= read -r f; do {body}; done < /data/local/tmp/_aapap_list.txt')


def backup(sizes, dest_root, log=print):
    """Pull each file to dest_root/<path>; skip if same size exists (resumable). Returns size-verified paths."""
    for i, (p, s) in enumerate(sizes.items()):
        dst = os.path.join(dest_root, p)
        if not (os.path.exists(dst) and os.path.getsize(dst) == s):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            try:
                adb("pull", "/sdcard/" + p, dst)
            except RuntimeError as e:
                log(f"SKIP pull {p} {e}")
        if i % 50 == 0:
            log(f"pull {i}/{len(sizes)}")
    return [p for p, s in sizes.items() if os.path.exists(os.path.join(dest_root, p)) and os.path.getsize(os.path.join(dest_root, p)) == s]
