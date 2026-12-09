"""Text to decimal degrees: a port of parzer's `scrub.cpp` and `latlong.cpp`.

The functions here take one string. The public functions in ``_parse.py`` loop
over the input. Messages are the same as in parzer 0.6.2 so that the tests can
compare them with the R package.
"""

import contextlib
import contextvars
import functools
import math
import os
import re
import string
import warnings
from collections.abc import Iterator

_KEPT = frozenset(string.ascii_letters + string.digits + ".,' -") - frozenset("dgDG")
_ASCII_TABLE = {i: chr(i) if chr(i) in _KEPT else "'" for i in range(128)}
_UNICODE_MINUS = {0x2212: "-", 0x2013: "-", 0x2014: "-"}
_NOT_KEPT = re.compile(pattern=r"[^A-Za-z0-9. ,'-]|[dgDG]")
# letters and punctuation, except "." and "-", separate numbers
_SEPARATORS = {
    ord(c): " " for c in string.ascii_letters + string.punctuation if c not in ".-"
}
_INTERNAL_DASH = re.compile(pattern=r"(?<=[0-9])-")
_DIGIT = re.compile(pattern=r"[0-9]")
_PACKED = re.compile(pattern=r"(?<![0-9.])[0-9]{4,}")
_BAD_LAT_LETTERS = re.compile(pattern="[abcdefghijklmopqrtuvwxyz]")
_BAD_LON_LETTERS = re.compile(pattern="[abcdfghijklmnopqrstuvxyz]")

_TOO_LONG = 300  # a double overflows with 309 digits
_PACKED_HINT = (
    "\n  degrees, minutes and seconds may be packed together (e.g. DDMMSS):"
    " try the format argument of parse_lat() or parse_lon()"
)
_INVERT_HINT = "\n  check that you did not invert lon and lat"
# skip the frames of this package, so a warning points at the user's call
_PACKAGE_DIR = (os.path.join(os.path.dirname(__file__), ""),)  # "" adds the final "/"
# parzer cuts the warnings of its C++ code at 1000 characters
_MAX_MESSAGE = 1000


# A ContextVar belongs to one thread (or one async task), unlike the global
# warnings filters, so quiet() in one thread never hides warnings in another.
_QUIET = contextvars.ContextVar("parzerpy_quiet", default=False)


class ParzerpyWarning(UserWarning):
    """Category of every warning of parzerpy, to filter them with `warnings`.

    Examples
    --------
    >>> import warnings
    >>> import parzerpy
    >>> with warnings.catch_warnings():
    ...     warnings.simplefilter("ignore", category=parzerpy.ParzerpyWarning)
    ...     parzerpy.parse_lat("abc")
    nan
    """


def _warn(message: str, *, truncate: bool = True) -> None:
    if _QUIET.get():
        return
    if truncate and len(message) > _MAX_MESSAGE:
        message = message[:_MAX_MESSAGE] + " [... truncated]"
    warnings.warn(message, ParzerpyWarning, skip_file_prefixes=_PACKAGE_DIR)


@contextlib.contextmanager
def quiet() -> Iterator[None]:
    """Give no warnings inside the block, in this thread only.

    Examples
    --------
    >>> with quiet():
    ...     convert_lat("abc")
    nan
    """
    token = _QUIET.set(True)
    try:
        yield
    finally:
        _QUIET.reset(token)


def scrub(text: str) -> str:
    r"""Clean one string before parsing (parzer's `pz_scrub`).

    Dashes and minus signs become "-". Anything that is not a letter, digit,
    ".", ",", "'", "-" or space becomes "'", and so do "d" and "g" (degree
    marks). Leading and trailing spaces go.

    Parameters
    ----------
    text : str
        The input string.

    Returns
    -------
    str
        An ASCII string.

    Examples
    --------
    >>> scrub("40° 25´ 5.994\" N")
    "40' 25' 5.994' N"
    """
    if text.isascii():
        text = text.translate(_ASCII_TABLE)
    else:
        text = _NOT_KEPT.sub("'", text.translate(_UNICODE_MINUS))
    return text.strip(" ")


def _packed_hint(text: str) -> str:
    return _PACKED_HINT if _PACKED.search(text) else ""


def _extract_numbers(text: str) -> list[float]:
    text = text.translate(_SEPARATORS)
    if "-" in text:
        text = _INTERNAL_DASH.sub(" ", text)
    tokens = text.split()
    # fast path: every token is a number. A lone "-" or ".", or a number too big
    # for a double (at least 309 digits), takes the slow path below.
    if len(text) < _TOO_LONG:
        try:
            return [float(token) for token in tokens]
        except ValueError:
            pass
    numbers = []
    for token in tokens:
        try:
            number = float(token)
            if math.isinf(number):  # C++ stod throws on a number too big for a double
                raise ValueError(token)
            numbers.append(number)
        except ValueError:
            # a lone "-" or "." is a separator, anything with a digit is a bad number
            if _DIGIT.search(token):
                _warn(f"invalid number, got: {token}")
                return []
    return numbers


def _to_decimal(numbers: list[float], original: str, sign: float) -> float:
    n = len(numbers)
    if n == 0:
        return math.nan
    if n > 3:
        _warn(f"invalid format, more than 3 numeric slots, got: {original}")
        return math.nan
    for x in numbers[1:]:
        if not 0 <= x < 60:
            _warn(
                "minutes or seconds not within 0/60 range, got: "
                f"{original}{_packed_hint(original)}"
            )
            return math.nan
    for x in numbers[:-1]:
        if not x.is_integer():
            _warn(
                "only the last of degrees, minutes, seconds can be decimal, "
                f"got: {original}"
            )
            return math.nan
    result = abs(numbers[0])
    if n >= 2:
        result += numbers[1] / 60.0
    if n == 3:
        result += numbers[2] / 3600.0
    return result * sign


def _convert(
    text: str,
    *,
    letters: str,
    bad_letters: re.Pattern[str],
    lower: float,
    upper: float,
    out_of_range_hint: str,
) -> float:
    text = text.lower()
    if not text:
        return math.nan
    first_digit = _DIGIT.search(text)
    if first_digit is None:
        _warn(f"no digits detected, got: {text}")
        return math.nan
    if bad_letters.search(text):
        _warn(f"invalid direction letter, got: {text}")
        return math.nan
    positive, negative = letters[0], letters[1]
    n_positive, n_negative = text.count(positive), text.count(negative)
    if n_positive + n_negative > 1:
        _warn(f"invalid cardinal direction, got: {text}")
        return math.nan
    letter = positive if n_positive else negative if n_negative else ""
    minus = "-" in text[: first_digit.start()]
    numbers = _extract_numbers(text)
    # `letters` is "ns" or "ew": the first letter is positive, the second negative
    if not letter:
        sign = -1.0 if minus else 1.0
    elif minus and letter == positive:
        _warn(f"minus sign and direction letter disagree, got: {text}")
        return math.nan
    else:
        sign = -1.0 if letter == negative else 1.0
    result = _to_decimal(numbers, text, sign)
    if math.isnan(result) or lower <= result <= upper:
        return result
    hint = _packed_hint(text) or out_of_range_hint
    _warn(f"not within {lower:g}/{upper:g} range, got: {text}{hint}")
    return math.nan


# one text in, one float out; `nan` and a warning if the text is invalid
convert_lat = functools.partial(
    _convert,
    letters="ns",
    bad_letters=_BAD_LAT_LETTERS,
    lower=-90,
    upper=90,
    out_of_range_hint=_INVERT_HINT,
)
convert_lon = functools.partial(
    _convert,
    letters="ew",
    bad_letters=_BAD_LON_LETTERS,
    lower=-180,
    upper=360,
    out_of_range_hint="",
)
