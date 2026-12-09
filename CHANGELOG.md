# Changelog

All notable changes to this project are written here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project follows [Semantic Versioning](https://semver.org/).

## Unreleased

First release (0.1.0). parzerpy is a pure Python port of the R package
[parzer](https://github.com/ropensci/parzer) 0.6.2. It has no dependencies.
The tests compare it with parzer 0.6.2 on reference data made in R.

### Added

- `parse_lat()` and `parse_lon()`: parse messy latitudes and longitudes into
  decimal degrees. One value gives a `float`, an iterable gives a `list`.
  Invalid values give `nan` and a warning.
- The keyword-only `format` argument of `parse_lat()` and `parse_lon()`, for
  packed digits such as ICAO `"512839N"` (`"DDMMSSH"`) or NMEA `"4556.98735"`
  (`"DDMM.mmmmm"`). Several patterns can be given.
- `parse_llstr()`: parse a string that holds both latitude and longitude, with
  the keyword-only `order` argument (`"auto"`, `"lat_lon"`, `"lon_lat"`) and the
  keyword-only `format` argument, where one pattern describes the whole string
  (for example `"DDMMSSH DDDMMSSH"`).
- `parse_lon_lat()`: parse a longitude and a latitude together, with the
  `lon_format` and `lat_format` arguments.
- `parse_hemisphere()`: get the hemisphere from longitude and latitude.
- `parse_parts_lat()` and `parse_parts_lon()`: split a coordinate into degree,
  minute and second.
- `pz_degree()`, `pz_minute()` and `pz_second()`: read one part of a coordinate.
- `ParzerpyWarning`, the category of every warning of the package (a subclass of
  `UserWarning`), to filter them with `warnings`.
- `pandas.NA`, `pandas.NaT` and `decimal.Decimal` are read as missing values and
  numbers.
- Type hints (`py.typed`). The return type follows the input: one value gives
  `float`, an iterable gives `list[float]` (`@overload`). `mypy --strict` checks
  the package and `tests/typing_examples.py` in the CI.

### Differences from parzer 0.6.2

The full list, with the reasons, is in [DECISIONS.md](DECISIONS.md). The main
points:

- Results are plain `dict` objects, not data frames. `pandas.DataFrame(result)`
  makes the R-like table.
- A missing integer is `nan`, because Python integers cannot be missing.
- Some arguments are keyword-only (`format`, `order`), and a few have other
  names (`llstr` and `text` instead of `str`).
- Errors about arguments are Python types (`TypeError`, `ValueError`).
- `parse_parts_lat()` and `parse_parts_lon()` accept numbers, as `parse_lat()` does.
- Regular expressions use Python's `re`. White space in formats is the ASCII
  class, as in R.
- Not ported: the `pz` class, `pz_d()`, `pz_m()`, `pz_s()`, `print.pz()` and the
  operators on them.
