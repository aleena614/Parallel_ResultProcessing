"""Peak memory of a command, added over the parent and all child processes."""
import subprocess
import time
import psutil

def peak(cmd):
    """Returns (PSS MB, RSS MB). PSS counts a shared page once; RSS counts it in every process."""
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL)
    root = psutil.Process(proc.pid)
    best = [0, 0]
    while proc.poll() is None:
        pss = rss = 0
        try:
            for p in [root] + root.children(recursive=True):
                m = p.memory_full_info()
                pss += m.pss
                rss += m.rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        best = [max(best[0], pss), max(best[1], rss)]
        time.sleep(0.02)
    if proc.returncode:
        raise SystemExit(f"{cmd} failed")
    return [round(x / 1024**2, 1) for x in best]
