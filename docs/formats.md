# Formats

By default, parzerpy finds the degrees, minutes and seconds by itself. When
digits are packed with no separator (`4530N`), it cannot. Then you give a
`format` that says how the value is written.

`parse_lat`, `parse_lon` and `parse_llstr` take `format`. `parse_lon_lat`
takes `lon_format` and `lat_format`. It is a keyword-only argument. The full
rules are in the Notes of {py:func}`parzerpy.parse_lat`.

```pycon
>>> import parzerpy
>>> parzerpy.parse_lon("0002741W")  # no format: nan (and a warning)
nan
>>> parzerpy.parse_lon("0002741W", format="DDDMMSSH")
-0.4613888888888889

```

## The letters

| Letter | Meaning |
|---|---|
| `D`, `M`, `S` | digits of the degrees, minutes, seconds. The number of letters is the exact number of digits: `DD` is 2 digits, `DDD` is 3. |
| `d`, `m`, `s` | decimal digits of the last unit. `DDMMmmm` has 3 decimal digits and no decimal point in the value. `DDMM.m` has a decimal point and any number of digits. |
| `H` | the direction letter (N or S for a latitude, E or W for a longitude). At the start, in the middle or at the end, but only once. |
| space | one or more spaces |
| other characters | must be in the value exactly as in the format: `°`, `'`, `:` |

`D` is required. `M` and `S` are optional, and `S` needs `M`. A sign can
always come before the degrees.

```pycon
>>> parzerpy.parse_lat("N455698735", format="HDDMMmmmmm")
45.94978916666667
>>> parzerpy.parse_lat("45:30:06", format="DD:MM:SS")
45.501666666666665
>>> parzerpy.parse_lat("45 30 N", format="DD MM H")
45.5
>>> parzerpy.parse_lat("-45S", format="DDH")
-45.0

```

## Several formats

With a list, each value is read with the first format that matches. This is how
you handle values without leading zeros.

```pycon
>>> parzerpy.parse_lat(["4530", "45 30", "N4530"], format=["DDMM", "DD MM", "HDDMM"])
[45.5, 45.5, 45.5]
>>> parzerpy.parse_lat(["45", "5"], format=["DD", "D"])
[45.0, 5.0]

```

## Real layouts

ICAO packs degrees, minutes and seconds, and gives the longitude 3 digits of degrees.
NMEA gives degrees and decimal minutes.

```pycon
>>> parzerpy.parse_lat("512839N", format="DDMMSSH")  # ICAO
51.4775
>>> parzerpy.parse_lat("4556.98735", format="DDMM.mmmmm")  # NMEA
45.94978916666667
>>> parzerpy.parse_lon("12311.12W", format="DDDMM.mmH")
-123.18533333333333

```

## Pairs

For `parse_llstr`, write the two halves one after the other. A separator
(a space, a comma or another character) is allowed, and the format is cut where
the second block of D letters starts. Each half is read on its own, so one bad
half does not change the other.

```pycon
>>> parzerpy.parse_llstr("512839N 0002741W", format="DDMMSSH DDDMMSSH")
{'lat': 51.4775, 'lon': -0.4613888888888889}
>>> parzerpy.parse_llstr("4916.45N, 12311.12W", format="DDMM.mmH, DDDMM.mmH")
{'lat': 49.274166666666666, 'lon': -123.18533333333333}

```

The halves must be in the order of the text. The number of D letters does not
tell latitude from longitude, but the letters N, S, E and W do. To read both
orders, give two formats:

```pycon
>>> parzerpy.parse_llstr(
...     ["4530N 07430W", "07430W 4530N"], format=["DDMMH DDDMMH", "DDDMMH DDMMH"]
... )
{'lat': [45.5, 45.5], 'lon': [-74.5, -74.5]}

```

An `H` between the two halves belongs to the first half, unless the first half
has its own `H` before its digits: `"DD HDDD"` puts the letter after the
latitude, `"DDH HDDD"` and `"HDD HDDD"` give each half its own letter.

## Things to know

- A sign written in the format takes the place of the sign of the value:
  `parse_lon("-074.5", format="-DDD.d")` gives 74.5. The same happens in parzer.
  Leave the sign out of the format, so that the value keeps its own.
- A format that starts or ends with a space never matches, because the values are
  trimmed before they are read. This is how parzer behaves too.

- A value that does not match any format is `nan`. The values that failed are
  listed in one warning for the call, with the reason for each. They are not
  read again without a format.

```pycon
>>> import warnings
>>> with warnings.catch_warnings(record=True) as caught:
...     warnings.simplefilter("always")
...     parzerpy.parse_lat(["-45N", "4575"], format=["DDH", "DDMM"])
[nan, nan]
>>> print(caught[0].message)
NA for 2 value(s) that could not be read with `format`:
  "-45N": minus sign and direction letter disagree
  "4575": minutes or seconds not within 0/60 range

```

- A number is turned into text first, so it loses its leading zeros. Give
  such values as text.

```pycon
>>> parzerpy.parse_lon(2741, format="DDDMMSS")
nan
>>> parzerpy.parse_lon("0002741", format="DDDMMSS")
0.4613888888888889

```

- A format that cannot work, such as `"MMDD"`, raises a `ValueError`.
