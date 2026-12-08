# Quickstart

This page follows the vignettes of the R package parzer, in Python.
Every output below is the real output.

```pycon
>>> import warnings
>>> import parzerpy

```

## Latitudes

```pycon
>>> parzerpy.parse_lat("45N54.2356")
45.90392666666666
>>> parzerpy.parse_lat("-45.98739874")
-45.98739874
>>> parzerpy.parse_lat("N45 04.25764")
45.070960666666664

```

A list in gives a list out. Numbers and text can be mixed.

```pycon
>>> parzerpy.parse_lat(["40.123°", "40.123N", "11.89", 12, "N45 04.25764"])
[40.123, 40.123, 11.89, 12.0, 45.070960666666664]

```

## Longitudes

```pycon
>>> parzerpy.parse_lon("45W54.2356")
-45.90392666666666
>>> parzerpy.parse_lon(["74.123W", "W45 04.25764", 45.234234])
[-74.123, -45.070960666666664, 45.234234]

```

## Bad values: nan and a warning

A value that cannot be parsed gives `nan` and a `UserWarning`. The other
values are not affected. `None`, `nan` and an empty string give `nan`
without a warning.

```pycon
>>> with warnings.catch_warnings(record=True) as caught:
...     warnings.simplefilter("always")
...     parzerpy.parse_lat(["40.123°", "40.123N74.123W", "191.89", 12])
[40.123, nan, nan, 12.0]
>>> for warning in caught:
...     print(warning.message)
invalid direction letter, got: 40.123n74.123w
not within -90/90 range, got: 191.89
  check that you did not invert lon and lat
>>> parzerpy.parse_lat([None, ""])
[nan, nan]

```

Python warnings are controlled with the `warnings` module. To stop on the first
bad value, turn warnings into errors:

```pycon
>>> with warnings.catch_warnings():
...     warnings.simplefilter("error")
...     parzerpy.parse_lon("361")
Traceback (most recent call last):
    ...
parzerpy.ParzerpyWarning: not within -180/360 range, got: 361

```

## Longitudes and latitudes together

`parse_lon_lat` takes two lists of the same length. The result is a dict.

```pycon
>>> lons = ["45W54.2356", "181", 45, 45.234234, "-45.98739874"]
>>> lats = ["40.123°", "40.123N", 40, 12, "N45 04.25764"]
>>> parzerpy.parse_lon_lat(lons, lats)
{'lon': [-45.90392666666666, 181.0, 45.0, 45.234234, -45.98739874], 'lat': [40.123, 40.123, 40.0, 12.0, 45.070960666666664]}

```

## Both in one string

`parse_llstr` cuts each string at its comma, or at its space if there is no
comma. The result always has `lat` first.

```pycon
>>> strings = ["40.123°, 45W54.2356", "N40.123 E181.456", "40, 45", "12.9786 45.234234"]
>>> parzerpy.parse_llstr(strings)
{'lat': [40.123, 40.123, 40.0, 12.9786], 'lon': [-45.90392666666666, 181.456, 45.0, 45.234234]}

```

When the longitude comes first, the direction letters tell parzerpy. Without
letters, use `order`.

```pycon
>>> parzerpy.parse_llstr("W74.5, N45.5")
{'lat': 45.5, 'lon': -74.5}
>>> parzerpy.parse_llstr("-74.5, 45.5", order="lon_lat")
{'lat': 45.5, 'lon': -74.5}

```

## Packed digits: the format argument

Some values have no separator, as in `4530N`. Say how they are written with
`format`. See [Formats](formats.md).

```pycon
>>> parzerpy.parse_lat(["4530N", "512839N"], format=["DDMMH", "DDMMSSH"])
[45.5, 51.4775]
>>> parzerpy.parse_llstr("512839N 0002741W", format="DDMMSSH DDDMMSSH")
{'lat': 51.4775, 'lon': -0.4613888888888889}

```

## Degrees, minutes and seconds

`parse_parts_lat` and `parse_parts_lon` give the three parts. The sign is in
the degrees. The seconds are a float, so you may see a rounding error in the
last digits.

```pycon
>>> parzerpy.parse_parts_lon("-74.6411133")
{'degree': -74, 'minute': 38, 'second': 28.007880000002494}
>>> parzerpy.parse_parts_lon(["40.123W", "12"])
{'degree': [-40, 12], 'minute': [7, 0], 'second': [22.799999999991194, 0.0]}

```

`pz_degree`, `pz_minute` and `pz_second` give one part. Use `lat=` or `lon=`.

```pycon
>>> coords = [45.23323, "40:25:6N"]
>>> parzerpy.pz_degree(lat=coords)
[45, 40]
>>> parzerpy.pz_minute(lat=coords)
[13, 25]
>>> [round(x, ndigits=3) for x in parzerpy.pz_second(lat=coords)]
[59.628, 6.0]

```

## Hemisphere

```pycon
>>> parzerpy.parse_hemisphere("74.123E", "45N54.2356")
'NE'
>>> parzerpy.parse_hemisphere(["-120", "120"], ["40.4183318", "-40.4183318"])
['NW', 'SE']

```

## Use with pandas

pandas is not a dependency of parzerpy. If you have it, the dict results make a
table. This block is not run in the tests.

```python
import pandas
import parzerpy

lats = ["46.4183", "46.4383° N", '46° 27´ 5.4" N', "N46°24’4.333"]
lons = ["25.7391", "E25°34’6.4533", "25.8391° E", "E25°34’4.333"]

table = pandas.DataFrame(parzerpy.parse_lon_lat(lons, lats))
table["color"] = ["blue", "yellow", "red", "yellow"]
print(table)
```

```text
         lon        lat   color
0  25.739100  46.418300    blue
1  25.568459  46.438300  yellow
2  25.839100  46.451500     red
3  25.567870  46.401204  yellow
```
