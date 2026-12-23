#!/usr/bin/python3 -I
"""Revalidate the exact plan immediately before opening the fixed installer."""
from pathlib import Path
import fcntl
import os
import subprocess
import sys
import json
sys.path.insert(0, "/usr/lib/accessimind-desktop")
from dual_guard import inspect, require

os.umask(0o077)
work = Path("/run/accessimind-dual")
work.mkdir(mode=0o700, exist_ok=True)
require(work.is_dir() and not work.is_symlink() and work.stat().st_uid == 0
        and work.stat().st_mode & 0o077 == 0)
with (work / "lock").open("w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    plan = inspect()
    require(sys.argv[1:] == [plan["digest"]])
    approved = work / "approved"
    approved.write_text(json.dumps(plan))
    try:
        sys.exit(subprocess.call(["/usr/bin/calamares", "-c", "/etc/calamares-dual"], cwd="/"))
    finally:
        approved.unlink(missing_ok=True)
