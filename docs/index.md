# parzerpy

parzerpy parses messy geographic coordinates into decimal degrees. It is a pure
Python port of the R package [parzer](https://github.com/ropensci/parzer) and
has no dependencies.

```pycon
>>> import parzerpy
>>> parzerpy.parse_lat(["45N54.2356", "40.123°", "N45 04.25764", 12])
[45.90392666666666, 40.123, 45.070960666666664, 12.0]
>>> parzerpy.parse_lon("45W54.2356")
-45.90392666666666
>>> parzerpy.parse_llstr("W74.5, N45.5")
{'lat': 45.5, 'lon': -74.5}

```

A value that cannot be read gives `nan` and a warning, and one bad value does not
stop the others. Text with more than one possible meaning gets the reading of parzer:
`45,5` is 45° 5′ (45.0833), not 45.5.

## Statement of need

Coordinates in papers, field notes and old databases come in many forms:
`45°30'N`, `N 45 30 36`, `74.5W, 45.5N`, `4530N`. Most parsers handle some of
them, and some return a wrong number with no error. We ran 35 test inputs
through parzerpy and 6 other Python libraries (see
[Comparison](comparison.md) for the table, versions and date). What parzerpy
does that the others did not do in this test:

- On these 35 inputs it gave no silent wrong numbers. Wrong values came back
  without an error from other libraries for a Unicode minus, `N -45`, a letter in the middle
  (`45W54.2356`), `40.25.30`, packed digits and mixed pairs.
- It reads packed and fixed layouts with the `format` argument, such as NMEA
  (`4556.98735`) and packed pairs (`512839N0002741W`). No other library read
  them.
- It reads two different layouts in one pair, such as `40.123°; 45W54.2356`.
- It checks the range by default. Two libraries check it only when asked, and
  three had no range option in what we called.
- It takes a list with bad values and returns `nan` for them, with a message.
  The two libraries we tested with lists rejected them.

It also has limits. It does not read spelled-out directions (`North 45`),
altitude, ISO 6709 or geopy-style pairs, and it does not write coordinates back
to text. See [Comparison](comparison.md).

## Install

```bash
pip install parzerpy
```

or, in a uv project:

```bash
uv add parzerpy
```

parzerpy needs Python 3.13 or newer.

## Credit

parzerpy is a port of [parzer](https://github.com/ropensci/parzer), an
[rOpenSci](https://ropensci.org) package. parzer was created by Scott
Chamberlain. Alban Sagouis maintains it and this port. The results of
parzerpy are tested against the results of parzer 0.6.2. See
[Differences from the R package](differences-from-r.md) for what is not the same.

```{toctree}
:maxdepth: 2
:hidden:

quickstart
formats
differences-from-r
comparison
api
contributing
CODE_OF_CONDUCT
DECISIONS
changelog
```
