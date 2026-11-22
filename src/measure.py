"""Small helper to measure time and memory of one function call.

time   : wall clock with time.perf_counter. Fast calls are repeated a few
         times and the best time is kept, so one slow moment of the computer
         does not spoil the number.
memory : peak extra memory (kB) that Python allocated during the call,
         from tracemalloc. It is measured in a separate run, because
         tracemalloc makes the code slower. Calls that take longer than
         mem_limit seconds are not measured (the number is None).
"""
import time
import tracemalloc


def measure(fn, *args, memory=True, mem_limit=6.0, **kwargs):
    """Returns (result, milliseconds, peak_kb or None)."""
    t0 = time.perf_counter()
    result = fn(*args, **kwargs)
    best = time.perf_counter() - t0
    if best < 0.05:
        for _ in range(4):
            t0 = time.perf_counter()
            fn(*args, **kwargs)
            best = min(best, time.perf_counter() - t0)
    peak_kb = None
    if memory and best < mem_limit:
        tracemalloc.start()
        fn(*args, **kwargs)
        peak_kb = tracemalloc.get_traced_memory()[1] / 1024.0
        tracemalloc.stop()
    return result, best * 1000.0, peak_kb
