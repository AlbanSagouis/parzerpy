"""Random inputs give what parzer 0.6.2 gave (tests/data/reference_fuzz.csv).

The inputs are random text made by dev/make_reference_fuzz.R, with and without
a format, and random strings for parse_llstr(). They find the cases that nobody
wrote a test for.
"""

import csv
import math
import pathlib
import warnings

import pytest

import parzerpy

_PATH = pathlib.Path(__file__).parent / "data" / "reference_fuzz.csv"
with _PATH.open(newline="", encoding="utf-8") as _fh:
    _ROWS = list(csv.DictReader(_fh))


def _call(row: dict[str, str]):
    fmt = row["format"] or None
    if row["fn"] == "parse_lat":
        return parzerpy.parse_lat(row["input"], format=fmt)
    if row["fn"] == "parse_lon":
        return parzerpy.parse_lon(row["input"], format=fmt)
    result = parzerpy.parse_llstr(row["input"])
    return f"{result['lat']!r}|{result['lon']!r}"


def _same(value: float, expected: str) -> bool:
    if expected == "NA":
        return math.isnan(value)
    return math.isclose(value, float(expected), rel_tol=1e-12) and (
        math.copysign(1.0, value) == math.copysign(1.0, float(expected))
    )


@pytest.mark.parametrize(
    argnames="row",
    argvalues=_ROWS,
    ids=lambda r: f"{r['fn']}-{r['format']!r}-{r['input']!r}",
)
def test_matches_parzer(row):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        value = _call(row)
    assert " | ".join(str(w.message) for w in caught) == row["warning"]
    if row["fn"] == "parse_llstr":
        lat, lon = value.split("|")
        expected_lat, expected_lon = row["value"].split("|")
        assert _same(float(lat), expected_lat)
        assert _same(float(lon), expected_lon)
    else:
        assert _same(value, row["value"])
