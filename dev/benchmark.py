"""Time parzerpy.parse_lat: median of 5 runs, on 100k and 1M strings.

Usage: uv run python dev/benchmark.py
The inputs are the 12 strings of the first spike, repeated. "valid" drops the
one that gives a warning. Warnings are ignored, which is their cheapest case.
"""

import statistics
import time
import warnings

import parzerpy

DEG, PRIME, DPRIME = chr(0xB0), chr(0x2032), chr(0x2033)
MIXED = [
    "45.5",
    "45.5N",
    f"45{DEG}30'N",
    f'45{DEG} 30\' 36" S',
    "N 45 30 36",
    "-45.123456",
    "45d30m36sN",  # "m" is not a direction letter: nan and a warning
    f"45{DEG} 30{PRIME} 36{DPRIME} N",
    "12 34 56.789",
    "S45.5",
    "45-30-36 N",
    "0.0001",
]
VALID = [s for s in MIXED if s != "45d30m36sN"]


def median_ms(strings: list[str], *, runs: int = 5) -> float:
    """Median time of `parzerpy.parse_lat(strings)` over `runs` runs, in ms."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        parzerpy.parse_lat(strings)
        times.append(time.perf_counter() - start)
    return statistics.median(times) * 1000


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    for label, base in [("valid", VALID), ("mixed", MIXED)]:
        for n in (100_000, 1_000_000):
            strings = [base[i % len(base)] for i in range(n)]
            print(f"parzerpy {label:5} n={n:>9,}: {median_ms(strings):8.0f} ms")
