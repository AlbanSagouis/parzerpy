"""Latitude and longitude in one string: a port of parzer's `parse_llstr()`."""

import math
import re
import warnings
from collections.abc import Iterable

from parzerpy import _format, _latlong

_ORDERS = ("auto", "lat_lon", "lon_lat")
# scrub() keeps letters as typed: only N, S, E and W are direction letters, and
# every E is the letter E, as in "45E30.5", even in "1.5e2"
_NS = re.compile(pattern="[NSns]")
_EW = re.compile(pattern="[EWew]")


def _cut(text: str) -> tuple[str, str] | None:
    """Cut a scrubbed string in two at its only comma, or at its only space.

    Returns `None` when the string cannot be cut. A dot never cuts: "45.74" is
    one number. Runs of spaces count as one space.
    """
    text = " ".join(part for part in text.split(sep=" ") if part)
    if text.count(",") == 1:
        sep = ","
    elif "," not in text and text.count(" ") == 1:
        sep = " "
    else:
        return None
    first, _, second = text.partition(sep)
    return first, second


def _swap_reason(*, lat_first: bool) -> str:
    return (
        "latitude out of range but valid as a longitude, so "
        f"{'longitude' if lat_first else 'latitude'} may come first: "
        f'try order = "{"lon_lat" if lat_first else "lat_lon"}"'
    )


def _items(llstr: object) -> tuple[list[str | None], bool]:
    if llstr is None or isinstance(llstr, str):
        return [llstr], True
    if isinstance(llstr, bytes | bytearray) or not isinstance(llstr, Iterable):
        raise TypeError(
            f"llstr must be a str or an iterable of str, got {type(llstr).__name__}"
        )
    items = list(llstr)
    for item in items:
        if item is not None and not isinstance(item, str):
            raise TypeError(
                f"llstr must contain str or None, got {type(item).__name__}"
            )
    return items, False


def parse_llstr(
    llstr: object, *, format: str | list[str] | None = None, order: str = "auto"
) -> dict[str, float] | dict[str, list[float]]:
    """Parse strings that hold a latitude and a longitude.

    Each string is cut in two at its only comma, or at its only space when it
    has no comma. A dot is never a separator. Strings with no separator, two
    or more commas, or two or more spaces and no comma cannot be cut: they give
    `nan` twice, with a warning. Each part goes through `parse_lat()` or
    `parse_lon()`; when one part cannot be read, the other is kept.

    Parameters
    ----------
    llstr : str, None or iterable of these
        Strings such as ``"N 4.9196, E 101.347"`` or ``"4.9196 -101.347"``.
        Numbers are not accepted (R: ``str`` must be character).
    format : str, list of str or None, optional
        None (the default) or one or more pair patterns, such as ``"DDMMSSH DDDMMSSH"``:
        the two halves, written as in `parse_lat()` and `parse_lon()`, separated
        by one space or one comma. With a format, the whole string is matched at
        once, without the cleaning and cutting of the default path, and all the
        strings that gave `nan` are listed in one warning.
    order : {"auto", "lat_lon", "lon_lat"}, default "auto"
        Which coordinate comes first. With ``"auto"``, latitude comes first,
        unless the direction letters N, S, E and W only fit longitude first:
        the first part has E or W, or the second part has N or S. Letters that
        contradict each other, or do not fit a forced order, give `nan` twice
        and a warning. Use ``"lon_lat"`` for longitude first without letters.

    Returns
    -------
    dict
        ``{"lat": ..., "lon": ...}`` in decimal degrees, always in this
        order, whatever the order in the string: ``float`` for one string,
        lists of ``float`` for an iterable. The dict stands for the R
        data.frame: ``pandas.DataFrame(result)`` makes one from the lists.
        Besides the warnings of `parse_lat()` and `parse_lon()`, a latitude out
        of range that would be a valid longitude, in a string without letters
        (``"101.347, 4.9196"``), gives `nan` twice: the two values are
        probably swapped, and the warning suggests the other `order`.
        ``None``, ``""`` and blank strings give `nan` without a warning.

    Raises
    ------
    TypeError
        If `llstr` or one of its items is not a str or None.
    ValueError
        If `order` is not one of the three names above.

    Examples
    --------
    >>> parse_llstr("N 04.1683, E 101.5823")
    {'lat': 4.1683, 'lon': 101.5823}
    >>> parse_llstr(["N4.9196 E101.347", "4.9196 -101.347"])
    {'lat': [4.9196, 4.9196], 'lon': [101.347, -101.347]}
    >>> parse_llstr("W101.347, N4.9196")  # the letters say longitude first
    {'lat': 4.9196, 'lon': -101.347}
    >>> parse_llstr("-101.347, 4.9196", order="lon_lat")
    {'lat': 4.9196, 'lon': -101.347}
    >>> parse_llstr("45 074", format="DD DDD")
    {'lat': 45.0, 'lon': 74.0}
    """
    if order not in _ORDERS:
        raise ValueError(f"order must be one of {', '.join(_ORDERS)}, got {order!r}")
    originals, is_one = _items(llstr)
    if format is not None:
        res = _format.parse_llstr_with_format(originals, format=format, order=order)
        if is_one:
            return {"lat": res["lat"][0], "lon": res["lon"][0]}
        return res
    n = len(originals)
    lat = [math.nan] * n
    lon = [math.nan] * n
    why: list[str | None] = [None] * n
    lat_first = [True] * n
    can_swap = [False] * n
    lat_half = [""] * n
    lon_half = [""] * n
    todo = []
    for i, original in enumerate(originals):
        text = _latlong.scrub("" if original is None else original)
        halves = _cut(text)
        if halves is None:
            # None, "" and blank strings give NaN without a warning
            if text:
                why[i] = "could not split into latitude and longitude"
            continue
        first, second = halves
        ns1, ew1 = bool(_NS.search(first)), bool(_EW.search(first))
        ns2, ew2 = bool(_NS.search(second)), bool(_EW.search(second))
        fits_lat_lon = not ew1 and not ns2
        fits_lon_lat = not ns1 and not ew2
        if order == "auto":
            lat_first[i] = fits_lat_lon or not fits_lon_lat
        else:
            lat_first[i] = order == "lat_lon"
        if not (fits_lat_lon if lat_first[i] else fits_lon_lat):
            why[i] = (
                "direction letters contradict each other"
                if order == "auto"
                else f'direction letters do not fit order = "{order}"'
            )
            continue
        can_swap[i] = fits_lat_lon and fits_lon_lat
        lat_half[i], lon_half[i] = (first, second) if lat_first[i] else (second, first)
        lat_half[i], lon_half[i] = lat_half[i].strip(), lon_half[i].strip()
        todo.append(i)
    # all latitudes, then all longitudes, as parzer does: same order of warnings
    for i in todo:
        lat[i] = _latlong.convert_lat(lat_half[i])
    for i in todo:
        lon[i] = _latlong.convert_lon(lon_half[i])
    # a latitude out of range that is a valid longitude. Only rows with a NaN
    # latitude are parsed again; their warnings were given by convert_lat().
    maybe = [i for i in todo if math.isnan(lat[i]) and can_swap[i]]
    with warnings.catch_warnings(action="ignore"):
        as_lon = [_latlong.convert_lon(lat_half[i]) for i in maybe]
    for i, value in zip(maybe, as_lon, strict=True):
        # above 90: the latitude failed for its range, not for another reason
        if abs(value) > 90:
            lon[i] = math.nan
            why[i] = _swap_reason(lat_first=lat_first[i])
    for original, reason in zip(originals, why, strict=True):
        if reason is not None:
            _latlong._warn(f"{reason}, got: {original}")
    if is_one:
        return {"lat": lat[0], "lon": lon[0]}
    return {"lat": lat, "lon": lon}
