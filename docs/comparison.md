# Comparison with other Python parsers

Date: 2026-12-04. This page will age. Libraries change, so run the scripts
again before you rely on a row.

Every claim in the table comes from a test run. Where a claim is from the
documentation only, it says so.

## Setup

- 35 test inputs (`dev/comparison/inputs.csv` in the repository), each given to
  parzerpy and to 7 other libraries. The `format` column is for parzerpy only.
  The other libraries got the raw text.
- Python 3.13.14, wheels only. Versions: geopy 2.5.0, pygeodesy 26.11.11,
  lat-lon-parser 1.3.1, coordinate-parser 0.1.1, dms2dec 0.1, iso6709 0.1.5.
- We first ran parzer 0.6.1 (R) on the 35 inputs. On 2026-12-07 we ran parzerpy
  on the same inputs (`dev/comparison/run_parzerpy.py`). It gave the same
  numbers and the same `nan` cases on all 35. The parzerpy column is that
  result. The warning texts differ in a few places.
- "Wrong" means a number was returned with no error.
- LatLon23 was not run, because it has no usable wheel. What we know about it is
  from its documentation only: it needs a formatter string, fails when the
  letter touches the number, and its last release was in 2015.

## Results

In the table, "nan" is a `nan` with a warning. Numbers (#) refer to the input rows.

| Capability (rows) | parzerpy | geopy | pygeodesy | lat-lon-parser | coordinate-parser | dms2dec | iso6709 |
|---|---|---|---|---|---|---|---|
| DMS with letter at the end, spaced (#4, 5, 7, 8) | OK, all 4 | error, all 4 | OK on #4, 5, 8; error on `12d13'N` (#7) | OK, all 4 | OK, all 4 | wrong on #4, 5, 8 (-451.6, 40256, 55260.5); OK on #7 | error |
| Letter touching the number, or first (#1 `45N54.2356`, #3, #6 `S45`) | OK | error; #3 read as a pair (45, 4.26): wrong | error | OK | OK | #1 wrong (46.55), #3 wrong (4933.4), #6 OK | error |
| Letter in the middle (#23 `45W54.2356`) | -45.9039, OK | error | error | +45.9039: wrong sign | +45.9039: wrong sign | -46.5544: wrong value | error |
| Spelled out `North 45` (#15) | nan | error | error | 45, OK | 45, OK | 45, OK | error |
| Decimal comma `45,5` (#9) | 45.0833 (D,M), no warning | pair (45, 5) | `parseDMS` error; `parse3llh` pair (45, 5) | 45.5 | 45.5 | 45.0833 | error |
| Decimal minutes with comma (#13 `10°30,12345`) | nan | (30, 105): wrong | error | 10.502 | 10.502 | 13.93: wrong | error |
| Range check, `95N` (#14) | nan | error | 95 by default; error with `clip=90` | 95 | 95 by default; error with `coord_type="latitude"` | 95 | 95.0 accepted |
| Minus sign vs letter (#10 `N -45`) and Unicode minus (#11) | nan; -45.5 | error | error | 45 and +45.5: sign lost | 45 and +45.5: sign lost | 45 and 45.08: wrong | error |
| Malformed (#12 `40.25.30`, #16 `abc`, #17 empty) | nan (empty: nan, no warning) | raises | raises | raises, all 3 | #12 gives 40.75: wrong; raises on the others | #12 gives 40.425: wrong; IndexError on the others | AttributeError |
| Packed digits (#18, 19, 20, 21) | OK with `format`; nan and a hint without | error | `parseDDDMMSS` reads #18, 20 without a format; #21 wrong (4556.99); `parseDMS` gives 4530 and 512839: wrong | error | error | 4530 and 512839: wrong | error |
| Packed pair (#35) | OK with `format` | error | error | error | error | wrong | error |
| Pair, DMS with letters (#25) | OK | OK | `parse3llh` OK | TypeError | error | wrong | error |
| Pair, longitude first with letters (#26 `74.5W, 45.5N`) | OK, swapped to lat/lon | error | `parse3llh` OK, swapped | error | 75.26: wrong | wrong | error |
| Mixed formats in one pair (#27) | OK | error | error | error | 40.89: wrong | wrong | error |
| Plain numbers (#28, #30) | OK | OK | #28 OK with comma; #30 error (`parse3llh`) or 44.26: wrong (`parseDMS`) | error | error | wrong | error |
| Lat out of range (#29 `101.347, 4.9196`) | nan and a hint "valid as a longitude" | range error | `RangeError`; `wrap=True` gives lat -78.65: wrong | error | 101.4: wrong | wrong | error |
| Pair, geopy style (#32) | nan | OK | error | TypeError | error | error | error |
| Altitude (#34, 3 numbers) | nan | (-74.5, 100, alt 0): wrong | `parse3llh` OK only with commas | error | error | wrong | error |
| ISO 6709 (#33) | nan | error | error | error | error | error | OK, with altitude 8850 |
| Vector input | OK, nan per bad value | not tested | not tested | list rejected | list rejected | not tested | not tested |
| Writes coordinates back to text | no | `format_decimal` | not tested | `to_str_deg_min_sec` | no | no | not tested |

## What parzerpy does not do

1. Decimal comma: `45,5` gives 45.0833 with no warning, where lat-lon-parser and coordinate-parser give 45.5. `10°30,12345` gives `nan` where they give 10.502.
2. Spelled-out direction: `North 45` gives `nan`. lat-lon-parser and coordinate-parser read it.
3. Pair forms: geopy-style `N 39°20' 0'' / W 74°35' 0''` (#32), altitude (#34) and ISO 6709 (#33) give `nan`. geopy and iso6709 read them, and `parse3llh` reads altitude when commas are used.
4. Packed digits: pygeodesy's `parseDDDMMSS` reads `4530N` and `512839N` without a format argument. parzerpy gives `nan` until `format` is given.
5. It does not write coordinates back to text. geopy and lat-lon-parser do.

## What only parzerpy did in this test

1. No silent wrong numbers. In the other libraries, wrong values came back with no error for a Unicode minus (#11), `N -45` (#10), a letter in the middle (#23), `40.25.30` (#12), packed digits returned as a raw number (#18 to 21), and mixed pairs (#26, #27). pygeodesy and geopy raise more often than the rest, but still returned wrong numbers on some rows.
2. A format for forms no library read: NMEA `4556.98735` (#21) and the packed pair (#35).
3. Mixed formats in one pair (#27). Only parzerpy read it.
4. Range check by default. pygeodesy and coordinate-parser only check when given `clip` or `coord_type`. lat-lon-parser, dms2dec and iso6709 had no range option in what we called.
5. Vector input with `nan` and a message. Missing values are not exceptions. The two libraries tested with lists reject them.

Not only parzerpy: swapping a longitude-first pair when the letters say so.
pygeodesy `parse3llh` does it too.

## Docs claims we checked

- Confirmed: lat-lon-parser reads spelled-out North and converts back to text
  (`to_str_deg_min_sec`); coordinate-parser reads a decimal comma; pygeodesy
  `parse3llh` swaps lat and lon when letters say so; `parseDDDMMSS` reads packed
  digits when a hemisphere letter is given.
- Not confirmed: geopy altitude (`45.5 -74.5 100` gave (-74.5, 100, alt 0)) and
  a geopy 256-character limit (a 300-character string gave "unknown format").
- Not tested, docs only: coordinate-parser maritime formats, "no dependencies"
  of lat-lon-parser, release dates of dms2dec and iso6709, all of LatLon23.
