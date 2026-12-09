"""Latitude and longitude in one string: a port of parzer's `parse_llstr()`."""

import math
import re
from collections.abc import Iterable
from typing import Literal, NamedTuple, overload

from parzerpy import _format, _latlong
from parzerpy._types import Format

_ORDERS = ("auto", "lat_lon", "lon_lat")
_Order = Literal["auto", "lat_lon", "lon_lat"]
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


class _Row(NamedTuple):
    """What the cut and the letters say about one string, before any parsing."""

    lat_text: str | None  # None: nothing to parse
    lon_text: str | None
    lat_first: bool
    can_swap: bool  # no direction letters: both orders fit
    why: str | None  # the reason for nan, None when there is none


def _plan(original: str | None, *, order: _Order) -> _Row:
    """Cut one string and say which half is the latitude (no parsing yet)."""
    text = _latlong.scrub("" if original is None else original)
    halves = _cut(text)
    if halves is None:
        # None, "" and blank strings give nan without a warning
        why = "could not split into latitude and longitude" if text else None
        return _Row(None, None, True, False, why)
    first, second = halves
    lat_first, why, can_swap = _format.pick_order(
        ns1=bool(_NS.search(first)),
        ew1=bool(_EW.search(first)),
        ns2=bool(_NS.search(second)),
        ew2=bool(_EW.search(second)),
        order=order,
    )
    if why is not None:
        return _Row(None, None, lat_first, can_swap, why)
    lat_text, lon_text = (first, second) if lat_first else (second, first)
    return _Row(lat_text.strip(), lon_text.strip(), lat_first, can_swap, None)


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


@overload
def parse_llstr(  # type: ignore[overload-overlap] # a str is iterable too
    llstr: str | None, *, format: Format = None, order: _Order = "auto"
) -> dict[str, float]: ...
@overload
def parse_llstr(
    llstr: Iterable[str | None], *, format: Format = None, order: _Order = "auto"
) -> dict[str, list[float]]: ...
def parse_llstr(
    llstr: object, *, format: Format = None, order: _Order = "auto"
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
        the two halves, written as in `parse_lat()` and `parse_lon()`, one after
        the other, with or without a separator (a space, a comma or another
        character). The format is cut where the second block of D letters
        starts, and each half is read on its own. The halves must be in the
        order of the text: the number of D letters does not tell latitude from
        longitude (`"DDD.d DD.d"` does not read `"101.347 4.9196"`), but the
        letters N, S, E and W do. For both orders give two formats, such as
        `["DDMMH DDDMMH", "DDDMMH DDMMH"]`. An H between the two halves belongs
        to the first half, unless the first half has its own H before its
        digits (`"DD HDDD"` and `"DDH HDDD"` are different layouts). With a
        format, the whole string is matched at once, without the cleaning and
        cutting of the default path, and all the strings that gave `nan` are
        listed in one warning.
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
    rows = [_plan(original, order=order) for original in originals]
    todo = [
        (i, row.lat_text, row.lon_text)
        for i, row in enumerate(rows)
        if row.lat_text is not None and row.lon_text is not None
    ]
    lat = [math.nan] * len(rows)
    lon = [math.nan] * len(rows)
    # all latitudes, then all longitudes, as parzer does: same order of warnings
    for i, lat_text, _ in todo:
        lat[i] = _latlong.convert_lat(lat_text)
    for i, _, lon_text in todo:
        lon[i] = _latlong.convert_lon(lon_text)
    # A latitude out of range that is a valid longitude. Only rows with a nan
    # latitude and no letters are read again; convert_lat() already warned.
    # Above 90: the latitude failed for its range, not for another reason.
    with _latlong.quiet():
        swapped = [
            i
            for i, lat_text, _ in todo
            if math.isnan(lat[i])
            and rows[i].can_swap
            and abs(_latlong.convert_lon(lat_text)) > 90
        ]
    why = [row.why for row in rows]
    for i in swapped:
        lon[i] = math.nan
        why[i] = _format.swap_why(lat_first=rows[i].lat_first)
    for original, reason in zip(originals, why, strict=True):
        if reason is not None:
            _latlong._warn(f"{reason}, got: {original}")
    if is_one:
        return {"lat": lat[0], "lon": lon[0]}
    return {"lat": lat, "lon": lon}
