"""parse_parts_lat/lon and pz_degree/minute/second give what parzer 0.6.2 gave."""

import csv
import math
import pathlib
import warnings

import pytest

import parzerpy._parts

_PATH = pathlib.Path(__file__).parent / "data" / "reference_parts.csv"
with _PATH.open(newline="", encoding="utf-8") as _fh:
    _ROWS = list(csv.DictReader(_fh))


def _run(fn, **kwargs):
    """The value and the warning messages (joined as in the CSV) of one call."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        value = fn(**kwargs)
    return value, " | ".join(str(w.message) for w in caught)


def _same(actual, expected):
    if expected == "NA":
        return math.isnan(actual)
    return math.isclose(actual, float(expected), rel_tol=1e-12)


@pytest.mark.parametrize(
    argnames="row", argvalues=_ROWS, ids=lambda r: f"{r['fn']}-{r['input']!r}"
)
def test_matches_parzer(row):
    parse = getattr(parzerpy._parts, row["fn"])
    value, messages = _run(parse, **{_ARG[row["fn"]]: row["input"]})
    assert messages == row["warning"]
    for key in ("degree", "minute", "second"):
        assert _same(value[key], row[key]), key
    if row["degree"] != "NA":
        assert isinstance(value["degree"], int)
        assert isinstance(value["minute"], int)


_ARG = {"parse_parts_lat": "lat", "parse_parts_lon": "lon"}


def test_one_value_gives_scalars_and_an_iterable_gives_lists():
    one = parzerpy._parts.parse_parts_lat(lat="45N54.2356")
    assert (one["degree"], one["minute"]) == (45, 54)
    assert one["second"] == pytest.approx(14.136)
    many = parzerpy._parts.parse_parts_lon(lon=["45W54.30", "45W54.30"])
    assert many["degree"] == [-45, -45]
    assert many["minute"] == [54, 54]
    assert many["second"] == pytest.approx([18.0, 18.0])
    assert list(many) == ["degree", "minute", "second"]


def test_missing_values_are_nan_without_a_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        res = parzerpy._parts.parse_parts_lat(lat=["45.5", None, math.nan])
    assert res["degree"][0] == 45
    assert all(math.isnan(res[key][i]) for key in res for i in (1, 2))


def test_vector_warnings_and_nan_rows():
    res, messages = _run(parzerpy._parts.parse_parts_lat, lat=["45.5", "x", None])
    assert messages == "no digits detected, got: x"
    assert res["degree"][0] == 45
    assert math.isnan(res["degree"][1])
    assert res["second"][0] == 0.0
    assert math.isnan(res["second"][2])


def test_empty_input_gives_empty_lists():
    assert parzerpy._parts.parse_parts_lon(lon=[]) == {
        "degree": [],
        "minute": [],
        "second": [],
    }


def test_sign_sits_on_the_first_non_zero_part():
    parse = parzerpy._parts.parse_parts_lat
    assert parse(lat="-0.5") == {"degree": 0, "minute": -30, "second": 0.0}
    res = parse(lat="-0.001")
    assert (res["degree"], res["minute"]) == (0, 0)
    assert res["second"] == pytest.approx(-3.6)
    assert parse(lat="0.5S") == parse(lat="-0.5")
    assert parzerpy._parts.parse_parts_lon(lon="0.5W") == parse(lat="-0.5")
    res = parse(lat="-45.5")
    assert (res["degree"], res["minute"]) == (-45, 30)
    assert parse(lat="0") == parse(lat="-0")


def test_never_60_minutes_or_seconds_and_carry_reaches_degrees():
    tricky = ["10.35", "0.1", "0.7", "1.15", "20.2", "33.3", "89.99999999999"]
    tricky += ["59.99999999999", "0.99999999999", "-10.35", "45.0833333333333"]
    res = parzerpy._parts.parse_parts_lat(lat=tricky)
    assert all(abs(m) < 60 for m in res["minute"])
    assert all(0 <= abs(s) < 60 for s in res["second"])
    res = parzerpy._parts.parse_parts_lat(lat="10.99999999999999")
    assert (res["degree"], res["minute"]) == (11, 0)
    res = parzerpy._parts.parse_parts_lat(lat="-10.99999999999999")
    assert (res["degree"], res["minute"]) == (-11, 0)


def test_parts_add_up_to_the_decimal_value():
    values = [n * 0.05 for n in range(-100, 101)] + [1 / 3, -1 / 3, 0.1 + 0.2, 1e-6]
    res = parzerpy._parts.parse_parts_lat(lat=values)
    for i, value in enumerate(values):
        parts = (res["degree"][i], res["minute"][i], res["second"][i])
        first = next((p for p in parts if p != 0), 1)
        sign = -1 if first < 0 else 1
        rebuilt = sign * (abs(parts[0]) + abs(parts[1]) / 60 + abs(parts[2]) / 3600)
        assert rebuilt == pytest.approx(value, abs=1e-9)


def test_bad_types():
    with pytest.raises(TypeError, match="lat must be a str"):
        parzerpy._parts.parse_parts_lat(lat=object())
    with pytest.raises(TypeError, match="lon must contain str, int, float or None"):
        parzerpy._parts.parse_parts_lon(lon=[b"45"])


def test_pz_functions_agree_with_parse_parts():
    x = ["10.35", "-0.5", "45", "-45.25", "0.001", "-0.001"]
    parts = parzerpy._parts.parse_parts_lat(lat=x)
    assert parzerpy._parts.pz_degree(lat=x) == parts["degree"]
    assert parzerpy._parts.pz_minute(lat=x) == parts["minute"]
    assert parzerpy._parts.pz_second(lat=x) == parts["second"]
    assert (
        parzerpy._parts.pz_minute(lon=x)
        == parzerpy._parts.parse_parts_lon(lon=x)["minute"]
    )


def test_pz_functions_on_one_value():
    assert parzerpy._parts.pz_degree(lat=-45.23323) == -45
    assert parzerpy._parts.pz_minute(lat=-45.23323) == 13
    assert parzerpy._parts.pz_minute(lat=-0.5) == -30
    assert parzerpy._parts.pz_degree(45.23323) == 45  # the first argument is lon
    assert parzerpy._parts.pz_minute(lon=45.23323) == 13
    assert parzerpy._parts.pz_second(lon=45.23323) == pytest.approx(59.628, abs=1e-3)
    assert parzerpy._parts.pz_degree(lat="- 45.5") == -45
    assert parzerpy._parts.pz_minute(lat="- 45.5") == 30


@pytest.mark.parametrize(
    argnames="text",
    argvalues=["40.4183318", "40.4183318° N", '40° 25´ 5.994" N', "40° 25.0999’"]
    + ["N40°25’5.994", "40 25 5.994", "40:25:6N", '40d 25’ 6" N', "40-25-5.994N"],
)
def test_pz_functions_on_varied_formats(text):
    assert parzerpy._parts.pz_degree(lat=text) == 40
    assert parzerpy._parts.pz_minute(lat=text) == 25
    assert round(parzerpy._parts.pz_second(lat=text)) == 6


def test_pz_functions_warn_on_bad_values_and_not_on_nan():
    for fn in (
        parzerpy._parts.pz_degree,
        parzerpy._parts.pz_minute,
        parzerpy._parts.pz_second,
    ):
        with pytest.warns(UserWarning, match="not within -90/90 range"):
            assert math.isnan(fn(lat="445.23323"))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert math.isnan(fn(lon=math.nan))


def test_pz_functions_need_exactly_one_of_lon_and_lat():
    for fn in (
        parzerpy._parts.pz_degree,
        parzerpy._parts.pz_minute,
        parzerpy._parts.pz_second,
    ):
        with pytest.raises(ValueError, match="give exactly one of lon or lat"):
            fn()
        with pytest.raises(ValueError, match="give exactly one of lon or lat"):
            fn(lon=4, lat=5)
    with pytest.raises(TypeError, match="lon must be a str"):
        parzerpy._parts.pz_degree(lon=object())
