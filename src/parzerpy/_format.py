"""The format argument of parse_lat() and parse_lon(): a port of parzer's format.R.

Each format, such as "DDMMSSH", becomes one regular expression that is matched
against the raw input: scrub() and the parser of _latlong.py are not used here.
Three steps, kept apart so that a format for a lat/lon pair can reuse them:

- compile_format(): one format to a regular expression and its fields
- fields_to_degrees(): the matched fields of one coordinate to a value
- warn_unread(): one warning for all the values that gave nan

A format for a whole "lat lon" string, as in parse_llstr(), is cut in two and
each part is compiled with compile_format(): see compile_pair_format(). The
messages are the same as in parzer 0.6.2 so that the tests can compare them.
"""

import functools
import math
import re
import string
import typing
import unicodedata
from collections.abc import Callable, Iterable, Mapping, Set

from parzerpy import _latlong

# the same white space as PCRE in R: ASCII only (Python's \s also takes U+00A0)
_WS = "[ \t\n\x0b\f\r]"
# what R's trimws() trims
_TRIM = " \t\r\n"
# the signs that format = None reads: + - and the Unicode minus, en dash and
# em dash, with optional spaces after the sign, as in "- 45"
_SIGN = "((?:[-+\u2212\u2013\u2014]" + _WS + "*)?)"
# runs of the same letter ("DD", "mmm", "H") and single other characters
_TOKENS = re.compile(pattern=r"([A-Za-z])\1*|.")
_UNITS = "DMS"
_DECIMALS = "dms"
_NOT_PRINTABLE = frozenset({"Cc", "Cn", "Cs", "Zl", "Zp"})
_ESCAPES = {
    7: "\\a",
    8: "\\b",
    9: "\\t",
    10: "\\n",
    11: "\\v",
    12: "\\f",
    13: "\\r",
    34: '\\"',
    92: "\\\\",
}
_MAX_LISTED = 10
_LAT_RANGE_WHY = "not within -90/90 range"

# a compiled format: "regex" (not anchored), "pattern" (the same, compiled),
# "groups" (the field of each capture group, in order: "sign", "D", "M", "S",
# "dec" or "H") and "dec_unit" (the unit that the decimal digits belong to, or
# ""). A compiled pair format has "halves", the two parts, in place of "dec_unit".
_Compiled = dict[str, typing.Any]


def format_tokens(format: str) -> list[str]:
    """Split a format into runs of the same letter and single other characters.

    Parameters
    ----------
    format : str
        A format such as "DDMM.mm".

    Returns
    -------
    list of str
        The tokens, in order.

    Examples
    --------
    >>> format_tokens("DDMM.mm")
    ['DD', 'MM', '.', 'mm']
    """
    return [m.group(0) for m in _TOKENS.finditer(format)]


def _invalid(label: str, why: str) -> typing.NoReturn:
    raise ValueError(f"invalid format {label}: {why}")


@functools.lru_cache(maxsize=256)
def compile_format(format: str, *, label: str | None = None) -> _Compiled:
    """Compile one format (parzer's compile_format).

    Parameters
    ----------
    format : str
        A format such as "DDMMSSH".
    label : str, optional
        How error messages name the format (default: the format in quotes).

    Returns
    -------
    dict
        ``regex``, ``pattern``, ``groups`` and ``dec_unit``, see above.

    Raises
    ------
    ValueError
        If the format cannot work, for example "MMDD".

    Examples
    --------
    >>> f = compile_format("HDDMM.mm")
    >>> f["groups"], f["dec_unit"]
    (('H', 'sign', 'D', 'M', 'dec'), 'M')
    >>> compile_format("MMDD")
    Traceback (most recent call last):
    ...
    ValueError: invalid format "MMDD": D, M and S must come in this order
    """
    if label is None:
        label = f'"{format}"'
    tokens = format_tokens(format)
    first = [t[0] for t in tokens]

    unknown = list(
        dict.fromkeys(
            c for c in first if c in string.ascii_letters and c not in "DMSdmsH"
        )
    )
    if unknown:
        _invalid(
            label,
            f"unknown letter {', '.join(unknown)}, use only D, M, S, d, m, s and H",
        )
    if "D" not in first:
        _invalid(label, "D (degrees) is missing")
    if sum(len(t) for t in tokens if t[0] == "H") > 1:
        _invalid(label, "more than one H")

    # decimal digits: only one block, attached to the last unit
    dec_unit = ""
    decimals = [i for i, c in enumerate(first) if c in _DECIMALS]
    if decimals:
        i = decimals[0]
        dec_unit = first[i].upper()
        attached = (i >= 1 and first[i - 1] == dec_unit) or (
            i >= 2 and tokens[i - 1] == "." and first[i - 2] == dec_unit
        )
        if not attached:
            _invalid(
                label,
                f'{first[i]} must come right after {dec_unit}, or after a "." '
                f"that follows {dec_unit}",
            )
        if any(c in _UNITS + _DECIMALS for c in first[i + 1 :]):
            _invalid(
                label,
                "only the last of D, M and S can have decimal digits (d, m, s)",
            )

    units = [c for c in first if c in _UNITS]
    if len(set(units)) < len(units):
        _invalid(
            label, "D, M and S can each be used only once, as one block of letters"
        )
    if "S" in units and "M" not in units:
        _invalid(label, "S (seconds) needs M (minutes)")
    if units != list(_UNITS[: len(units)]):
        _invalid(label, "D, M and S must come in this order")

    groups: list[str] = []
    pieces: list[str] = []
    n_spaces = 0
    for i, tok in enumerate(tokens):
        letter = first[i]
        if letter in _UNITS:
            digits = f"([0-9]{{{len(tok)}}})"
            if letter == "D":
                pieces.append(_SIGN + digits)
                groups += ["sign", "D"]
            else:
                pieces.append(digits)
                groups.append(letter)
        elif letter in _DECIMALS:
            # after a written "." any number of digits, else exactly as many as letters
            after_dot = tokens[i - 1] == "."
            pieces.append("([0-9]+)" if after_dot else f"([0-9]{{{len(tok)}}})")
            groups.append("dec")
        elif tok == "H":
            pieces.append("([NSEWnsew])")
            groups.append("H")
        elif tok == " ":
            if i > 0 and tokens[i - 1] == " ":
                # k spaces in a row are one [WS]{k,}: k separate [WS]+ take a time
                # that grows as a power of k when the text does not match
                n_spaces += 1
                pieces[-1] = f"{_WS}{{{n_spaces},}}"
            else:
                n_spaces = 1
                pieces.append(_WS + "+")
        else:
            # any other character matches itself
            pieces.append(re.escape(tok))
    regex = "".join(pieces)
    return {
        "regex": regex,
        "pattern": re.compile(pattern=regex),
        "groups": tuple(groups),
        "dec_unit": dec_unit,
    }


def check_format(
    format: object,
    *,
    compiler: Callable[[str], _Compiled] = compile_format,
) -> list[_Compiled]:
    """Check every format before any parsing, and compile them.

    Parameters
    ----------
    format : str or iterable of str
        One format or several.
    compiler : callable, optional
        compile_format() for parse_lat() and parse_lon(), compile_pair_format()
        for parse_llstr().

    Returns
    -------
    list of dict
        The compiled formats, in order.

    Raises
    ------
    TypeError
        If format is not a str or an iterable of str.
    ValueError
        If there is no format, a format is None, or a format cannot work.

    Examples
    --------
    >>> [f["dec_unit"] for f in check_format(["DDMM", "DDMM.m"])]
    ['', 'M']
    """
    if isinstance(format, str):
        formats: list[object] = [format]
    elif isinstance(format, Iterable) and not isinstance(
        format, bytes | bytearray | memoryview | Set | Mapping
    ):
        # a set has no order, and "first format that matches" needs one
        formats = list(format)
    else:
        raise TypeError(
            f"format must be a str or a list of str, got {type(format).__name__}"
        )
    if not formats or any(f is None for f in formats):
        raise ValueError("format must be one or more strings, without NA")
    for f in formats:
        if not isinstance(f, str):
            raise TypeError(
                "format must be a str or a list of str, "
                f"got an item of type {type(f).__name__}"
            )
    return [compiler(f) for f in formats if isinstance(f, str)]  # all are str here


def _encode_string(text: str) -> str:
    """Quote and escape a string as R's encodeString(x, quote = '"')."""
    out = ['"']
    for char in text:
        code = ord(char)
        if code in _ESCAPES:
            out.append(_ESCAPES[code])
        elif code < 32 or code == 127:
            out.append(f"\\{code:03o}")
        elif code >= 128 and unicodedata.category(char) in _NOT_PRINTABLE:
            out.append(f"\\u{code:04x}" if code <= 0xFFFF else f"\\U{{{code:06x}}}")
        else:
            out.append(char)
    out.append('"')
    return "".join(out)


def warn_unread(*, x: list[str], why: list[str | None]) -> None:
    """Give one warning that lists each value of x with a reason in why.

    Parameters
    ----------
    x : list of str
        The values.
    why : list of str or None
        The reason for each value that gave nan, None for the others.

    Examples
    --------
    >>> import warnings
    >>> with warnings.catch_warnings(record=True) as caught:
    ...     warnings.simplefilter("always")
    ...     warn_unread(x=["453", "4530"], why=["does not match format", None])
    >>> print(caught[0].message)
    NA for 1 value(s) that could not be read with `format`:
      "453": does not match format
    """
    bad = [i for i, reason in enumerate(why) if reason is not None]
    if not bad:
        return
    lines = [f"  {_encode_string(x[i])}: {why[i]}" for i in bad]
    if len(lines) > _MAX_LISTED:
        lines = [*lines[:_MAX_LISTED], f"  ... and {len(lines) - _MAX_LISTED} more"]
    # parzer writes this warning in R, which does not cut it
    _latlong._warn(
        f"NA for {len(bad)} value(s) that could not be read with `format`:\n"
        + "\n".join(lines),
        truncate=False,
    )


def read_formats(
    x: list[str],
    *,
    formats: list[_Compiled],
    convert: Callable[
        [tuple[str, ...], _Compiled], tuple[tuple[float, ...], str | None]
    ],
    n_columns: int,
) -> list[tuple[float, ...]]:
    """Read each value of x with the first compiled format that matches it.

    Parameters
    ----------
    x : list of str
        The values, with the white space at both ends already trimmed.
    formats : list of dict
        Compiled formats, tried in order.
    convert : callable
        convert(fields, f) turns the capture groups that format f matched
        into a tuple of n_columns numbers and the reason for a nan (or None).
    n_columns : int
        1 for one coordinate, 2 for a lat/lon pair.

    Returns
    -------
    list of tuple of float
        One tuple per value. Gives one warning for all the values that gave nan.

    Examples
    --------
    >>> f = check_format("DDMM")
    >>> read_formats(
    ...     ["4530"],
    ...     formats=f,
    ...     convert=lambda g, c: ((float(g[1]),), None),
    ...     n_columns=1,
    ... )
    [(45.0,)]
    """
    values = [(math.nan,) * n_columns for _ in x]
    why: list[str | None] = [None] * len(x)
    for i, text in enumerate(x):
        # like format = None, missing values and "" give nan without a warning
        if not text:
            continue
        for f in formats:
            match = f["pattern"].fullmatch(text)
            if match is not None:
                values[i], why[i] = convert(match.groups(), f)
                break
        else:
            why[i] = "does not match format"
    warn_unread(x=x, why=why)
    return values


def fields_to_degrees(
    fields: dict[str, str], *, dec_unit: str, what: str
) -> tuple[float, str | None]:
    """Signed decimal degrees from the matched fields of one coordinate.

    Applies the sign and H rules and the range checks.

    Parameters
    ----------
    fields : dict of str to str
        The text of each capture group, named as in compile_format().
    dec_unit : str
        The unit that the decimal digits belong to ("D", "M", "S" or "").
    what : {"lat", "lon"}
        Which coordinate.

    Returns
    -------
    tuple of float and str or None
        The value (nan if invalid) and the reason for a nan.

    Examples
    --------
    >>> fields = {"H": "S", "sign": "", "D": "45", "M": "30", "dec": "5"}
    >>> fields_to_degrees(fields, dec_unit="M", what="lat")
    (-45.50833333333333, None)
    """

    def unit_value(unit: str) -> float:
        if unit not in fields:
            return 0.0
        digits = fields[unit]
        if unit == dec_unit:
            digits = f"{digits}.{fields['dec']}"
        return float(digits)

    degrees = unit_value("D")
    minutes = unit_value("M")
    seconds = unit_value("S")
    minus = fields["sign"].strip(_TRIM) not in ("", "+")
    pair = ("N", "S") if what == "lat" else ("E", "W")

    why = None
    sign = -1.0 if minus else 1.0
    if "H" in fields:
        letter = fields["H"].upper()
        if letter not in pair:
            why = f"direction letter must be {pair[0]} or {pair[1]}"
        elif minus and letter == pair[0]:
            # as with format = None: "-45N" is nan, "-45S" and "+45S" are -45
            why = "minus sign and direction letter disagree"
        sign = -1.0 if letter == pair[1] else 1.0
    if why is None and (minutes >= 60 or seconds >= 60):
        why = "minutes or seconds not within 0/60 range"
    value = sign * (degrees + minutes / 60 + seconds / 3600)
    if why is None:
        if what == "lat":
            if abs(value) > 90:
                why = _LAT_RANGE_WHY
        elif value < -180 or value > 360:
            why = "not within -180/360 range"
    return (math.nan if why is not None else value), why


def parse_with_format(x: Iterable[str], *, format: object, what: str) -> list[float]:
    """Parse text with the formats in format, tried in order for each value.

    Parameters
    ----------
    x : iterable of str
        The values as text ("" for a missing value).
    format : str or iterable of str
        One format or several, see parzerpy.parse_lat().
    what : {"lat", "lon"}
        Which coordinate.

    Returns
    -------
    list of float
        One value per item of x; nan for a value that could not be read, with
        one warning that lists them all.

    Raises
    ------
    TypeError, ValueError
        If format is wrong, see check_format().

    Examples
    --------
    >>> parse_with_format(["4530", "45 30"], format=["DDMM", "DD MM"], what="lat")
    [45.5, 45.5]
    """
    formats = check_format(format)
    texts = [t.strip(_TRIM) for t in x]
    out = read_formats(
        texts,
        formats=formats,
        convert=lambda groups, f: _one_coordinate(groups, f, what=what),
        n_columns=1,
    )
    return [row[0] for row in out]


def _one_coordinate(
    groups: tuple[str, ...], f: _Compiled, *, what: str
) -> tuple[tuple[float], str | None]:
    value, why = fields_to_degrees(
        dict(zip(f["groups"], groups, strict=True)),
        dec_unit=f["dec_unit"],
        what=what,
    )
    return (value,), why


# A format for a whole string with two coordinates ---------------------------


@functools.lru_cache(maxsize=256)
def compile_pair_format(format: str) -> _Compiled:
    """Compile a format for a whole string with two coordinates.

    For example "DDMMSSH DDDMMSSH". It is cut in two at the start of the second
    D block, each part is compiled with compile_format(), and the two regular
    expressions are joined.

    Parameters
    ----------
    format : str
        A format with exactly two D blocks.

    Returns
    -------
    dict
        ``regex``, ``pattern`` and ``groups`` as in compile_format(), and
        ``halves``, the two compiled parts, in place of ``dec_unit``.

    Raises
    ------
    ValueError
        If the format cannot work.

    Examples
    --------
    >>> [h["groups"] for h in compile_pair_format("DD.d DDD.d")["halves"]]
    [('sign', 'D', 'dec'), ('sign', 'D', 'dec')]
    """
    label = f'"{format}"'
    tokens = format_tokens(format)
    d_blocks = [i for i, t in enumerate(tokens) if t.startswith("D")]
    if len(d_blocks) != 2:
        _invalid(
            label,
            "a format for parse_llstr() needs exactly two D blocks, "
            "one for each coordinate",
        )
    cut = d_blocks[1]
    # an H between the coordinates goes with the second one when the first one
    # already has its own H, as in "HD.dHDDD.d"
    h = [i for i in range(cut) if tokens[i].startswith("H")]
    if len(h) > 1:
        cut = h[-1]
    parts = ["".join(tokens[:cut]), "".join(tokens[cut:])]
    halves = [compile_format(part, label=f'{label}, part "{part}"') for part in parts]
    regex = halves[0]["regex"] + halves[1]["regex"]
    return {
        "regex": regex,
        "pattern": re.compile(pattern=regex),
        "groups": halves[0]["groups"] + halves[1]["groups"],
        "halves": halves,
    }


def pick_order(
    *, ns1: bool, ew1: bool, ns2: bool, ew2: bool, order: str
) -> tuple[bool, str | None, bool]:
    """Say which half of a string is the latitude.

    Parameters
    ----------
    ns1, ew1 : bool
        The first half has the direction letter N or S (E or W).
    ns2, ew2 : bool
        The same for the second half.
    order : {"auto", "lat_lon", "lon_lat"}
        Which coordinate comes first.

    Returns
    -------
    tuple
        lat_first, why (the reason for a nan row, or None) and can_swap (both
        orders fit the letters, which means that the string has no direction
        letter).

    Examples
    --------
    >>> pick_order(ns1=False, ew1=True, ns2=True, ew2=False, order="auto")
    (False, None, False)
    """
    fits_lat_lon = not ew1 and not ns2
    fits_lon_lat = not ns1 and not ew2
    if order == "auto":
        lat_first = fits_lat_lon or not fits_lon_lat
    else:
        lat_first = order == "lat_lon"
    fits = fits_lat_lon if lat_first else fits_lon_lat
    if fits:
        why = None
    elif order == "auto":
        why = "direction letters contradict each other"
    else:
        why = f'direction letters do not fit order = "{order}"'
    return lat_first, why, fits_lat_lon and fits_lon_lat


def swap_why(*, lat_first: bool) -> str:
    """Give the reason for a nan row whose latitude would be a valid longitude.

    That is a string without direction letters, as in "101.347, 4.9196":
    longitude and latitude are probably swapped, so the other value is
    probably not a longitude either and gives nan too.

    Parameters
    ----------
    lat_first : bool
        Whether the latitude was read first.

    Returns
    -------
    str
        The reason.

    Examples
    --------
    >>> swap_why(lat_first=False).split(", so ")[1]
    'latitude may come first: try order = "lat_lon"'
    """
    if lat_first:
        may, order = "longitude", "lon_lat"
    else:
        may, order = "latitude", "lat_lon"
    return (
        "latitude out of range but valid as a longitude, so "
        f'{may} may come first: try order = "{order}"'
    )


def pair_to_degrees(
    fields: tuple[str, ...], *, pair: _Compiled, order: str
) -> tuple[tuple[float, float], str | None]:
    """Latitude and longitude from the fields that one pair format matched.

    The H letters and order say which part is the latitude (see pick_order());
    then each part goes through fields_to_degrees() on its own, except for a
    latitude that looks like a longitude (see swap_why()).

    Parameters
    ----------
    fields : tuple of str
        The capture groups of the whole pair format.
    pair : dict
        The compiled pair format, see compile_pair_format().
    order : {"auto", "lat_lon", "lon_lat"}
        Which coordinate comes first.

    Returns
    -------
    tuple
        The pair (lat, lon) and the reason for a nan (or None).

    Examples
    --------
    >>> f = compile_pair_format("DD DDD")
    >>> pair_to_degrees(("", "45", "", "074"), pair=f, order="auto")
    ((45.0, 74.0), None)
    """
    halves = pair["halves"]
    n_first = len(halves[0]["groups"])
    chunks = (fields[:n_first], fields[n_first:])
    parts = [
        dict(zip(half["groups"], chunk, strict=True))
        for half, chunk in zip(halves, chunks, strict=True)
    ]

    def has(part: dict[str, str], letters: str) -> bool:
        return "H" in part and part["H"].upper() in letters

    lat_first, why, can_swap = pick_order(
        ns1=has(parts[0], "NS"),
        ew1=has(parts[0], "EW"),
        ns2=has(parts[1], "NS"),
        ew2=has(parts[1], "EW"),
        order=order,
    )
    if why is not None:
        return (math.nan, math.nan), why
    i_lat = 0 if lat_first else 1
    i_lon = 1 - i_lat
    lat_unit = halves[i_lat]["dec_unit"]
    lat, why_lat = fields_to_degrees(parts[i_lat], dec_unit=lat_unit, what="lat")
    lon, why_lon = fields_to_degrees(
        parts[i_lon], dec_unit=halves[i_lon]["dec_unit"], what="lon"
    )
    # a latitude out of range that is a valid longitude: see swap_why()
    if can_swap and why_lat == _LAT_RANGE_WHY:
        _, why_as_lon = fields_to_degrees(parts[i_lat], dec_unit=lat_unit, what="lon")
        if why_as_lon is None:
            return (math.nan, math.nan), swap_why(lat_first=lat_first)
    # each part is read on its own: a bad part does not change the other one
    reason = None
    if why_lon is not None:
        reason = f"longitude: {why_lon}"
    if why_lat is not None:
        reason = f"latitude: {why_lat}" + (f"; {reason}" if reason else "")
    return (lat, lon), reason


def parse_llstr_with_format(
    text: Iterable[str | None], *, format: object, order: str = "auto"
) -> dict[str, list[float]]:
    """Parse strings that hold a latitude and a longitude with a format.

    The whole string is matched at once, without scrub() or the splitter of
    parse_llstr().

    Parameters
    ----------
    text : iterable of str or None
        The strings. None and "" give nan without a warning.
    format : str or iterable of str
        One pair format or several, such as "DDMMSSH DDDMMSSH".
    order : {"auto", "lat_lon", "lon_lat"}
        Which coordinate comes first in the strings.

    Returns
    -------
    dict
        A dict with the keys "lat" and "lon", each a list with one value per
        string. One warning lists all the strings that gave nan.

    Raises
    ------
    TypeError, ValueError
        If format is wrong, or order is not one of the three values.

    Examples
    --------
    >>> parse_llstr_with_format(["45 074"], format="DD DDD")
    {'lat': [45.0], 'lon': [74.0]}
    """
    if order not in ("auto", "lat_lon", "lon_lat"):
        raise ValueError(f'order must be "auto", "lat_lon" or "lon_lat", got {order!r}')
    formats = check_format(format, compiler=compile_pair_format)
    texts = ["" if t is None else t.strip(_TRIM) for t in text]
    out = read_formats(
        texts,
        formats=formats,
        convert=lambda groups, f: pair_to_degrees(groups, pair=f, order=order),
        n_columns=2,
    )
    return {"lat": [row[0] for row in out], "lon": [row[1] for row in out]}
