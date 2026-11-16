"""Pin the run to the measured core set with one thread per worker (the pattern of roomtocut.analysis.cpu).

The build machine has ten fast Cortex-X925 cores (5-9, 15-19) and ten slower Cortex-A725 cores
(0-4, 10-14). The dry-run run time (section 8) is measured on the ten fast cores plus two slow ones
with one thread per worker; the real run and the dry run use the same set (config mc.cpu_set), at
most 12 cores (mc.max_cores). Child processes (joblib workers) inherit the affinity mask and the
thread settings.
"""
from __future__ import annotations

import os

THREAD_ENV = {"XLA_FLAGS": "--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1",
              "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}


def pin(c: dict) -> dict:
    """Restrict this process (and every child started after it) to config mc.cpu_set, at most
    mc.max_cores cores, with one thread per worker. Raises if the set is larger than the limit or
    not available on this machine."""
    cores = sorted(int(x) for x in c["mc"]["cpu_set"])
    if len(cores) > int(c["mc"]["max_cores"]):
        raise ValueError(f"mc.cpu_set has {len(cores)} cores, above mc.max_cores")
    avail = os.sched_getaffinity(0)
    if not set(cores) <= avail:
        raise RuntimeError(f"cores {sorted(set(cores) - avail)} are not available here")
    os.sched_setaffinity(0, cores)
    for k, v in THREAD_ENV.items():
        os.environ[k] = v
    try:
        from threadpoolctl import threadpool_limits
        threadpool_limits(1)
    except ImportError:      # pragma: no cover - threadpoolctl is a dependency
        pass
    return {"cores": sorted(os.sched_getaffinity(0)), "threads_per_worker": 1}


def _cpu_times() -> dict[int, tuple[int, int]]:
    out = {}
    with open("/proc/stat") as f:
        for line in f:
            if line.startswith("cpu") and line[3].isdigit():
                parts = line.split()
                vals = list(map(int, parts[1:]))
                idle = vals[3] + vals[4]
                out[int(parts[0][3:])] = (idle, sum(vals))
    return out


def idle_cores(seconds: float = 2.0, busy_max: float = 0.25) -> int:
    """Number of cores machine-wide whose busy share over `seconds` is below busy_max."""
    import time
    a = _cpu_times()
    time.sleep(seconds)
    b = _cpu_times()
    n = 0
    for c, (i1, t1) in b.items():
        i0, t0 = a.get(c, (i1, t1))
        dt = t1 - t0
        if dt <= 0 or 1 - (i1 - i0) / dt < busy_max:
            n += 1
    return n


def mem_available_gb() -> float:
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 ** 2
    return float("nan")


def guard(jobs: int, min_idle_after: int = 3, min_mem_gb: float = 40.0) -> dict:
    """Before a long job (author rule 2026-10-29): at least `min_idle_after` cores must stay idle
    machine-wide once `jobs` workers start, and MemAvailable must be at least min_mem_gb.
    Raises otherwise; returns the measurements."""
    idle = idle_cores()
    mem = mem_available_gb()
    if idle - jobs < min_idle_after:
        raise RuntimeError(f"only {idle} idle cores; {jobs} workers would leave fewer than "
                           f"{min_idle_after} idle")
    if mem < min_mem_gb:
        raise RuntimeError(f"MemAvailable {mem:.1f} GB below {min_mem_gb} GB")
    return {"idle_cores_before": idle, "mem_available_gb_before": mem}


def start_mem_watchdog(min_mem_gb: float = 40.0, every: float = 20.0) -> None:
    """A daemon thread that stops the whole process group (this process and its workers) if
    MemAvailable falls below min_mem_gb (author rule 2026-10-29)."""
    import signal
    import sys
    import threading
    import time

    def watch():
        while True:
            m = mem_available_gb()
            if m < min_mem_gb:
                print(f"MEMORY WATCHDOG: MemAvailable {m:.1f} GB < {min_mem_gb} GB; stopping",
                      file=sys.stderr, flush=True)
                os.killpg(os.getpgrp(), signal.SIGTERM)
            time.sleep(every)
    threading.Thread(target=watch, daemon=True).start()
