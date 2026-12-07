"""Public functions: parse latitudes and longitudes written as text or numbers."""

import decimal
import math
import numbers
from collections.abc import Callable, Iterable

from parzerpy import _latlong


def _as_text(value: object, *, name: str) -> str:
    """Text of one value, as parzer's `num_to_chr()`; missing values become ""."""
    if isinstance(value, str):
        return value
    if value is None:
        return ""
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise TypeError(
            f"{name} must contain str, int, float or None, got {type(value).__name__}"
        )
    if isinstance(value, numbers.Integral):
        return str(int(value))
    value = float(value)
    if math.isnan(value):
        return ""
    text = f"{value:.15g}"
    # the parser reads "1e-05" wrongly, so write small and large numbers in full
    return format(decimal.Decimal(text), "f") if "e" in text else text


def _parse(
    x: object, *, name: str, convert: Callable[[str], float]
) -> float | list[float]:
    if isinstance(x, str | numbers.Real) or x is None:
        return convert(_latlong.scrub(_as_text(x, name=name)))
    if isinstance(x, bytes | bytearray) or not isinstance(x, Iterable):
        raise TypeError(
            f"{name} must be a str, a number or an iterable of them, "
            f"got {type(x).__name__}"
        )
    return [convert(_latlong.scrub(_as_text(v, name=name))) for v in x]


def parse_lat(lat: object) -> float | list[float]:
    r"""Parse latitudes to decimal degrees.

    Parameters
    ----------
    lat : str, int, float, None or iterable of these
        Latitude(s), such as ``"40d 25' 6\" N"`` or ``45.5``.

    Returns
    -------
    float or list of float
        One ``float`` for one value, a ``list`` for an iterable. A value that
        cannot be parsed is ``nan`` and gives a warning (``None`` and ``nan``
        in give ``nan`` without a warning).

    Raises
    ------
    TypeError
        If `lat` or one of its items is not text, a number or None.

    Examples
    --------
    >>> round(parse_lat("N 39 21.440"), ndigits=5)
    39.35733
    >>> round(parse_lat("S 56 1.389"), ndigits=5)
    -56.02315
    """
    return _parse(lat, name="lat", convert=_latlong.convert_lat)


def parse_lon(lon: object) -> float | list[float]:
    r"""Parse longitudes to decimal degrees.

    Parameters
    ----------
    lon : str, int, float, None or iterable of these
        Longitude(s), such as ``"40d 25' 6\" E"`` or ``-73.5``.

    Returns
    -------
    float or list of float
        One ``float`` for one value, a ``list`` for an iterable. A value that
        cannot be parsed is ``nan`` and gives a warning (``None`` and ``nan``
        in give ``nan`` without a warning).

    Raises
    ------
    TypeError
        If `lon` or one of its items is not text, a number or None.

    Examples
    --------
    >>> round(parse_lon("E 39 21.440"), ndigits=5)
    39.35733
    >>> parse_lon("74E54")
    74.9
    """
    return _parse(lon, name="lon", convert=_latlong.convert_lon)
