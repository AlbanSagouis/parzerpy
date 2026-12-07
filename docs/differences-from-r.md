# Differences from the R package

parzerpy follows parzer 0.6.2. The numbers, the `nan` cases and the warning
texts are tested against results made by parzer 0.6.2 in R. What differs comes
from the language, and is listed here. The full list with the reasons is in
[DECISIONS.md](DECISIONS.md).

## Results

- **Dicts, not data frames.** `parse_lon_lat` gives `{"lon": ..., "lat": ...}`,
  `parse_llstr` gives `{"lat": ..., "lon": ...}`, and `parse_parts_lat` and
  `parse_parts_lon` give `{"degree": ..., "minute": ..., "second": ...}`. The
  R names are `deg`, `min` and `sec`. One value in gives plain numbers, a list
  in gives lists. `pandas.DataFrame(result)` makes the R-like table. parzerpy
  has no dependency, so it does not build one.
- **`nan` for missing values.** R has `NA`. A Python `int` cannot be missing,
  so a failed value gives `nan` in all three parts of `parse_parts_*`. Test with
  `math.isnan`.
- **One value is a `float`, an iterable is a `list`** (R: a numeric vector).

## Arguments

- Arguments after the data are keyword-only: `format`, `order`,
  `lon_format`, `lat_format`. In R `format` can be the second positional
  argument.
- `parse_llstr` calls its first argument `llstr` (R: `str`). `order` must be
  exactly `"auto"`, `"lat_lon"` or `"lon_lat"`. R also accepts a partial name.
- `parse_parts_lat` and `parse_parts_lon` accept numbers, as `parse_lat` does.
  In R they only accept text. Their argument is `lat` or `lon`.
- `pz_degree(lon=None, *, lat=None)`: `lat` is keyword-only. `None` means "not
  given", as `NULL` in R, so give a missing value as `math.nan`.

## Errors

A wrong argument raises a Python error with the R message: `TypeError` for a
wrong type (`format` is not text, `parse_llstr` gets a number) and `ValueError`
for a wrong value (a bad `order`, a pattern that cannot work, `lon` and `lat`
of different length). Bad coordinate values never raise: they give `nan` and a
`UserWarning`.

## Not ported

- The `pz` class and `pz_d`, `pz_m`, `pz_s`, with their print method and
  operators. They only carry a unit on a bare number. `pz_degree`, `pz_minute`
  and `pz_second` are ported.
- The checks of text encoding marked "bytes" or "latin1". A Python `str` has no
  such mark. `bytes` are a `TypeError`.

## Small differences

- **Regular expressions.** R uses PCRE, parzerpy uses Python `re` with the same
  patterns. White space is the ASCII set, as in R, so a no-break space is not a
  space in a `format`.
- **Escaped text in warnings.** The values in a `format` warning are escaped as
  R's `encodeString()` does. A very new Unicode character may be escaped by R
  and not by Python, because the tables differ.
- **Thread safety.** `parse_llstr` mutes warnings for a moment with
  `warnings.catch_warnings`, which is not thread-safe. It only runs for rows
  where the latitude failed and has no direction letter.
- **Speed.** Python loops over the values. 100,000 values take about 0.2 to 0.3 s.

## Python version

parzerpy needs Python 3.13 or newer and is tested on 3.13 and 3.14.
