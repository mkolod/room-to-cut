"""Checks before a long job on a shared machine: enough idle cores and memory, one thread per worker
(used by room_to_cut/analysis/descriptive/frbus_by_grid.py)."""
from __future__ import annotations

THREAD_ENV = {"XLA_FLAGS": "--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1",
              "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}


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
    """Before a long job (rule of 2026-10-29): at least `min_idle_after` cores must stay idle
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
