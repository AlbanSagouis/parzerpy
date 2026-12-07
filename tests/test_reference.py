"""Every input of tests/data/reference_parse.csv gives what parzer 0.6.2 gave."""

import csv
import math
import pathlib
import warnings

import pytest

import parzerpy

_PATH = pathlib.Path(__file__).parent / "data" / "reference_parse.csv"
with _PATH.open(newline="", encoding="utf-8") as _fh:
    _ROWS = list(csv.DictReader(_fh))


@pytest.mark.parametrize(
    argnames="row", argvalues=_ROWS, ids=lambda r: f"{r['fn']}-{r['input']!r}"
)
def test_matches_parzer(row):
    parse = getattr(parzerpy, row["fn"])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        value = parse(row["input"])
    messages = " | ".join(str(w.message) for w in caught)
    assert messages == row["warning"]
    if row["value"] == "NA":
        assert math.isnan(value)
    else:
        assert math.isclose(value, float(row["value"]), rel_tol=1e-12)
