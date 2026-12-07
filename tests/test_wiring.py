"""The format argument of parse_llstr() and parse_lon_lat() goes to the format route."""

import math

import pytest

import parzerpy


def test_parse_llstr_format_reads_pairs_and_keeps_missing_values_as_nan():
    res = parzerpy.parse_llstr(["45 074", None, "30 100"], format="DD DDD")
    assert res["lat"][0] == 45.0
    assert res["lat"][2] == 30.0
    assert res["lon"][0] == 74.0
    assert res["lon"][2] == 100.0
    assert math.isnan(res["lat"][1])
    assert math.isnan(res["lon"][1])


def test_parse_llstr_format_one_string_gives_floats():
    res = parzerpy.parse_llstr("45 074", format="DD DDD")
    assert res == {"lat": 45.0, "lon": 74.0}


def test_parse_llstr_format_warns_once_for_all_bad_strings():
    with pytest.warns(UserWarning, match="NA for 2 value") as caught:
        parzerpy.parse_llstr(["45 074", "x", "y"], format="DD DDD")
    assert len(caught) == 1


def test_parse_llstr_checks_order_with_a_format():
    with pytest.raises(ValueError, match="order must be"):
        parzerpy.parse_llstr("45 074", format="DD DDD", order="up")


def test_parse_lon_lat_format_for_longitude_only():
    res = parzerpy.parse_lon_lat(
        lon=["0742030W", "0742030E"], lat=["45", "46"], lon_format="DDDMMSSH"
    )
    assert res["lon"] == pytest.approx([-74.3416666667, 74.3416666667])
    assert res["lat"] == [45.0, 46.0]


def test_parse_lon_lat_formats_for_both():
    res = parzerpy.parse_lon_lat(
        lon="0742030W", lat="4530N", lon_format="DDDMMSSH", lat_format="DDMMH"
    )
    assert res["lat"] == 45.5
    assert res["lon"] == pytest.approx(-74.3416666667)


def test_parse_lon_lat_with_format_still_checks_lengths():
    with pytest.raises(ValueError, match="same length"):
        parzerpy.parse_lon_lat(lon=["1", "2"], lat=["1"], lon_format="DD")
