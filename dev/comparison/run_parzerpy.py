"""Run parzerpy on inputs.csv and compare it with the parzer results.

Usage: uv run python dev/comparison/run_parzerpy.py
Prints one line per input: OK when parzerpy gives the same number (or NA) as
parzer in results_parzer.csv, DIFF otherwise.
"""

import csv
import math
import pathlib
import warnings

import parzerpy

HERE = pathlib.Path(__file__).parent


def _read(name):
    """Read a CSV of this folder into a list of dicts."""
    with (HERE / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _show(value):
    """Round a number to 9 digits as text, and write nan as NA."""
    return "NA" if math.isnan(value) else repr(round(value, 9))


def _run(row):
    """Run parzerpy on one input row and return the result as text."""
    text, fmt = row["input"], row["format"] or None
    if row["kind"] == "lat":
        return _show(parzerpy.parse_lat(text, format=fmt))
    if row["kind"] == "lon":
        return _show(parzerpy.parse_lon(text, format=fmt))
    pair = parzerpy.parse_llstr(text, format=fmt)
    return f"{_show(pair['lat'])} | {_show(pair['lon'])}"


def _expected(result):
    """Turn a result of results_parzer.csv into the same text as _run()."""
    parts = [part.strip() for part in result.split("|")]
    return " | ".join("NA" if p == "NA" else repr(round(float(p), 9)) for p in parts)


def main():
    """Print OK or DIFF for each input."""
    reference = {row["id"]: row["result"] for row in _read("results_parzer.csv")}
    for row in _read("inputs.csv"):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            got = _run(row)
        want = _expected(reference[row["id"]])
        print(row["id"], "OK" if got == want else f"DIFF parzerpy={got} parzer={want}")


if __name__ == "__main__":
    main()
