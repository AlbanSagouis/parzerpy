"""Longitude and latitude together: a port of parzer's `parse_lon_lat()`."""

from collections.abc import Iterator
from typing import overload

from parzerpy import _inputs, _latlong, _parse
from parzerpy._types import Format, Many, One


def _as_list(values: float | list[float]) -> list[float]:
    return [values] if isinstance(values, float) else values


@overload
def parse_lon_lat(  # type: ignore[overload-overlap] # a str is iterable too
    lon: One, lat: One, *, lon_format: Format = None, lat_format: Format = None
) -> dict[str, float]: ...
@overload
def parse_lon_lat(
    lon: One | Many,
    lat: One | Many,
    *,
    lon_format: Format = None,
    lat_format: Format = None,
) -> dict[str, list[float]]: ...
def parse_lon_lat(
    lon: object, lat: object, *, lon_format: Format = None, lat_format: Format = None
) -> dict[str, float] | dict[str, list[float]]:
    """Parse longitudes and latitudes to decimal degrees.

    Both inputs must have the same length. Each value is read on its own, so
    an invalid value does not change the other value of its pair.

    Parameters
    ----------
    lon : str, int, float, None or iterable of these
        Longitude(s).
    lat : str, int, float, None or iterable of these
        Latitude(s).
    lon_format, lat_format : str, list of str or None, optional
        The `format` of `parse_lon()` and of `parse_lat()`: patterns for packed
        digits such as ``"DDDMMSSH"``.

    Returns
    -------
    dict
        ``{"lon": ..., "lat": ...}``, longitude first. The values are ``float``
        for two single values and lists of ``float`` otherwise. A value that
        cannot be parsed is ``nan`` and gives a warning (``None`` and ``nan``
        in give ``nan`` without a warning). The dict stands for the R
        data.frame: ``pandas.DataFrame(result)`` makes one from the lists.

    Raises
    ------
    TypeError
        If a value is not text, a number or None.
    ValueError
        If `lon` and `lat` do not have the same length.

    Examples
    --------
    >>> parse_lon_lat(lon="-120.43", lat="49.12")
    {'lon': -120.43, 'lat': 49.12}
    >>> parse_lon_lat(lon=["45W30", 45], lat=["12", "N45 30"])
    {'lon': [-45.5, 45.0], 'lat': [12.0, 45.5]}
    >>> parse_lon_lat(
    ...     lon="0742030W", lat="4530N", lon_format="DDDMMSSH", lat_format="DDMMH"
    ... )
    {'lon': -74.34166666666667, 'lat': 45.5}
    """
    # a generator can be read once, and a format reads the values a second time
    if isinstance(lon, Iterator):
        lon = list(lon)
    if isinstance(lat, Iterator):
        lat = list(lat)
    lons, lats, is_one = _inputs._lint_inputs(lon=lon, lat=lat)
    if lon_format is None:
        out_lon = [_latlong.convert_lon(text) for text in lons]
    else:
        out_lon = _as_list(
            _parse._parse(
                lon,
                name="lon",
                convert=_latlong.convert_lon,
                format=lon_format,
                what="lon",
            )
        )
    if lat_format is None:
        out_lat = [_latlong.convert_lat(text) for text in lats]
    else:
        out_lat = _as_list(
            _parse._parse(
                lat,
                name="lat",
                convert=_latlong.convert_lat,
                format=lat_format,
                what="lat",
            )
        )
    if is_one:
        return {"lon": out_lon[0], "lat": out_lat[0]}
    return {"lon": out_lon, "lat": out_lat}
