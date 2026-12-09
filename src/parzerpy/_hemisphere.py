"""Hemisphere of a pair of coordinates: a port of parzer's `pz_hemisphere.cpp`."""

import math
from typing import overload

from parzerpy import _inputs, _latlong
from parzerpy._types import Many, One


@overload
def parse_hemisphere(lon: One, lat: One) -> str: ...  # type: ignore[overload-overlap] # a str is iterable too
@overload
def parse_hemisphere(lon: One | Many, lat: One | Many) -> list[str]: ...
def parse_hemisphere(lon: object, lat: object) -> str | list[str]:
    """Get the hemisphere (NE, NW, SE or SW) of longitude and latitude values.

    Experimental in parzer. Both inputs must have the same length.

    Parameters
    ----------
    lon : str, int, float, None or iterable of these
        Longitude(s).
    lat : str, int, float, None or iterable of these
        Latitude(s).

    Returns
    -------
    str or list of str
        One ``str`` for two single values, a ``list`` otherwise. Each is one
        of ``"NE"``, ``"NW"``, ``"SE"``, ``"SW"``. If one of the two
        values cannot be parsed you get a one-letter string (``"N"``, ``"S"``,
        ``"E"``, ``"W"``). If both cannot be parsed you get ``""``. Invalid
        values give a warning; ``None`` and ``nan`` give none. A longitude
        above 180 (valid up to 360) gives a warning too. Zero with a minus sign
        or a W/S letter counts as negative, as in parzer.

    Raises
    ------
    TypeError
        If a value is not text, a number or None.
    ValueError
        If `lon` and `lat` do not have the same length.

    Examples
    --------
    >>> parse_hemisphere(lon="74.123E", lat="45N54.2356")
    'NE'
    >>> parse_hemisphere(lon=-120, lat=-40.4183318)
    'SW'
    >>> parse_hemisphere(lon=[120, -120], lat=[-40.4183318, 40.4183318])
    ['SE', 'NW']
    """
    lons, lats, is_one = _inputs._lint_inputs(lon=lon, lat=lat)
    out = []
    for lon_text, lat_text in zip(lons, lats, strict=True):
        lon_dir = lat_dir = ""
        lon_value = _latlong.convert_lon(lon_text)
        if not math.isnan(lon_value):
            lon_dir = "W" if math.copysign(1.0, lon_value) < 0 else "E"
            if lon_value > 180:
                # same text as parzer, which writes the number with C++ std::to_string
                _latlong._warn(
                    f"longitude value within 180/360 range, got: {lon_value:f}"
                )
        lat_value = _latlong.convert_lat(lat_text)
        if not math.isnan(lat_value):
            lat_dir = "S" if math.copysign(1.0, lat_value) < 0 else "N"
        out.append(lat_dir + lon_dir)
    return out[0] if is_one else out
