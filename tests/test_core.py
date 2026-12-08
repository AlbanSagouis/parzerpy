"""Cases of the core that the reference data of parzer cannot hold."""

import contextvars
import decimal
import fractions
import importlib
import math
import os
import sys
import threading
import types
import warnings

import pytest

import parzerpy
from parzerpy import _latlong


def test_number_too_big_for_a_double_is_invalid():
    # C++ std::stod throws here, Python float() returns inf
    with pytest.warns(UserWarning, match="invalid number, got: 9{400}"):
        assert math.isnan(parzerpy.parse_lon("9" * 400))


def test_missing_values_give_nan_without_a_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert all(math.isnan(v) for v in parzerpy.parse_lat([None, math.nan, ""]))


def test_types_are_checked():
    with pytest.raises(TypeError, match="lat must contain"):
        parzerpy.parse_lat([True])
    with pytest.raises(TypeError, match="lon must be a str"):
        parzerpy.parse_lon(b"45")


def test_quiet_hides_warnings_in_its_own_thread_only():
    in_other_thread = []

    def read_bad_value():
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            parzerpy.parse_lat("abc")
        in_other_thread.append(len(caught))

    with _latlong.quiet():
        # a new Context is what a thread gets by default (not on free-threaded builds,
        # nor with -X thread_inherit_context=1, where it would copy the quiet flag)
        thread = threading.Thread(
            target=lambda: contextvars.Context().run(read_bad_value)
        )
        thread.start()
        thread.join()
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert math.isnan(parzerpy.parse_lat("abc"))  # no warning, no error
    assert in_other_thread == [1]
    with pytest.warns(UserWarning, match="no digits"):  # quiet() has been reset
        parzerpy.parse_lat("abc")


def test_minus_zero_is_written_as_zero_like_r():
    # R's as.character(-0) is "0": a minus sign here would make the hemisphere S/W
    assert parzerpy.parse_hemisphere(lon=-0.0, lat=-0.0) == "NE"
    assert parzerpy.parse_hemisphere(lon=round(-0.001, 2), lat=round(-0.001, 2)) == "NE"
    assert math.copysign(1.0, parzerpy.parse_lat(-0.0)) == 1.0
    assert math.copysign(1.0, parzerpy.parse_lat(-0.0, format="D")) == 1.0
    # a minus sign that is written stays
    assert parzerpy.parse_hemisphere(lon="-0", lat="-0") == "SW"


def test_infinity_is_not_a_number_to_read():
    for value in [math.inf, -math.inf]:
        with pytest.warns(UserWarning, match="no digits detected, got: -?inf$"):
            assert math.isnan(parzerpy.parse_lat(value))
        with pytest.warns(UserWarning, match='"-?Inf": does not match format'):
            assert math.isnan(parzerpy.parse_lat(value, format="DD"))


def test_large_numbers_are_written_in_full():
    with pytest.warns(UserWarning, match="got: 100000000000000000000\n"):
        assert math.isnan(parzerpy.parse_lat(1e20))
    with pytest.warns(UserWarning, match="got: 1000000000000000\n"):
        assert math.isnan(parzerpy.parse_lat(1e15))


def test_numbers_beyond_what_text_or_float_can_hold_give_nan_and_a_warning():
    for value in [10**5000, -(10**5000), fractions.Fraction(10**400)]:
        with pytest.warns(UserWarning, match="no digits detected|not within"):
            assert math.isnan(parzerpy.parse_lat(value))


def test_decimal_is_a_number():
    assert parzerpy.parse_lat(decimal.Decimal("45.5")) == 45.5
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert math.isnan(parzerpy.parse_lat(decimal.Decimal("NaN")))


def test_pandas_missing_values_are_missing(monkeypatch):
    # pandas is not a dependency: a stand-in module with the two sentinels
    na, nat = object(), object()
    monkeypatch.setitem(sys.modules, "pandas", types.SimpleNamespace(NA=na, NaT=nat))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert parzerpy.parse_lat([na, "45", nat]) == pytest.approx(
            [math.nan, 45.0, math.nan], nan_ok=True
        )
        assert parzerpy.parse_lon_lat(lon=[na], lat=["45"])["lon"] == pytest.approx(
            [math.nan], nan_ok=True
        )
    with pytest.raises(TypeError, match="got object"):  # other objects still fail
        parzerpy.parse_lat([object()])


class _Array0d:
    ndim = 0

    def __iter__(self):
        return iter([1])


class _Table:
    ndim = 2

    def __iter__(self):
        return iter(["a", "b"])  # the column labels of a DataFrame


@pytest.mark.parametrize(
    argnames="value",
    argvalues=[
        {"45", "46"},
        frozenset({"45"}),
        {"45": 1},
        memoryview(b"45"),
        _Array0d(),
        _Table(),
    ],
    ids=["set", "frozenset", "dict", "memoryview", "0-d array", "2-d table"],
)
def test_inputs_without_an_order_or_with_other_axes_are_rejected(value):
    with pytest.raises(TypeError, match="ordered iterable"):
        parzerpy.parse_lat(value)


def test_warning_is_cut_at_1000_characters_like_parzer():
    with pytest.warns(parzerpy.ParzerpyWarning) as record:
        parzerpy.parse_lat("a" * 990)
    message = str(record[0].message)
    assert len(message) == 1000 + len(" [... truncated]")
    assert message.endswith("aaa [... truncated]")
    with pytest.warns(parzerpy.ParzerpyWarning) as record:
        parzerpy.parse_lat("a" * 960)  # 985 characters in all: not cut
    assert "truncated" not in str(record[0].message)


def test_warnings_have_their_own_category():
    assert issubclass(parzerpy.ParzerpyWarning, UserWarning)
    assert parzerpy.ParzerpyWarning.__module__ == "parzerpy"
    with warnings.catch_warnings():
        warnings.simplefilter("error", category=parzerpy.ParzerpyWarning)
        with pytest.raises(parzerpy.ParzerpyWarning, match="no digits"):
            parzerpy.parse_lat("abc")


def test_package_dir_ends_with_a_separator():
    # without it a caller in a folder like "parzerpy_tools/" would be skipped too
    assert _latlong._PACKAGE_DIR[0].endswith(os.sep)


def test_version_is_a_text():
    assert isinstance(parzerpy.__version__, str)
    assert parzerpy.__version__


def test_version_falls_back_when_the_package_was_never_built(monkeypatch):
    # a copy of the source has no _version.py: importing must still work
    real = parzerpy.__version__
    monkeypatch.setitem(sys.modules, "parzerpy._version", None)
    try:
        importlib.reload(parzerpy)
        assert parzerpy.__version__ == "0+unknown"
    finally:
        monkeypatch.undo()
        importlib.reload(parzerpy)
    assert parzerpy.__version__ == real
