"""Pin the run to the measured core set with one thread per worker (author decision
2026-10-26, before freeze; preregistration section 12).

The build machine has ten fast Cortex-X925 cores (5-9, 15-19) and ten slower Cortex-A725 cores
(0-4, 10-14). The dry-run run time (section 12) was measured on the ten fast cores plus two slow
ones with one thread per worker; the real run and the dry run use the same set (config
mc.cpu_set). Child processes (joblib workers, FRB/US workers) inherit the affinity mask and the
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
