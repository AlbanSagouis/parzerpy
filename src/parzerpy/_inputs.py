"""Checks shared by the functions that take a longitude and a latitude."""

from parzerpy import _parse


def _texts(x: object, *, name: str) -> tuple[list[str], bool]:
    """Scrubbed text of each value of `x`, and whether `x` was one value."""
    # _parse._parse() checks the types and scrubs: "str" as the converter keeps the text
    texts = _parse._parse(x, name=name, convert=str)
    return ([texts], True) if isinstance(texts, str) else (texts, False)


def _lint_inputs(lon: object, lat: object) -> tuple[list[str], list[str], bool]:
    """Parzer's `lint_inputs()`: check types and lengths, return scrubbed texts.

    Returns
    -------
    tuple
        The longitudes, the latitudes (both as lists of scrubbed text), and
        whether both inputs were single values.

    Raises
    ------
    TypeError
        If a value is not text, a number or None.
    ValueError
        If `lon` and `lat` do not have the same length (one value counts as 1).
    """
    lons, lon_is_one = _texts(lon, name="lon")
    lats, lat_is_one = _texts(lat, name="lat")
    if len(lons) != len(lats):
        raise ValueError("lon and lat must have the same length")
    return lons, lats, lon_is_one and lat_is_one
