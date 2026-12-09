"""What a type checker must infer for the public functions (checked by mypy in CI).

The function is never called: mypy reads it, pytest only imports it.
"""

from typing import assert_type

import parzerpy


def check_return_types() -> None:
    # one value gives one result
    assert_type(parzerpy.parse_lat("45 30 N"), float)
    assert_type(parzerpy.parse_lon(-73.5), float)
    assert_type(parzerpy.parse_lat(None), float)
    # an iterable gives a list (a str is one value, not an iterable of letters)
    assert_type(parzerpy.parse_lat(["45 30 N", 12]), list[float])
    assert_type(parzerpy.parse_lon(iter(["1", "2"])), list[float])
    assert_type(parzerpy.parse_lat("5130N", format="DDMMH"), float)
    assert_type(parzerpy.parse_lat(["5130N"], format=["DDMMH"]), list[float])

    assert_type(parzerpy.parse_llstr("45.5, 74.5"), dict[str, float])
    assert_type(
        parzerpy.parse_llstr(["45.5 74.5"], order="lat_lon"), dict[str, list[float]]
    )

    assert_type(parzerpy.parse_lon_lat(lon="-120.4", lat="49.1"), dict[str, float])
    assert_type(
        parzerpy.parse_lon_lat(lon=["-120.4"], lat=["49.1"]), dict[str, list[float]]
    )
    assert_type(
        parzerpy.parse_lon_lat(lon="-120.4", lat=["49.1"]), dict[str, list[float]]
    )

    assert_type(parzerpy.parse_hemisphere(lon=1, lat=2), str)
    assert_type(parzerpy.parse_hemisphere(lon=[1], lat=[2]), list[str])

    assert_type(parzerpy.parse_parts_lat("45.5"), dict[str, float])
    assert_type(parzerpy.parse_parts_lon(["1.5"]), dict[str, list[float]])

    # not overloaded: lon or lat is given by name, so the result is either
    assert_type(parzerpy.pz_degree("45.5"), float | list[float])
