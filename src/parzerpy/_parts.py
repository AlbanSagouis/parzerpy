"""Degrees, minutes and seconds: a port of parzer's `pz_parse_parts.cpp`."""

import math
from collections.abc import Callable
from typing import overload

from parzerpy import _latlong, _parse
from parzerpy._types import Many, One

_KEYS = ("degree", "minute", "second")
# seconds; absorbs floating-point error
_EPSILON = 1e-9


def _split_dms(x: float) -> tuple[float, float, float]:
    """Cut decimal degrees into degrees, minutes and seconds.

    The sign goes on the first non-zero field, so -0.5 is 0 degrees, -30
    minutes and 0 seconds. A missing value (`nan`) gives `nan` three times.
    """
    if math.isnan(x):
        return math.nan, math.nan, math.nan
    x_abs = abs(x)
    d = int(x_abs)
    m = int((x_abs - d) * 60.0)
    s = ((x_abs - d) - (m / 60.0)) * 3600.0
    if s < _EPSILON:
        s = 0.0
    elif s > 60.0 - _EPSILON:
        # truncation left almost a full minute in the seconds: carry it
        s = 0.0
        m += 1
    if m == 60:
        m = 0
        d += 1
    if x < 0.0:
        if d != 0:
            d = -d
        elif m != 0:
            m = -m
        else:
            s = -s
    return d, m, s


def _parts(
    x: object, *, name: str, convert: Callable[[str], float]
) -> dict[str, float] | dict[str, list[float]]:
    parts = _parse._parse(x, name=name, convert=lambda text: _split_dms(convert(text)))
    if isinstance(parts, tuple):
        return dict(zip(_KEYS, parts, strict=True))
    return {key: [part[i] for part in parts] for i, key in enumerate(_KEYS)}


@overload
def parse_parts_lat(lat: One) -> dict[str, float]: ...  # type: ignore[overload-overlap] # a str is iterable too
@overload
def parse_parts_lat(lat: Many) -> dict[str, list[float]]: ...
def parse_parts_lat(lat: object) -> dict[str, float] | dict[str, list[float]]:
    """Parse latitudes into degrees, minutes and seconds.

    Parameters
    ----------
    lat : str, int, float, None or iterable of these
        Latitude(s), as in `parse_lat()`.

    Returns
    -------
    dict
        ``{"degree": ..., "minute": ..., "second": ...}``: ``int``, ``int`` and
        ``float`` for one value, lists of them for an iterable. The dict stands
        for the R data.frame: ``pandas.DataFrame(result)`` makes one from the
        lists. The sign is carried by the first non-zero part: -45.5 gives
        degree -45, minute 30, but -0.5 gives degree 0, minute -30. Minutes and
        seconds are always below 60 in absolute value. A value that cannot be
        parsed gives ``nan`` in all three parts, with a warning (``None`` and
        ``nan`` in give ``nan`` without a warning). Python has no missing
        integer, so degree and minute are ``nan`` there, where R has ``NA``.

    Raises
    ------
    TypeError
        If `lat` or one of its items is not text, a number or None.

    Examples
    --------
    >>> result = parse_parts_lat("45N54.2356")
    >>> result["degree"], result["minute"], round(result["second"], ndigits=2)
    (45, 54, 14.14)
    >>> parse_parts_lat(["-0.5", "40.5"])
    {'degree': [0, 40], 'minute': [-30, 30], 'second': [0.0, 0.0]}
    """
    return _parts(lat, name="lat", convert=_latlong.convert_lat)


@overload
def parse_parts_lon(lon: One) -> dict[str, float]: ...  # type: ignore[overload-overlap] # a str is iterable too
@overload
def parse_parts_lon(lon: Many) -> dict[str, list[float]]: ...
def parse_parts_lon(lon: object) -> dict[str, float] | dict[str, list[float]]:
    """Parse longitudes into degrees, minutes and seconds.

    Same as `parse_parts_lat()`, with the rules of `parse_lon()`.

    Parameters
    ----------
    lon : str, int, float, None or iterable of these
        Longitude(s), as in `parse_lon()`.

    Returns
    -------
    dict
        ``{"degree": ..., "minute": ..., "second": ...}``, see
        `parse_parts_lat()`.

    Raises
    ------
    TypeError
        If `lon` or one of its items is not text, a number or None.

    Examples
    --------
    >>> result = parse_parts_lon("45W54.2356")
    >>> result["degree"], result["minute"], round(result["second"], ndigits=2)
    (-45, 54, 14.14)
    """
    return _parts(lon, name="lon", convert=_latlong.convert_lon)


def _pz(lon: object, lat: object, *, key: str) -> float | list[float]:
    # None is "not given" here, as NULL is in R: give nan for a missing value
    if (lon is None) == (lat is None):
        raise ValueError("give exactly one of lon or lat")
    if lat is None:
        return _parts(lon, name="lon", convert=_latlong.convert_lon)[key]
    return _parts(lat, name="lat", convert=_latlong.convert_lat)[key]


def pz_degree(lon: object = None, *, lat: object = None) -> float | list[float]:
    """Get the degrees of longitude or latitude values.

    Give exactly one of `lon` and `lat`. `None` means "not given": use
    ``math.nan`` for a missing value.

    Parameters
    ----------
    lon : str, int, float or iterable of these, optional
        Longitude(s).
    lat : str, int, float or iterable of these, optional
        Latitude(s).

    Returns
    -------
    int or list of int
        The ``"degree"`` part of `parse_parts_lon()` or `parse_parts_lat()`. A
        value that cannot be parsed gives ``nan``.

    Raises
    ------
    ValueError
        If both or none of `lon` and `lat` are given.
    TypeError
        If a value is not text or a number.

    Examples
    --------
    >>> pz_degree(lat=-45.23323)
    -45
    >>> pz_degree(lon=178.23423)
    178
    """
    return _pz(lon, lat, key="degree")


def pz_minute(lon: object = None, *, lat: object = None) -> float | list[float]:
    """Get the minutes of longitude or latitude values.

    Same arguments as `pz_degree()`.

    Parameters
    ----------
    lon : str, int, float or iterable of these, optional
        Longitude(s).
    lat : str, int, float or iterable of these, optional
        Latitude(s).

    Returns
    -------
    int or list of int
        The ``"minute"`` part of `parse_parts_lon()` or `parse_parts_lat()`. A
        value that cannot be parsed gives ``nan``.

    Raises
    ------
    ValueError
        If both or none of `lon` and `lat` are given.
    TypeError
        If a value is not text or a number.

    Examples
    --------
    >>> pz_minute(lat=45.23323)
    13
    """
    return _pz(lon, lat, key="minute")


def pz_second(lon: object = None, *, lat: object = None) -> float | list[float]:
    """Get the seconds of longitude or latitude values.

    Same arguments as `pz_degree()`.

    Parameters
    ----------
    lon : str, int, float or iterable of these, optional
        Longitude(s).
    lat : str, int, float or iterable of these, optional
        Latitude(s).

    Returns
    -------
    float or list of float
        The ``"second"`` part of `parse_parts_lon()` or `parse_parts_lat()`.

    Raises
    ------
    ValueError
        If both or none of `lon` and `lat` are given.
    TypeError
        If a value is not text or a number.

    Examples
    --------
    >>> round(pz_second(lat=45.23323), ndigits=2)
    59.63
    """
    return _pz(lon, lat, key="second")
