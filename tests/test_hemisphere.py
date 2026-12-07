"""parse_hemisphere gives what parzer 0.6.2 gave."""

import csv
import math
import pathlib
import warnings

import pytest

import parzerpy._hemisphere

_PATH = pathlib.Path(__file__).parent / "data" / "reference_hemisphere.csv"
with _PATH.open(newline="", encoding="utf-8") as _fh:
    _ROWS = list(csv.DictReader(_fh))


def _run(fn, **kwargs):
    """The value and the warning messages (joined as in the CSV) of one call."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        value = fn(**kwargs)
    return value, " | ".join(str(w.message) for w in caught)


@pytest.mark.parametrize(
    argnames="row", argvalues=_ROWS, ids=lambda r: f"{r['lon']!r}-{r['lat']!r}"
)
def test_matches_parzer(row):
    value, messages = _run(
        parzerpy._hemisphere.parse_hemisphere, lon=row["lon"], lat=row["lat"]
    )
    assert messages == row["warning"]
    assert value == row["value"]


def test_four_hemispheres():
    parse = parzerpy._hemisphere.parse_hemisphere
    assert parse(lon="74.123E", lat="45N54.2356") == "NE"
    assert parse(lon=-120, lat=40.4183318) == "NW"
    assert parse(lon=-120, lat=-40.4183318) == "SW"
    assert parse(lon=120, lat=-40.4183318) == "SE"


def test_numbers_and_strings_agree():
    parse = parzerpy._hemisphere.parse_hemisphere
    assert parse(lon=-120, lat=40.4183318) == parse(lon="-120", lat="40.4183318")
    assert parse(lon=-120, lat=40) == parse(lon="-120", lat="40")
    assert parse(lon=1e-5, lat=-2e-5) == "SE"
    assert parse(lon=-1e-5, lat=-1e-5) == "SW"


def test_none_and_nan_give_empty_string_without_warning():
    parse = parzerpy._hemisphere.parse_hemisphere
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert parse(lon=None, lat=math.nan) == ""
        assert parse(lon=["-120", None], lat=[None, "45"]) == ["W", "N"]


def test_vector_warnings_follow_the_values():
    value, messages = _run(
        parzerpy._hemisphere.parse_hemisphere,
        lon=["190", "-200", "5"],
        lat=["95", "10", "abc"],
    )
    assert value == ["E", "N", "E"]
    # as parzer: for each pair, the longitude messages come before the latitude ones
    assert messages == (
        "longitude value within 180/360 range, got: 190.000000"
        " | not within -90/90 range, got: 95\n"
        "  check that you did not invert lon and lat"
        " | not within -180/360 range, got: -200"
        " | no digits detected, got: abc"
    )


def test_warning_points_at_the_caller():
    with pytest.warns(UserWarning, match="not within -90/90 range") as record:
        parzerpy._hemisphere.parse_hemisphere(lon="45", lat="190")
    assert record[0].filename == __file__


def test_empty_input_gives_empty_list():
    assert parzerpy._hemisphere.parse_hemisphere(lon=[], lat=()) == []


def test_one_value_with_a_list_of_one_gives_a_list():
    assert parzerpy._hemisphere.parse_hemisphere(lon="1", lat=["1"]) == ["NE"]


def test_bad_inputs():
    with pytest.raises(TypeError, match="lon must be a str"):
        parzerpy._hemisphere.parse_hemisphere(lon=object(), lat="45")
    with pytest.raises(TypeError, match="lat must contain str, int, float or None"):
        parzerpy._hemisphere.parse_hemisphere(lon="45", lat=[True])
    with pytest.raises(ValueError, match="lon and lat must have the same length"):
        parzerpy._hemisphere.parse_hemisphere(lon="45", lat=["45", "46"])
    with pytest.raises(ValueError, match="same length"):
        parzerpy._hemisphere.parse_hemisphere(lon=[], lat="45")
