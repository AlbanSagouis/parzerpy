"""parse_llstr (without format) gives what parzer 0.6.2 gave."""

import csv
import math
import pathlib
import warnings

import pytest

import parzerpy._llstr

_PATH = pathlib.Path(__file__).parent / "data" / "reference_llstr.csv"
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
    argnames="row",
    argvalues=_ROWS,
    ids=lambda r: f"{r['order']}-{r['input']!r}",
)
def test_matches_parzer(row):
    value, messages = _run(
        parzerpy._llstr.parse_llstr, llstr=row["input"], order=row["order"]
    )
    assert messages == row["warning"]
    assert _same(value["lat"], row["lat"])
    assert _same(value["lon"], row["lon"])


def test_documented_examples():
    parse = parzerpy._llstr.parse_llstr
    assert parse(llstr="N 04.1683, E 101.5823") == {"lat": 4.1683, "lon": 101.5823}
    assert parse(llstr="4.9196 -101.347") == {"lat": 4.9196, "lon": -101.347}
    assert parse(llstr="W101.347, N4.9196") == {"lat": 4.9196, "lon": -101.347}
    assert parse(llstr="101.347E, 4.9196") == {"lat": 4.9196, "lon": 101.347}
    res = parse(llstr="-101.347, 4.9196", order="lon_lat")
    assert res == {"lat": 4.9196, "lon": -101.347}


def test_one_string_gives_floats_and_an_iterable_gives_lists():
    parse = parzerpy._llstr.parse_llstr
    assert parse(llstr="1, 2") == {"lat": 1.0, "lon": 2.0}
    assert parse(llstr=["1, 2", "3, 4"]) == {"lat": [1.0, 3.0], "lon": [2.0, 4.0]}
    assert parse(llstr=iter(["1, 2"])) == {"lat": [1.0], "lon": [2.0]}
    assert parse(llstr=[]) == {"lat": [], "lon": []}
    assert list(parse(llstr="1, 2")) == ["lat", "lon"]


def test_none_empty_and_blank_give_nan_without_a_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        res = parzerpy._llstr.parse_llstr(llstr=[None, "", "   ", "1, 2"])
    assert math.isnan(res["lat"][0]) and math.isnan(res["lon"][2])
    assert res["lat"][3] == 1.0


def test_vector_warnings_come_in_parzer_order():
    res, messages = _run(
        parzerpy._llstr.parse_llstr,
        llstr=[
            "abc, def",
            "4545",
            "101.347, 4.9196",
            "N1, E2",
            "E45, E30",
            "45, 190",
            "45, 200",
        ],
    )
    assert res["lat"][3:] == pytest.approx([1, math.nan, 45, 45], nan_ok=True)
    assert res["lon"][3:] == pytest.approx([2, math.nan, 190, 200], nan_ok=True)
    assert all(math.isnan(v) for v in res["lat"][:3] + res["lon"][:3])
    # parzer: the latitudes of all rows, then the longitudes, then the row reasons
    assert messages == (
        "no digits detected, got: abc"
        " | not within -90/90 range, got: 101.347\n"
        "  check that you did not invert lon and lat"
        " | no digits detected, got: 'ef"
        " | could not split into latitude and longitude, got: 4545"
        " | latitude out of range but valid as a longitude, so longitude may come"
        ' first: try order = "lon_lat", got: 101.347, 4.9196'
        " | direction letters contradict each other, got: E45, E30"
    )


def test_swapped_values_give_nan_twice_and_the_other_order_reads_them():
    res, messages = _run(parzerpy._llstr.parse_llstr, llstr="101.347, 4.9196")
    assert math.isnan(res["lat"]) and math.isnan(res["lon"])
    assert messages.endswith('try order = "lon_lat", got: 101.347, 4.9196')
    res, messages = _run(
        parzerpy._llstr.parse_llstr, llstr="101.347, 4.9196", order="lon_lat"
    )
    assert (res, messages) == ({"lat": 4.9196, "lon": 101.347}, "")
    res, messages = _run(
        parzerpy._llstr.parse_llstr, llstr="4.9196, 101.347", order="lon_lat"
    )
    assert messages.endswith('try order = "lat_lon", got: 4.9196, 101.347')


def test_one_unreadable_part_keeps_the_other():
    res, messages = _run(parzerpy._llstr.parse_llstr, llstr="abc, -74.5")
    assert math.isnan(res["lat"]) and res["lon"] == -74.5
    assert messages == "no digits detected, got: abc"


def test_warning_shows_the_original_string_and_points_at_the_caller():
    with pytest.warns(UserWarning, match="could not split") as record:
        parzerpy._llstr.parse_llstr(llstr="45.74")
    assert str(record[0].message).endswith("got: 45.74")
    assert record[0].filename == __file__
    # the original text, not the scrubbed one
    with pytest.warns(UserWarning, match="got: E45°, E30"):
        parzerpy._llstr.parse_llstr(llstr="E45°, E30")


def test_a_dot_never_cuts_and_runs_of_spaces_count_as_one():
    parse = parzerpy._llstr.parse_llstr
    assert parse(llstr="45  74.5") == {"lat": 45.0, "lon": 74.5}
    assert parse(llstr="  45.5 ,   74.5  ") == {"lat": 45.5, "lon": 74.5}
    with pytest.warns(UserWarning, match="could not split"):
        parse(llstr="4574.5")


def test_cut_helper():
    cut = parzerpy._llstr._cut
    assert cut("40.5 , 74.5") == ("40.5 ", " 74.5")
    assert cut("40  74") == ("40", "74")
    assert cut("40.74") is None
    assert cut("40,5,74") is None
    assert cut("1 2 3") is None


def test_every_e_is_a_direction_letter():
    res = parzerpy._llstr.parse_llstr(llstr=["45E30.5, 10", "10, 45E30.5"])
    assert res == {"lat": [10.0, 10.0], "lon": [45 + 30.5 / 60] * 2}


def test_bad_inputs():
    parse = parzerpy._llstr.parse_llstr
    with pytest.raises(TypeError, match="llstr must contain str or None, got float"):
        parse(llstr=[1.5])
    with pytest.raises(TypeError, match="llstr must be a str or an iterable of str"):
        parse(llstr=12)
    with pytest.raises(TypeError, match="got bytes"):
        parse(llstr=b"1, 2")
    with pytest.raises(ValueError, match="order must be one of auto, lat_lon, lon_lat"):
        parse(llstr="1, 2", order="latlon")
    with pytest.raises(TypeError):
        parse("1, 2", "lon_lat")  # order is keyword-only
