"""parse_lon_lat (without formats) gives what parzer 0.6.2 gave."""

import csv
import math
import pathlib
import warnings

import pytest

import parzerpy._lonlat

_PATH = pathlib.Path(__file__).parent / "data" / "reference_lon_lat.csv"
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


def _case(row):
    return pytest.param(row, id=f"{row['lon'][:30]!r}-{row['lat'][:30]!r}")


@pytest.mark.parametrize(argnames="row", argvalues=[_case(r) for r in _ROWS])
def test_matches_parzer(row):
    value, messages = _run(
        parzerpy._lonlat.parse_lon_lat, lon=row["lon"], lat=row["lat"]
    )
    assert messages == row["warning"]
    assert _same(value["lon"], row["out_lon"])
    assert _same(value["lat"], row["out_lat"])


def test_longitude_comes_first_in_the_result():
    res = parzerpy._lonlat.parse_lon_lat(lon="-120.43", lat="49.12")
    assert res == {"lon": -120.43, "lat": 49.12}
    assert list(res) == ["lon", "lat"]


def test_vectors_and_keep_the_other_value_of_a_pair():
    res, messages = _run(
        parzerpy._lonlat.parse_lon_lat, lon=["-190", "10"], lat=["92", "95"]
    )
    assert math.isnan(res["lon"][0]) and res["lon"][1] == 10.0
    assert all(math.isnan(v) for v in res["lat"])
    # as parzer: all the longitude messages, then all the latitude messages
    assert messages == (
        "not within -180/360 range, got: -190"
        " | not within -90/90 range, got: 92\n"
        "  check that you did not invert lon and lat"
        " | not within -90/90 range, got: 95\n"
        "  check that you did not invert lon and lat"
    )
    res, _ = _run(parzerpy._lonlat.parse_lon_lat, lon="12' 30'", lat=None)
    assert res["lon"] == 12.5 and math.isnan(res["lat"])


def test_numbers_and_strings_agree():
    parse = parzerpy._lonlat.parse_lon_lat
    assert parse(lon=-120, lat=45) == parse(lon="-120", lat="45")
    assert parse(lon=1e-5, lat=2e-5) == {"lon": 1e-5, "lat": 2e-5}


def test_agrees_with_parse_lon_and_parse_lat():
    forms = ["40°25'6\"", "40:25:6", "40d 25' 6\"", "40 25 6", "40,25,6", "40.4183"]
    res = parzerpy._lonlat.parse_lon_lat(lon=forms, lat=forms)
    assert res["lon"] == parzerpy._parse.parse_lon(lon=forms)
    assert res["lat"] == parzerpy._parse.parse_lat(lat=forms)


def test_none_and_nan_give_nan_without_a_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        res = parzerpy._lonlat.parse_lon_lat(lon=[-120, None], lat=[math.nan, 45])
    assert res["lon"][0] == -120 and res["lat"][1] == 45
    assert math.isnan(res["lon"][1]) and math.isnan(res["lat"][0])


def test_empty_input_and_a_list_of_one():
    parse = parzerpy._lonlat.parse_lon_lat
    assert parse(lon=[], lat=()) == {"lon": [], "lat": []}
    assert parse(lon="1", lat=["2"]) == {"lon": [1.0], "lat": [2.0]}


def test_warning_points_at_the_caller():
    with pytest.warns(UserWarning, match="not within -90/90 range") as record:
        parzerpy._lonlat.parse_lon_lat(lon="45", lat="190")
    assert record[0].filename == __file__


def test_bad_inputs():
    parse = parzerpy._lonlat.parse_lon_lat
    with pytest.raises(TypeError, match="lon must be a str"):
        parse(lon=object(), lat="45")
    with pytest.raises(TypeError, match="lat must contain str, int, float or None"):
        parse(lon="45", lat=[True])
    with pytest.raises(ValueError, match="lon and lat must have the same length"):
        parse(lon=[1, 2], lat=[1, 2, 3])
    with pytest.raises(ValueError, match="same length"):
        parse(lon=[], lat="45")
    with pytest.raises(TypeError):
        parse("1", "2", "3")  # no third positional argument


def test_generators_work_with_and_without_formats():
    parse = parzerpy._lonlat.parse_lon_lat
    expected = {"lon": [-74.34166666666667, 10.0], "lat": [45.5, 5.0]}
    kwargs = {"lon_format": "DDDMMSSH", "lat_format": "DDMMH"}
    lon = ["0742030W", "0100000E"]
    lat = ["4530N", "0500N"]
    assert parse(lon=lon, lat=lat, **kwargs) == expected
    assert parse(lon=iter(lon), lat=iter(lat), **kwargs) == expected
    assert parse(lon=(x for x in ["12", "10"]), lat=(x for x in ["4", "5"])) == {
        "lon": [12.0, 10.0],
        "lat": [4.0, 5.0],
    }
