# parzerpy

[![tests](https://github.com/AlbanSagouis/parzerpy/actions/workflows/tests.yml/badge.svg)](https://github.com/AlbanSagouis/parzerpy/actions/workflows/tests.yml)
[![docs](https://github.com/AlbanSagouis/parzerpy/actions/workflows/docs.yml/badge.svg)](https://albansagouis.github.io/parzerpy/)
[![PyPI](https://img.shields.io/pypi/v/parzerpy)](https://pypi.org/project/parzerpy/)
[![Python versions](https://img.shields.io/pypi/pyversions/parzerpy)](https://pypi.org/project/parzerpy/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/AlbanSagouis/parzerpy/blob/main/LICENSE)

Parse messy geographic coordinates into decimal degrees.

```python
>>> import parzerpy
>>> parzerpy.parse_lat("40d 25' 6\" N")
40.41833333333333
>>> parzerpy.parse_lon("74W54")
-74.9

```

`parzerpy` is a Python port of the R package
[parzer](https://github.com/ropensci/parzer) (rOpenSci). It gives the same results
as parzer 0.6.2, and the tests check this on about 5,000 cases.

## Why parzerpy

Coordinates in real data come in many forms: `45°30'N`, `N 45 30 36`, `45W54.2356`,
`4556.98735`. Other Python parsers read some of these forms and return a wrong
number for others, without an error. In our tests of six other libraries
(see the [comparison](https://albansagouis.github.io/parzerpy/comparison.html)), `parzerpy` was the only one that:

- returned no wrong number for the 35 inputs we tried: it gives `nan` and a warning
  instead. It reads text the way parzer does, so an input that is unclear gets one
  reading: `45,5` is 45° 5′ (45.0833), not 45.5,
- read a hemisphere letter in the middle of the number (`45W54.2356`) with the right sign,
- read NMEA coordinates (`4556.98735`) and packed pairs, when you give a `format`,
- read a pair where one value is in degrees, minutes and seconds and the other is not.

Other libraries read forms that `parzerpy` does not (for example `North 45`, ISO 6709).
The comparison lists them too.

## Install

```sh
pip install parzerpy
# or
uv add parzerpy
```

Python 3.13 or newer. There are no dependencies.

## Use

One value in gives one `float` out. A list, tuple or array in gives a `list`.
A value that cannot be read gives `nan` and a warning, so a column of numbers stays
a column of numbers.

```python
>>> parzerpy.parse_lat(["45.5", "N 45 30", "S45", "abc"])   # warns about "abc"
[45.5, 45.5, -45.0, nan]
>>> parzerpy.parse_lon_lat(lon=["45W54.2356", "181"], lat=["40.123", "N45 04.25764"])
{'lon': [-45.90392666666666, 181.0], 'lat': [40.123, 45.070960666666664]}
>>> parzerpy.parse_llstr("N 4.9196, E 101.347")
{'lat': 4.9196, 'lon': 101.347}
>>> parzerpy.parse_hemisphere(lon=[-74.5, 10], lat=[45, -3])
['NW', 'SE']
>>> parzerpy.parse_lat("512839N", format="DDMMSSH")        # packed digits
51.4775

```

Results with several values are dicts of lists, so `pandas.DataFrame(result)` gives a
data frame (pandas is not needed to use `parzerpy`). See the
[documentation](https://albansagouis.github.io/parzerpy/) for all functions, the
`format` argument, and the
[differences from the R package](https://github.com/AlbanSagouis/parzerpy/blob/main/DECISIONS.md).

## Performance

Pure Python, about 2 seconds for one million strings on a laptop
([`dev/benchmark.py`](https://github.com/AlbanSagouis/parzerpy/blob/main/dev/benchmark.py)). The R package, which uses C++, takes about 0.5 seconds.

## Credit

Port of [parzer](https://github.com/ropensci/parzer) by Scott Chamberlain and
Alban Sagouis. The C++ core of parzer was inspired by code from Jeffrey Bogan. See
[CITATION.cff](https://github.com/AlbanSagouis/parzerpy/blob/main/CITATION.cff) for how to cite.

## Funding

The German Centre for Integrative Biodiversity Research (iDiv) Halle-Jena-Leipzig
([ROR 01jty7g66](https://ror.org/01jty7g66)) funds this work, as it funds the R package
parzer. rOpenSci ([ROR 019jywm96](https://ror.org/019jywm96)) supports parzer.

## Contributing and licence

See [CONTRIBUTING.md](https://github.com/AlbanSagouis/parzerpy/blob/main/CONTRIBUTING.md) and the
[code of conduct](https://github.com/AlbanSagouis/parzerpy/blob/main/CODE_OF_CONDUCT.md). MIT licence, see [LICENSE](https://github.com/AlbanSagouis/parzerpy/blob/main/LICENSE).
