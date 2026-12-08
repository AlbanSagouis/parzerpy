"""Numbers as input (not text) give what parzer 0.6.2 gave."""

import csv
import math
import pathlib
import warnings

import pytest

import parzerpy

_PATH = pathlib.Path(__file__).parent / "data" / "reference_numeric.csv"
with _PATH.open(newline="", encoding="utf-8") as _fh:
    _ROWS = list(csv.DictReader(_fh))


def _number(text: str) -> float:
    """The exact double of a reference row: hexadecimal, or Inf and -Inf."""
    return float.fromhex(text) if text.startswith(("0x", "-0x")) else float(text)


def _call(row: dict[str, str]):
    number = _number(row["number"])
    fmt = row["format"] or None
    if row["fn"] == "parse_lat":
        return parzerpy.parse_lat(number, format=fmt)
    if row["fn"] == "parse_lon":
        return parzerpy.parse_lon(number, format=fmt)
    return parzerpy.parse_hemisphere(lon=number, lat=number)


@pytest.mark.parametrize(
    argnames="row",
    argvalues=_ROWS,
    ids=lambda r: f"{r['fn']}-{r['format']!r}-{r['number']}",
)
def test_matches_parzer(row):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        value = _call(row)
    assert " | ".join(str(w.message) for w in caught) == row["warning"]
    if row["fn"] == "parse_hemisphere":
        assert value == row["value"]
    elif row["value"] == "NA":
        assert math.isnan(value)
    else:
        assert math.isclose(value, float(row["value"]), rel_tol=1e-12)
        # the sign of zero is part of the result (-0.0 is not 0.0 for hemispheres)
        assert math.copysign(1.0, value) == math.copysign(1.0, float(row["value"]))
