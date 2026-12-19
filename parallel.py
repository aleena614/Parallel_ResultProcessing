"""Parallel version: processes plus shared memory. Usage: python3 parallel.py --workers 4 [--lock]"""
import argparse
import time
from multiprocessing import Lock, Pool, shared_memory
import numpy as np
import core

A = {}            # name -> NumPy view of a shared block (filled in every process)
BLOCKS = {}       # name -> (SharedMemory object, shape, dtype)
LOCK = None


def share(name, shape, dtype):
    """Create a zero-filled array in shared memory."""
    size = int(np.prod(shape)) * np.dtype(dtype).itemsize
    shm = shared_memory.SharedMemory(create=True, size=size)
    BLOCKS[name] = (shm, shape, dtype)
    A[name] = np.ndarray(shape, dtype, buffer=shm.buf)
    return A[name]


def describe():
    return {k: (shm.name, shape, dtype) for k, (shm, shape, dtype) in BLOCKS.items()}


def init(lock):
    global LOCK
    LOCK = lock


def attach(info):
    """In a worker: open the shared blocks by name (the data is not copied)."""
    for k, (shm_name, shape, dtype) in info.items():
        if k not in A:
            shm = shared_memory.SharedMemory(name=shm_name)
            BLOCKS[k] = (shm, shape, dtype)
            A[k] = np.ndarray(shape, dtype, buffer=shm.buf)


def phase1(info, w, lo, hi):
    """Grades and per-student totals for one slice of records."""
    attach(info)
    # A["partial"][w] is this worker's private row, so no lock is needed
    dist = core.process_records(A, lo, hi, A["partial"][w], A["cls_of"])
    if "shared_dist" in A:                        # lock experiment only
        with LOCK:
            A["shared_dist"][:] += dist
        return None
    return dist                                   # separate counters, combined later


def phase2(info, lo, hi):
    """Add the workers' rows, compute GPAs and the class histogram for students lo..hi."""
    attach(info)
    totals = A["partial"][:, lo:hi].sum(axis=0, dtype=np.uint32)
    A["gpa"][lo:hi] = core.gpa_from_totals(totals)
    start = max(lo, 1)                            # index 0 is not a student
    return core.class_histogram(A["cls_of"][start:hi], A["gpa"][start:hi])


def phase3(info, lo, hi, table):
    """Look up each student's rank."""
    attach(info)
    A["rank"][lo:hi] = table[A["cls_of"][lo:hi], A["gpa"][lo:hi]]


def split(n, parts):
    edges = [n * i // parts for i in range(parts + 1)]
    return list(zip(edges[:-1], edges[1:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--lock", action="store_true", help="use one locked grade counter")
    args = ap.parse_args()
    p = args.workers
    try:
        data = core.load("input.csv", share)      # read straight into shared memory
        n = len(data["sid"])
        students = n // 5

        start = time.perf_counter()               # includes process start-up
        share("cls_of", (students + 1,), np.uint8)
        share("partial", (p, students + 1), np.uint32)
        share("gpa", (students + 1,), np.uint16)
        share("rank", (students + 1,), np.uint32)
        if args.lock:
            share("shared_dist", (core.COURSES * 9,), np.int64)
        info = describe()
        with Pool(p, initializer=init, initargs=(Lock(),)) as pool:
            # starmap returns only when every worker has finished: it is the barrier
            dists = pool.starmap(phase1, [(info, w, lo, hi) for w, (lo, hi) in enumerate(split(n, p))])
            hists = pool.starmap(phase2, [(info, lo, hi) for lo, hi in split(students + 1, p)])
            table = core.rank_table(sum(hists))   # serial step
            pool.starmap(phase3, [(info, lo, hi, table) for lo, hi in split(students + 1, p)])
            dist = A["shared_dist"].copy() if args.lock else sum(dists)
            elapsed = time.perf_counter() - start
        print(f"Processing time: {elapsed:.4f} s")
        core.write_outputs("parallel_output", A["cls_of"][1:], A["gpa"][1:], A["rank"][1:], dist)
    finally:
        A.clear()
        data = None
        for shm, _, _ in BLOCKS.values():
            shm.unlink()                          # free the shared memory


if __name__ == "__main__":
    main()
