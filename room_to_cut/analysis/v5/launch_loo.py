"""v5 sensitivity launcher (author decision 2026-11-24, the internal decision log): FRB/US with the
historical path re-estimated without the 1928-30 peaks, on machine-B cores handed over by the
coordinator. Like the v4 scheduler: one chunk per given core at a time, `taskset -c <core>` without
nice, MemAvailable check, never touches other processes. Each chunk process is
`python -m roomtocut.analysis.v4 loo --chunk k --chunks K --cores <core>`, so
`pgrep -f 'roomtocut.analysis.v4'` matches it (another job queue skips its core); this launcher's
own command line does not match. Chunks are claimed with an exclusive file, so a second launcher
started later with other cores takes only unclaimed chunks; a finished chunk (its table exists) is
never re-run.

  cd a copy of this repository && nohup python3 room_to_cut/analysis/v5/launch_loo.py --cores 5,6,7 \
      > logs/loo/launcher_$(date +%H%M%S).log 2>&1 &

Afterwards: PYTHONPATH=src .venv/bin/python -m roomtocut.analysis.v4 loo_summary --chunks 24
"""
import argparse
import os
import subprocess
import time

H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(H, "..", "..", "..", ".."))
PY = os.path.join(ROOT, ".venv", "bin", "python")
LOGS = os.path.join(ROOT, "logs", "loo")
TABLES = os.path.join(ROOT, "data", "interim", "v4", "loo")
MIN_MEM_KB = 20 * 1024 * 1024


def memavail() -> int:
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable"):
                return int(line.split()[1])
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cores", required=True, help="comma-separated cores handed over, e.g. 5,6,7")
    ap.add_argument("--chunks", type=int, default=24)
    args = ap.parse_args()
    cores = [int(x) for x in args.cores.split(",") if x.strip()]
    os.makedirs(LOGS, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"),
               RTC_AUDIT_RAW=os.path.join(ROOT, "data", "raw"), PYTHONHASHSEED="0")
    log = open(os.path.join(LOGS, "launcher.log"), "a")

    def say(*a):
        log.write(time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(map(str, a)) + "\n")
        log.flush()

    def claim(k: int) -> bool:
        if os.path.exists(os.path.join(TABLES, f"loo_chunk_{k}_of_{args.chunks}.pkl")):
            return False
        try:
            fd = os.open(os.path.join(LOGS, f"chunk_{k}_of_{args.chunks}.claim"),
                         os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        os.write(fd, f"{os.getpid()} {time.time()}\n".encode())
        os.close(fd)
        return True

    todo = list(range(args.chunks))
    running = {}                                  # core -> (Popen, chunk)
    say("launcher start, cores", cores, "chunks", args.chunks)
    while True:
        for c, (p, k) in list(running.items()):
            if p.poll() is not None:
                say("done chunk", k, "core", c, "rc", p.returncode)
                del running[c]
        free = [c for c in cores if c not in running]
        while free and todo and memavail() >= MIN_MEM_KB:
            k = todo.pop(0)
            if not claim(k):
                continue
            c = free.pop(0)
            cmd = ["taskset", "-c", str(c), PY, "-m", "roomtocut.analysis.v4", "loo",
                   "--chunk", str(k), "--chunks", str(args.chunks), "--cores", str(c)]
            out = open(os.path.join(LOGS, f"chunk_{k}_of_{args.chunks}.log"), "w")
            p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT)
            running[c] = (p, k)
            say("start chunk", k, "core", c, "pid", p.pid, "memavail_kb", memavail())
        if not running and not todo:
            break
        time.sleep(20)
    say("ALL DONE (this launcher)")


if __name__ == "__main__":
    main()
