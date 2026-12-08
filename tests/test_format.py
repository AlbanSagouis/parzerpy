"""The format argument gives what parzer 0.6.2 gave, and the helpers work alone."""

import csv
import math
import pathlib
import time
import warnings

import pytest

import parzerpy
from parzerpy import _format

_PATH = pathlib.Path(__file__).parent / "data" / "reference_format.csv"
with _PATH.open(newline="", encoding="utf-8") as _fh:
    _ROWS = list(csv.DictReader(_fh))
_SEP = "\x1f"
_ERROR = "ERROR: "


def _items(row: dict[str, str]) -> list:
    """The input of one CSV row as a Python list (None for a missing value)."""
    # R writes both character(0) and "" as an empty cell: only the value tells
    if row["value"] == "" and not row["warning"].startswith(_ERROR):
        return []
    tokens = row["input"].split(_SEP)
    if row["type"] == "numeric":
        return [None if t == "NA" else float(t) for t in tokens]
    return [None if t == "<NA>" else t for t in tokens]


def _formats(row: dict[str, str]) -> str | list[str | None]:
    formats = [None if t == "<NA>" else t for t in row["format"].split(_SEP)]
    return formats[0] if len(formats) == 1 and formats[0] is not None else formats


def _numbers(text: str) -> list[float]:
    return [math.nan if t == "NA" else float(t) for t in text.split(_SEP)]


def _call(row: dict[str, str], items: list, *, format) -> tuple[dict, str]:
    """Run the function of one row; give the result and the warnings joined."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if row["fn"] == "parse_llstr":
            out = _format.parse_llstr_with_format(
                items, format=format, order=row["order"]
            )
        else:
            parse = getattr(parzerpy, row["fn"])
            out = {"value": parse(items, format=format)}
    return out, " | ".join(str(w.message) for w in caught)


def _assert_same(actual: list[float], expected: list[float]) -> None:
    assert len(actual) == len(expected)
    for a, e in zip(actual, expected, strict=True):
        if math.isnan(e):
            assert math.isnan(a)
        else:
            assert math.isclose(a, e, rel_tol=1e-12)


@pytest.mark.parametrize(
    argnames="row",
    argvalues=_ROWS,
    ids=lambda r: f"{r['fn']}-{r['input']!r}-{r['format']!r}-{r['order']}",
)
def test_matches_parzer(row):
    items = _items(row)
    format = _formats(row)
    if row["warning"].startswith(_ERROR):
        # the messages of parzer and parzerpy are the same, for errors about patterns
        with pytest.raises(ValueError, match="format") as error:
            _call(row, items, format=format)
        assert str(error.value) == row["warning"].removeprefix(_ERROR)
        return
    out, messages = _call(row, items, format=format)
    assert messages == row["warning"]
    if row["fn"] == "parse_llstr":
        _assert_same(out["lat"], _numbers(row["value"]) if items else [])
        _assert_same(out["lon"], _numbers(row["value_lon"]) if items else [])
    else:
        _assert_same(out["value"], _numbers(row["value"]))
        if len(items) == 1:
            # one value in, one float out, and the same warning
            one, one_messages = _call_one(row, items[0], format=format)
            assert one_messages == row["warning"]
            _assert_same([one], _numbers(row["value"]))


def _call_one(row: dict[str, str], item, *, format) -> tuple[float, str]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        value = getattr(parzerpy, row["fn"])(item, format=format)
    assert isinstance(value, float)
    return value, " | ".join(str(w.message) for w in caught)


# direct assertions -----------------------------------------------------------


def test_reference_covers_the_three_functions():
    assert {r["fn"] for r in _ROWS} == {"parse_lat", "parse_lon", "parse_llstr"}
    assert sum(r["warning"].startswith(_ERROR) for r in _ROWS) > 40


def test_values_of_the_icao_and_nmea_examples():
    assert parzerpy.parse_lat("512839N", format="DDMMSSH") == pytest.approx(51.4775)
    assert parzerpy.parse_lat("4556.98735", format="DDMM.mmmmm") == pytest.approx(
        45 + 56.98735 / 60
    )
    assert parzerpy.parse_lon("0002741W", format="DDDMMSSH") == pytest.approx(
        -(27 / 60 + 41 / 3600)
    )
    assert parzerpy.parse_lon("1452741E", format="DDDMMSSH") == pytest.approx(
        145 + 27 / 60 + 41 / 3600
    )
    # E hemisphere (the fix of parzer 0.6.2): the letter E gives a positive value
    assert parzerpy.parse_lon("045e", format="DDDH") == 45.0
    assert parzerpy.parse_lon("3600000E", format="DDDMMSSH") == 360.0
    with pytest.warns(UserWarning, match="minus sign and direction letter disagree"):
        assert math.isnan(parzerpy.parse_lon("-045E", format="DDDH"))


def test_a_value_in_gives_a_float_and_an_iterable_gives_a_list():
    assert parzerpy.parse_lat("4530", format="DDMM") == 45.5
    assert parzerpy.parse_lat(4530, format="DDMM") == 45.5
    assert parzerpy.parse_lat(["4530"], format="DDMM") == [45.5]
    assert parzerpy.parse_lat(("4530", None, 4530.0), format="DDMM")[::2] == [
        45.5,
        45.5,
    ]
    assert parzerpy.parse_lat((x for x in ["4530", "4531"]), format="DDMM") == [
        45.5,
        pytest.approx(45 + 31 / 60),
    ]
    assert parzerpy.parse_lat([], format="DDMM") == []


def test_format_none_is_the_default_path():
    assert parzerpy.parse_lat("45.5", format=None) == 45.5
    assert parzerpy.parse_lat("45.5") == parzerpy.parse_lat("45.5", format=None)
    with pytest.warns(UserWarning, match="may be packed together"):
        assert math.isnan(parzerpy.parse_lat("2343 56N"))


def test_format_is_keyword_only():
    with pytest.raises(TypeError, match="positional"):
        parzerpy.parse_lat("4530", "DDMM")


def test_missing_values_give_nan_without_a_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = parzerpy.parse_lat([None, "", "   ", float("nan"), "4530"], format="DDMM")
    assert [math.isnan(v) for v in out] == [True, True, True, True, False]


def test_one_warning_points_at_the_caller():
    with pytest.warns(UserWarning, match="NA for 2 value") as caught:
        parzerpy.parse_lat(["453", "x", "4530"], format="DDMM")
    assert len(caught) == 1
    assert caught[0].filename == __file__


def test_a_long_list_is_cut_after_10():
    with pytest.warns(UserWarning) as caught:
        parzerpy.parse_lat([str(i) for i in range(1, 13)], format="DDMM")
    message = str(caught[0].message)
    assert '"10": does not match format' in message
    assert '"11"' not in message
    assert message.endswith("... and 2 more")


def test_the_warning_escapes_the_value_as_r_does():
    with pytest.warns(UserWarning) as caught:
        parzerpy.parse_lat(['a"b', "a\\b", "a\rb", "x\ny"], format="DD")
    lines = str(caught[0].message).split("\n")
    assert lines[1] == '  "a\\"b": does not match format'
    assert lines[2] == '  "a\\\\b": does not match format'
    assert lines[3] == '  "a\\rb": does not match format'
    assert lines[4] == '  "x\\ny": does not match format'


def test_white_space_in_a_format_is_ascii_only_as_in_r():
    # a no-break space is not white space for parzer, so "DD MM" does not match it
    with pytest.warns(UserWarning, match="does not match format"):
        parzerpy.parse_lat("45 30", format="DD MM")
    assert parzerpy.parse_lat("45\v30", format="DD MM") == 45.5


# errors about the argument ---------------------------------------------------


def test_format_of_the_wrong_type_is_a_type_error():
    with pytest.raises(
        TypeError, match="format must be a str or a list of str, got int"
    ):
        parzerpy.parse_lat("4530", format=5)
    with pytest.raises(TypeError, match="got bytes"):
        parzerpy.parse_lat("4530", format=b"DDMM")
    with pytest.raises(TypeError, match="got an item of type int"):
        parzerpy.parse_lat("4530", format=["DDMM", 5])


def test_format_without_a_string_is_a_value_error():
    with pytest.raises(
        ValueError, match="format must be one or more strings, without NA"
    ):
        parzerpy.parse_lat("4530", format=[])
    with pytest.raises(ValueError, match="without NA"):
        parzerpy.parse_lon("4530", format=["DDMM", None])


def test_every_format_is_checked_before_any_parsing():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with pytest.raises(ValueError, match='invalid format "MMDD"'):
            parzerpy.parse_lat("4530", format=["DDMM", "MMDD"])
    assert caught == []


def test_input_of_the_wrong_type_is_still_a_type_error_with_a_format():
    with pytest.raises(TypeError, match="lat must contain"):
        parzerpy.parse_lat([True], format="DD")
    with pytest.raises(TypeError, match="lon must be a str"):
        parzerpy.parse_lon(b"45", format="DD")
    with pytest.raises(TypeError, match="lon must be a str"):
        parzerpy.parse_lon(object(), format="DD")


# the helpers -----------------------------------------------------------------


def test_compile_format_gives_an_unanchored_regex_and_its_fields():
    f = _format.compile_format("HDDMM.mm")
    assert f["groups"] == ("H", "sign", "D", "M", "dec")
    assert f["dec_unit"] == "M"
    assert not f["regex"].startswith("^")
    fields = dict(zip(f["groups"], ("S", "", "45", "30", "5"), strict=True))
    assert _format.fields_to_degrees(fields, dec_unit="M", what="lat") == (
        pytest.approx(-(45 + 30.5 / 60)),
        None,
    )


def test_compile_format_is_cached():
    assert _format.compile_format("DDMMSSH") is _format.compile_format("DDMMSSH")
    assert _format.compile_pair_format("DD DDD") is _format.compile_pair_format(
        "DD DDD"
    )


def test_format_tokens():
    assert _format.format_tokens("DD°MM'SS\"H") == [
        "DD",
        "°",
        "MM",
        "'",
        "SS",
        '"',
        "H",
    ]
    assert _format.format_tokens("") == []
    # a newline is not a token, as in R (where "." does not match it)
    assert _format.format_tokens("DD\n") == ["DD"]


def test_fields_to_degrees_reasons():
    def fields(**kw):
        return {"sign": "", "D": "45", **kw}

    def run(f, what="lat"):
        return _format.fields_to_degrees(f, dec_unit="", what=what)

    assert run(fields(H="N")) == (45.0, None)
    assert run(fields(H="s")) == (-45.0, None)
    assert run(fields(sign="-", H="N"))[1] == "minus sign and direction letter disagree"
    assert run(fields(sign="-", H="S")) == (-45.0, None)
    assert run(fields(sign="+", H="S")) == (-45.0, None)
    assert run(fields(H="E"))[1] == "direction letter must be N or S"
    assert run(fields(H="N"), what="lon")[1] == "direction letter must be E or W"
    assert run(fields(M="60"))[1] == "minutes or seconds not within 0/60 range"
    assert run(fields(D="91"))[1] == "not within -90/90 range"
    assert run(fields(D="361"), what="lon")[1] == "not within -180/360 range"
    assert run(fields(D="360"), what="lon") == (360.0, None)


def test_pair_format_is_cut_at_the_start_of_the_second_d_block():
    def halves(f):
        return [" ".join(h["groups"]) for h in _format.compile_pair_format(f)["halves"]]

    assert halves("DDMMSSH DDDMMSSH") == ["sign D M S H", "sign D M S H"]
    assert halves("DD.d DDD.d") == ["sign D dec", "sign D dec"]
    # an H between the coordinates: with the first one, unless it has an H
    assert halves("DDMMSSHDDDMMSSH") == ["sign D M S H", "sign D M S H"]
    assert halves("HD.dHDDD.d") == ["H sign D dec", "H sign D dec"]
    assert halves("DDH HDDD") == ["sign D H", "H sign D"]
    assert halves("HDD HDDD") == ["H sign D", "H sign D"]
    assert halves("HDDH DDD") == ["H sign D", "H sign D"]
    assert halves("DDHDDD") == ["sign D H", "sign D"]
    f = _format.compile_pair_format("HD.dHDDD.d")
    assert f["groups"] == ("H", "sign", "D", "dec", "H", "sign", "D", "dec")
    assert not f["regex"].startswith("^")


def test_pick_order_and_swap_why():
    assert _format.pick_order(
        ns1=True, ew1=False, ns2=False, ew2=True, order="auto"
    ) == (
        True,
        None,
        False,
    )
    assert _format.pick_order(
        ns1=False, ew1=False, ns2=False, ew2=False, order="auto"
    ) == (
        True,
        None,
        True,
    )
    lat_first, why, _ = _format.pick_order(
        ns1=True, ew1=False, ns2=True, ew2=False, order="auto"
    )
    assert why == "direction letters contradict each other"
    assert _format.swap_why(lat_first=True).endswith('try order = "lon_lat"')
    assert _format.swap_why(lat_first=False).endswith('try order = "lat_lon"')


# parse_llstr_with_format ------------------------------------------------------


def test_parse_llstr_with_format_gives_a_dict_of_lists():
    out = _format.parse_llstr_with_format(
        ["512839N 0002741W", None, ""], format="DDMMSSH DDDMMSSH"
    )
    assert list(out) == ["lat", "lon"]
    assert out["lat"][0] == pytest.approx(51 + 28 / 60 + 39 / 3600)
    assert out["lon"][0] == pytest.approx(-(27 / 60 + 41 / 3600))
    assert all(math.isnan(v) for v in out["lat"][1:] + out["lon"][1:])
    assert _format.parse_llstr_with_format([], format="DD DDD") == {
        "lat": [],
        "lon": [],
    }


def test_parse_llstr_with_format_warns_once_for_all_the_strings():
    strings = [
        "512839N 0002741W",
        "51 28 39N 000 27 41W",
        "517539N 0002741W",
        "512839N 1900000W",
        "917539N 1900000W",
        "512839N 0002741N",
        None,
        "",
        "  ",
    ]
    with pytest.warns(UserWarning) as caught:
        _format.parse_llstr_with_format(strings, format="DDMMSSH DDDMMSSH")
    assert len(caught) == 1
    header = "NA for 5 value(s) that could not be read with `format`:\n"
    assert str(caught[0].message) == header + "\n".join(
        [
            '  "51 28 39N 000 27 41W": does not match format',
            '  "517539N 0002741W": latitude: minutes or seconds not within 0/60 range',
            '  "512839N 1900000W": longitude: not within -180/360 range',
            '  "917539N 1900000W": latitude: minutes or seconds not within 0/60 range;'
            " longitude: not within -180/360 range",
            '  "512839N 0002741N": direction letters contradict each other',
        ]
    )


def test_parse_llstr_with_format_order_and_errors():
    with pytest.raises(ValueError, match='order must be "auto"'):
        _format.parse_llstr_with_format(["45 074"], format="DD DDD", order="x")
    with pytest.raises(
        TypeError, match="format must be a str or a list of str, got int"
    ):
        _format.parse_llstr_with_format(["45 074"], format=5)
    with pytest.raises(ValueError, match="needs exactly two D blocks"):
        _format.parse_llstr_with_format(["512839N"], format="DDMMSSH")
    with pytest.raises(ValueError, match="without NA"):
        _format.parse_llstr_with_format(["45 074"], format=[])


def test_unprintable_characters_above_ffff_are_escaped_like_r():
    backslash = chr(92)
    # R writes backslash, U, then six hex digits between braces
    assert _format._encode_string(chr(0x1FFFF)) == f'"{backslash}U{{01ffff}}"'
    assert _format._encode_string(chr(0x10FFFF)) == f'"{backslash}U{{10ffff}}"'
    assert _format._encode_string(chr(0xAD)) == '"' + chr(0xAD) + '"'  # printable


def test_formats_without_an_order_are_rejected():
    # with a set, the result would depend on the hash seed of the process
    with pytest.raises(TypeError, match="format must be a str or a list of str"):
        parzerpy.parse_lon("1230", format={"DDMM", "DDDM"})
    with pytest.raises(TypeError, match="format must be a str or a list of str"):
        parzerpy.parse_lon("1230", format={"DDMM": 1})
    assert parzerpy.parse_lon("1230", format=("DDMM", "DDDM")) == 12.5


def test_spaces_in_a_row_are_one_group_of_whitespace():
    regex = _format.compile_format("DD    MM")["regex"]
    assert regex.count("{4,}") == 1
    assert parzerpy.parse_lat("45    30", format="DD    MM") == 45.5
    assert parzerpy.parse_lat("45        30", format="DD    MM") == 45.5
    with pytest.warns(UserWarning, match="does not match format"):
        assert math.isnan(parzerpy.parse_lat("45   30", format="DD    MM"))
    # many spaces next to each other used to take seconds when the text did not match
    start = time.perf_counter()
    with pytest.warns(UserWarning, match="does not match format"):
        parzerpy.parse_lat("45" + " " * 300 + "x", format="DD    MM")
    assert time.perf_counter() - start < 1.0
