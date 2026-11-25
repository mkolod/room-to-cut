"""v6 sensitivity launcher (author approval 2026-11-24, the internal decision log "the paper v6").

Runs the v6 tasks one per given core at a time (`taskset -c <core>`, no nice), in the order listed,
claiming each task with an exclusive file so a second launcher started later with other cores takes
only unclaimed tasks; a task whose output table exists is skipped. MemAvailable must stay >= 40 GB.
Never touches other processes.

  cd <worktree> && nohup python3 room_to_cut/analysis/v6/launch.py --cores 0 \
      > logs/v6/launcher_$(date +%H%M%S).log 2>&1 &
  --tasks refit_full: the 48 chunks of the full refit (the internal decision log, 2026-11-25 entry) instead.
"""
import argparse
import os
import subprocess
import time

H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(H, "..", "..", "..", ".."))
PY = "python"
RAW = "data/raw"
LOGS = os.path.join(ROOT, "logs", "v6")
TABLES = os.path.join(ROOT, "data", "interim", "v6")
MIN_MEM_KB = 40 * 1024 * 1024
SD_CHUNKS = 6

TASKS = ([("zeroinv", "rules", 0, 1), ("refit", None, 0, 1), ("xmachine", None, 0, 1),
          ("zeroinv", "frbus", 0, 1), ("zeroinv", "nk", 0, 1), ("samedraw", "rules", 0, 1)]
         + [("samedraw", "frbus", k, SD_CHUNKS) for k in range(SD_CHUNKS)])
RF_CHUNKS = 48  # = v6.REFIT_FULL_CHUNKS
TASKS_REFIT_FULL = [("refit_full", None, k, RF_CHUNKS) for k in range(RF_CHUNKS)]


def name(t):
    cmd, fam, k, K = t
    if cmd == "refit_full":
        return f"{cmd}_{k}_of_{K}"
    return f"{cmd}_{fam}_{k}_of_{K}" if fam else cmd


def done(t):
    cmd, fam, k, K = t
    if cmd in ("refit", "xmachine"):
        return os.path.exists(os.path.join(ROOT, "room_to_cut/analysis/v6",
                                           (cmd + ".yaml") if cmd == "refit"
                                           else "xmachine_machine-A.yaml"))
    return os.path.exists(os.path.join(TABLES, name(t) + ".pkl"))


def memavail() -> int:
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable"):
                return int(line.split()[1])
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cores", required=True)
    ap.add_argument("--tasks", choices=["v6", "refit_full"], default="v6")
    args = ap.parse_args()
    cores = [int(x) for x in args.cores.split(",") if x.strip()]
    os.makedirs(LOGS, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"), RTC_AUDIT_RAW=RAW,
               PYTHONHASHSEED="0")
    log = open(os.path.join(LOGS, "launcher.log"), "a")

    def say(*a):
        log.write(time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(map(str, a)) + "\n")
        log.flush()

    def claim(t) -> bool:
        if done(t):
            return False
        try:
            fd = os.open(os.path.join(LOGS, name(t) + ".claim"), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        os.write(fd, f"{os.getpid()} {time.time()}\n".encode())
        os.close(fd)
        return True

    todo = list(TASKS if args.tasks == "v6" else TASKS_REFIT_FULL)
    running = {}
    say("launcher start, cores", cores)
    while True:
        for c, (p, t) in list(running.items()):
            if p.poll() is not None:
                say("done", name(t), "core", c, "rc", p.returncode)
                del running[c]
        free = [c for c in cores if c not in running]
        while free and todo and memavail() >= MIN_MEM_KB:
            t = todo.pop(0)
            if not claim(t):
                continue
            c = free.pop(0)
            cmd, fam, k, K = t
            argv = ["taskset", "-c", str(c), PY, "-m", "roomtocut.analysis.v6", cmd,
                    "--cores", str(c)]
            if fam:
                argv += ["--fam", fam, "--chunk", str(k), "--chunks", str(K)]
            if cmd == "refit_full":
                argv += ["--chunk", str(k), "--chunks", str(K)]
            if cmd == "xmachine":
                argv += ["--host", "machine-A"]
            out = open(os.path.join(LOGS, name(t) + ".log"), "w")
            running[c] = (subprocess.Popen(argv, cwd=ROOT, env=env, stdout=out,
                                           stderr=subprocess.STDOUT), t)
            say("start", name(t), "core", c, "pid", running[c][0].pid)
        if not running and not todo:
            say("launcher end")
            return
        time.sleep(10)


if __name__ == "__main__":
    main()
