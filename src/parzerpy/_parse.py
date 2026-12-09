"""Public functions: parse latitudes and longitudes written as text or numbers."""

import decimal
import math
import numbers
import sys
from collections.abc import Callable, Iterable, Mapping, Set
from typing import Any, overload

from parzerpy import _format, _latlong
from parzerpy._types import Format, Many, One


def _as_text(value: object, *, name: str) -> str:
    """Text of one value, as parzer's `num_to_chr()`; missing values become ""."""
    if isinstance(value, str):
        return value
    # pandas.NA and pandas.NaT are missing values, found without importing pandas
    pandas = sys.modules.get("pandas")
    if value is None or (
        pandas is not None and (value is pandas.NA or value is pandas.NaT)
    ):
        return ""
    if isinstance(value, decimal.Decimal):
        value = float(value)
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise TypeError(
            f"{name} must contain str, int, float or None, got {type(value).__name__}"
        )
    try:
        if isinstance(value, numbers.Integral):
            return str(int(value))
        value = float(value)
    except (ValueError, OverflowError):
        # more than 4300 digits for str(), or too big for a float: out of range
        value = -math.inf if value < 0 else math.inf
    if math.isnan(value):
        return ""
    if math.isinf(value):
        return "Inf" if value > 0 else "-Inf"
    value += 0.0  # -0.0 becomes 0.0: R writes -0 as "0"
    text = f"{value:.15g}"
    if "e" not in text:
        return text
    # the parser reads "1e-05" wrongly, so write small and large numbers in full
    return f"{value:.0f}" if abs(value) >= 1 else format(decimal.Decimal(text), "f")


def _parse[T](
    x: object,
    *,
    name: str,
    convert: Callable[[str], T],
    format: Format = None,
    what: str = "",
) -> T | list[T]:
    one = isinstance(x, str | numbers.Real | decimal.Decimal) or x is None
    if one:
        values: Iterable[object] = [x]
    elif (
        isinstance(x, bytes | bytearray | memoryview | Set | Mapping)
        or not isinstance(x, Iterable)
        or getattr(x, "ndim", 1) != 1
    ):
        # a set has no order, a dict gives its keys, a 2-d table gives its labels
        raise TypeError(
            f"{name} must be a str, a number or an ordered iterable of them "
            f"(list, tuple, array, Series), got {type(x).__name__}"
        )
    else:
        values = x
    out: Any  # list[T] without a format, list[float] with one
    if format is None:
        scrub = _latlong.scrub
        out = [
            convert(scrub(v if isinstance(v, str) else _as_text(v, name=name)))
            for v in values
        ]
    else:
        out = _format.parse_with_format(
            [_as_text(v, name=name) for v in values], format=format, what=what
        )
    result: T | list[T] = out[0] if one else out
    return result


@overload
def parse_lat(lat: One, *, format: Format = None) -> float: ...  # type: ignore[overload-overlap] # a str is iterable too
@overload
def parse_lat(lat: Many, *, format: Format = None) -> list[float]: ...
def parse_lat(lat: object, *, format: Format = None) -> float | list[float]:
    r"""Parse latitudes to decimal degrees.

    Parameters
    ----------
    lat : str, int, float, None or iterable of these
        Latitude(s), such as ``"40d 25' 6\" N"`` or ``45.5``.
    format : str, list of str or None, optional
        None (the default) or one or more patterns that say how the values are
        written, for example ``"DDMMSSH"``. With None, parzerpy finds the
        degrees, minutes and seconds by itself. Give a pattern when it cannot,
        for example when the digits are packed together with no separator, as
        in ``"512839N"``. With several patterns, each value is read with the
        first pattern that matches it. See Notes.

    Returns
    -------
    float or list of float
        One `float` for one value, a `list` for an iterable. A value that
        cannot be parsed is `nan` and gives a warning (`None` and `nan`
        in give `nan` without a warning). With `format`, all the values that
        gave `nan` are listed in one warning for the call.

    Raises
    ------
    TypeError
        If `lat` or one of its items is not text, a number or None, or if
        `format` is not a str or a list of str.
    ValueError
        If `format` is empty or has None in it, or a pattern cannot work, for
        example ``"MMDD"``, ``"DDmmSS"`` or ``"DDX"``.

    Notes
    -----
    A pattern describes how the values are written. It is made of letters and
    other characters. The idea comes from `AngleFormat` in Apache SIS and from
    `CLongLatString`.

    - `D`, `M` and `S` stand for the digits of the whole degrees, minutes and
      seconds. The number of letters is the exact number of digits: `DD` means
      exactly 2 digits, so it reads `"05"` but not `"5"`, and `DDD` means
      exactly 3 digits, as longitudes often need. Values written without
      leading zeros need a second pattern, for example
      `["DD MM SSH", "D MM SSH"]` reads both `"45 03 02N"` and `"5 03 02N"`.
      `D` is required. `M` and `S` are optional, but `S` needs `M`, and they
      come in the order `D`, `M`, `S`.
    - `d`, `m` and `s` stand for the decimal digits of the degrees, minutes or
      seconds. Only the last unit can have them. They come right after it, as
      in `"DDMMmmm"`, or after a dot that follows it, as in `"DDMM.m"`. Without a
      dot, the decimal point is not written in the value and the number of
      letters is the exact number of decimal digits: `"HDDMMmmmmm"` reads
      `"N455698735"` as N 45 degrees 56.98735 minutes. After a dot, the value
      has a decimal point and one or more decimal digits, as many as you like:
      `"DDMM.m"` reads both `"4556.9"` and `"4556.98735"`.
    - `H` stands for the hemisphere letter: `N` or `S` in `parse_lat()`, `E` or
      `W` in `parse_lon()`, in upper or lower case. `S` and `W` give a negative
      value. `H` can be at the start, at the end or in the middle, but only
      once. A letter of the other pair, for example `E` in `parse_lat()`, gives
      `nan`.
    - A space matches one or more spaces (or other white space).
    - Any other character, for example `°`, `'`, `"`, `:`, or a dot that is not
      followed by `d`, `m` or `s`, must be in the value exactly as in the
      pattern.
    - A sign can always be written right before the degrees: `+`, `-`, or a
      Unicode minus (U+2212), en dash or em dash. Spaces may follow the sign:
      `"- 45"`. With `H`, the rules are the same as with `format=None`:
      `"-45S"` and `"+45S"` give -45, but `"-45N"` gives `nan`, because the
      minus sign and the letter disagree.

    Spaces at the start and at the end of a value are ignored. The pattern is
    matched against the value as it is given: the cleaning done with
    `format=None`, for example reading `d` or `º` as a degree mark, does not
    happen.

    A value gives `nan` when it does not match any pattern, when its minutes
    or seconds are 60 or more, or when the result is out of range (latitude
    outside -90/90, longitude outside -180/360). All these values are listed
    in one warning. They are not read again with `format=None`. `None`, `nan`
    and an empty string give `nan` without a warning.

    Numbers are turned into text first, so they lose their leading zeros:
    `parse_lon(2741, format="DDDMMSS")` sees `"2741"` and gives `nan`. Give such
    values as text: `parse_lon("0002741", format="DDDMMSS")`.

    Examples
    --------
    >>> round(parse_lat("N 39 21.440"), ndigits=5)
    39.35733
    >>> round(parse_lat("S 56 1.389"), ndigits=5)
    -56.02315

    With a format (ICAO, NMEA and other layouts):

    >>> round(parse_lat("512839N", format="DDMMSSH"), ndigits=5)
    51.4775
    >>> round(parse_lat("4556.98735", format="DDMM.mmmmm"), ndigits=5)
    45.94979
    >>> parse_lat(["4556.9", "4556.98735"], format="DDMM.m") == [
    ...     45 + 56.9 / 60,
    ...     45 + 56.98735 / 60,
    ... ]
    True
    >>> round(parse_lat("N455698735", format="HDDMMmmmmm"), ndigits=5)
    45.94979
    >>> round(parse_lat("40°25'06\"N", format="DD°MM'SS\"H"), ndigits=5)
    40.41833
    >>> parse_lat(["-45S", "+45S"], format="DDH")
    [-45.0, -45.0]
    >>> parse_lat(4530, format="DDMM")
    45.5

    Several formats, tried in order for each value:

    >>> parse_lat(["4530", "45 30", "N4530"], format=["DDMM", "DD MM", "HDDMM"])
    [45.5, 45.5, 45.5]

    No leading zero: a second format with one D.

    >>> round(parse_lat("5 03 02N", format=["DD MM SSH", "D MM SSH"]), ndigits=5)
    5.05056

    Values that cannot be read give `nan` and one warning:

    >>> import warnings
    >>> with warnings.catch_warnings(record=True) as caught:
    ...     warnings.simplefilter("always")
    ...     parse_lat(["-45N", "45E", "4575"], format=["DDH", "DDMM"])
    [nan, nan, nan]
    >>> print(caught[0].message)
    NA for 3 value(s) that could not be read with `format`:
      "-45N": minus sign and direction letter disagree
      "45E": direction letter must be N or S
      "4575": minutes or seconds not within 0/60 range
    """
    return _parse(
        lat, name="lat", convert=_latlong.convert_lat, format=format, what="lat"
    )


@overload
def parse_lon(lon: One, *, format: Format = None) -> float: ...  # type: ignore[overload-overlap] # a str is iterable too
@overload
def parse_lon(lon: Many, *, format: Format = None) -> list[float]: ...
def parse_lon(lon: object, *, format: Format = None) -> float | list[float]:
    r"""Parse longitudes to decimal degrees.

    Parameters
    ----------
    lon : str, int, float, None or iterable of these
        Longitude(s), such as ``"40d 25' 6\" E"`` or ``-73.5``.
    format : str, list of str or None, optional
        None (the default) or one or more patterns that say how the values are
        written, for example ``"DDDMMSSH"``. The tokens are the same as in
        parse_lat() (see its Notes), with `E` or `W` for the hemisphere
        letter `H`, and `DDD` for the three digits of the degrees. A longitude
        is read as valid from -180 to 360.

    Returns
    -------
    float or list of float
        One `float` for one value, a `list` for an iterable. A value that
        cannot be parsed is `nan` and gives a warning (`None` and `nan`
        in give `nan` without a warning). With `format`, all the values that
        gave `nan` are listed in one warning for the call.

    Raises
    ------
    TypeError
        If `lon` or one of its items is not text, a number or None, or if
        `format` is not a str or a list of str.
    ValueError
        If `format` is empty or has None in it, or a pattern cannot work.

    Examples
    --------
    >>> round(parse_lon("E 39 21.440"), ndigits=5)
    39.35733
    >>> parse_lon("74E54")
    74.9

    With a format:

    >>> round(parse_lon("0002741W", format="DDDMMSSH"), ndigits=5)
    -0.46139
    >>> round(parse_lon("E0451530", format="HDDDMMSS"), ndigits=5)
    45.25833
    >>> round(parse_lon("01045.5W", format="DDDMM.mH"), ndigits=5)
    -10.75833
    >>> values = parse_lon(
    ...     ["074 30 56W", "74 30 56W", "7 30 56W"],
    ...     format=["DDD MM SSH", "DD MM SSH", "D MM SSH"],
    ... )
    >>> [round(v, ndigits=5) for v in values]
    [-74.51556, -74.51556, -7.51556]

    Values that cannot be read give `nan` and one warning:

    >>> import warnings
    >>> with warnings.catch_warnings(record=True) as caught:
    ...     warnings.simplefilter("always")
    ...     parse_lon(["045N", "18030W"], format=["DDDH", "DDDMMH"])
    [nan, nan]
    >>> print(caught[0].message)
    NA for 2 value(s) that could not be read with `format`:
      "045N": direction letter must be E or W
      "18030W": not within -180/360 range
    """
    return _parse(
        lon, name="lon", convert=_latlong.convert_lon, format=format, what="lon"
    )
