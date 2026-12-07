"""Cases of the core that the reference data of parzer cannot hold."""

import math
import threading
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
        thread = threading.Thread(target=read_bad_value)
        thread.start()
        thread.join()
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert math.isnan(parzerpy.parse_lat("abc"))  # no warning, no error
    assert in_other_thread == [1]
    with pytest.warns(UserWarning, match="no digits"):  # quiet() has been reset
        parzerpy.parse_lat("abc")
