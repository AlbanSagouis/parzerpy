"""Run Python coordinate parsers on inputs.csv, one row at a time.

Usage: venv/bin/python -I run_python.py
Writes results_python.csv (id, input, kind, library, result) and prints a table.
"""

import csv
import warnings

import coordinate_parser
import geopy.point
import iso6709
import lat_lon_parser
import pygeodesy

with warnings.catch_warnings():
    warnings.simplefilter("ignore")  # dms2dec has a SyntaxWarning at import
    import dms2dec.dms_convert


def _num(x):
    return f"{float(x):.6f}"


def _geopy(s):
    p = geopy.point.Point(s)
    parts = [_num(p.latitude), _num(p.longitude)]
    if p.altitude:
        parts.append(f"alt={p.altitude}")
    return " | ".join(parts)


def _llh(s):
    lat, lon, h = pygeodesy.parse3llh(s)
    return f"{_num(lat)} | {_num(lon)}" + (f" | h={h}" if h else "")


def _iso(s):
    loc = iso6709.Location(s)
    return f"{_num(loc.lat.decimal)} | {_num(loc.lng.decimal)}"


# One function per library, each takes the raw input string.
LIBRARIES = {
    "geopy.Point": _geopy,
    "pygeodesy.parseDMS": lambda s: _num(pygeodesy.parseDMS(s)),
    "pygeodesy.parse3llh": _llh,
    "pygeodesy.parseDDDMMSS": lambda s: _num(pygeodesy.parseDDDMMSS(s)),
    "lat_lon_parser.parse": lambda s: _num(lat_lon_parser.parse(s)),
    "coordinate_parser": lambda s: _num(coordinate_parser.parse_coordinate(s)),
    "dms2dec": lambda s: _num(dms2dec.dms_convert.dms2dec(s)),
    "iso6709.Location": _iso,
}


def _run_one(func, text):
    """Return 'ok: ...' or 'ERR Type: message'; never raises."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            result = "ok: " + func(text)
        except Exception as err:  # noqa: BLE001  one bad row must not stop the run
            result = f"ERR {type(err).__name__}: {str(err)[:80]}"
    if caught:
        result += f" [warning: {str(caught[0].message)[:60]}]"
    return result


def main():
    with open("inputs.csv", newline="", encoding="utf-8") as fh:
        inputs = list(csv.DictReader(fh))  # all fields stay strings: "" is not NA
    rows = [
        {
            "id": r["id"],
            "input": r["input"],
            "kind": r["kind"],
            "library": name,
            "result": _run_one(func, r["input"]),
        }
        for r in inputs
        for name, func in LIBRARIES.items()
    ]
    with open("results_python.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["id", "input", "kind", "library", "result"]
        )
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(
            f"{row['id']:>3} {row['kind']:<4} {row['input']!r:<34} {row['library']:<24} {row['result']}"
        )


if __name__ == "__main__":
    main()
