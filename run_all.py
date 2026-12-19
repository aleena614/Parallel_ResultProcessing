"""Runs every measurement the assignment asks for, then builds the Word report.
Usage: python3 run_all.py            (--min-time and --start are only for testing)"""
import argparse, cProfile, io, json, math, platform, pstats, statistics, subprocess, sys
import memory

ap = argparse.ArgumentParser()
ap.add_argument("--min-time", type=float, default=2.0)
ap.add_argument("--start", type=int, default=1_800_000)
args = ap.parse_args()
PY, FILES = sys.executable, ["gpa", "ranks", "distribution"]
res = {"trials": []}

def run(*cmd):
    out = subprocess.run([PY, *cmd], check=True, capture_output=True, text=True).stdout
    return float(out.split("Processing time:")[1].split()[0]) if "Processing time:" in out else out

def five(*cmd, check=False):
    times = []
    for i in range(5):
        times.append(run(*cmd))
        print(" ", " ".join(cmd), f"run {i + 1}: {times[-1]} s")
        if check:
            for f in FILES:          # diff exits with an error if the files differ
                subprocess.run(["diff", "-q", f"serial_output/{f}.csv", f"parallel_output/{f}.csv"], check=True)
    return times

def try_size(n):
    run("generate_data.py", "--records", str(n))
    t = statistics.median(run("serial.py") for _ in range(3))
    res["trials"].append([n, t])
    print(f"Size rule: N = {n:,} -> {t:.4f} s")
    return t

# Size rule: smallest N = start + k million whose serial processing takes the minimum time
step, start = 1_000_000, args.start
t = try_size(start)
n = start
if t < args.min_time:
    n = start + max(1, math.ceil((args.min_time * start / t - start) / step)) * step
    t = try_size(n)
    while t < args.min_time:
        n += step
        t = try_size(n)
    while n - step > start and try_size(n - step) >= args.min_time:
        n -= step
while True:
    run("generate_data.py", "--records", str(n))
    res["serial"] = five("serial.py")
    if statistics.median(res["serial"]) >= args.min_time:
        break
    n += step
res["N"] = n

res["parallel"] = {str(p): five("parallel.py", "--workers", str(p), check=True) for p in (1, 2, 4, 8)}
res["lock"] = five("parallel.py", "--workers", "4", "--lock", check=True)
res["memory"] = {"Serial": memory.peak([PY, "serial.py"])}
for p in (1, 2, 4, 8):
    res["memory"][f"{p} workers"] = memory.peak([PY, "parallel.py", "--workers", str(p)])
print("Memory (PSS MB, RSS MB):", res["memory"])

subprocess.run([PY, "-m", "cProfile", "-o", "serial.prof", "serial.py"], check=True, capture_output=True)
text = io.StringIO()
stats = pstats.Stats("serial.prof", stream=text).strip_dirs()
stats.sort_stats("tottime").print_stats(8)
res["profile"] = text.getvalue()[text.getvalue().index("ncalls"):].strip()

lscpu = subprocess.run(["lscpu"], capture_output=True, text=True).stdout
keys = ("Architecture", "Model name", "CPU(s):", "Thread(s)", "Core(s)", "Socket(s)", "Hypervisor")
res["lscpu"] = "\n".join(l for l in lscpu.splitlines() if l.startswith(keys))
res["system"] = f"{platform.platform()}, Python {platform.python_version()}"
json.dump(res, open("results.json", "w"), indent=1)
subprocess.run([PY, "make_report.py"], check=True)
