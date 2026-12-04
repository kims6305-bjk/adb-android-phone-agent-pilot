"""Move media off the phone: backup -> size check -> delete -> re-scan. Dry-run unless --go.

python -m aapap.media DCIM/Old Movies/Clips --dest /Volumes/Backup/phone [--go]
"""
import argparse, os
from .adbx import list_sizes, backup, run_list


def move(dirs, dest, go, log=print):
    tg = list_sizes(dirs)
    assert tg, "0 files in source folders"
    log(f"files {len(tg)} | {sum(tg.values()) / 1e9:.2f} GB -> {dest}")
    if not go:
        return log("dry-run; add --go to back up and delete")
    assert os.path.isdir(dest), f"destination not mounted: {dest}"
    ok = backup(tg, dest, log)
    now = list_sizes(dirs)
    safe = [p for p in ok if now.get(p) == tg[p]]  # unchanged on phone since scan
    if safe:
        run_list(safe, 'rm -f "$f"')
    after = list_sizes(dirs)
    gone = [p for p in safe if p not in after]
    with open(os.path.join(dest, "aapap_move_log.tsv"), "a", encoding="utf-8") as f:
        for p in tg:
            f.write(f"{p}\t{'deleted' if p in gone else 'kept'}\t{tg[p]}\n")
    log(f"targets {len(tg)} | backed_up {len(ok)} | deleted {len(gone)} | kept_on_phone {len(tg) - len(gone)} | "
        f"freed {sum(tg[p] for p in gone) / 1e9:.2f} GB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+", help="folders relative to /sdcard")
    ap.add_argument("--dest", required=True)
    ap.add_argument("--go", action="store_true")
    a = ap.parse_args()
    move(a.dirs, a.dest, a.go)
