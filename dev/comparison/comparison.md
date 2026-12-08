# parzer vs Python coordinate parsers: tested comparison

> **Note (2026-12-08):** this research page was written for parzer 0.6.1. parzer 0.6.2
> fixed the `74E54` problem below (`parse_lon("74E54")` gives 74.9; `74E5423` still gives
> NA, with another message). `results_parzer.csv` was run again with 0.6.2 and parzerpy
> matches it on all 35 inputs. The comparison for readers is
> [`docs/comparison.md`](../../docs/comparison.md).

Date: 2026-12-04. Every claim below comes from a test run unless it says "docs only".

## Setup

- parzer 0.6.1 (R, renv-pinned). Script: `run_parzer.R`, results: `results_parzer.csv`.
- Python 3.13.14, wheels only. Script: `run_python.py` (35 rows x 8 parsers, results: `results_python.csv`) and `run_python_extra.py` (35 extra calls in each library's documented form).
- Versions: geopy 2.5.0, pygeodesy 26.11.11, lat-lon-parser 1.3.1, coordinate-parser 0.1.1, dms2dec 0.1, iso6709 0.1.5.
- LatLon23 has no wheel (only 1.0.7, no usable wheel). It was not run. Everything about it is docs only: needs a formatter string, fails when the letter touches the number, last release 2015, scalar.
- Inputs: `inputs.csv` (35 rows, ids used as # below). The `format` column is for parzer only. Python libraries got the raw input.
- "Wrong" means a number was returned with no error.
- pandas is not in the venv, so the scripts use the standard `csv` module.

## Result table

| Capability (rows) | parzer 0.6.1 | geopy | pygeodesy | lat-lon-parser | coordinate-parser | dms2dec | iso6709 |
|---|---|---|---|---|---|---|---|
| DMS with letter at the end, spaced (#4, 5, 7, 8) | OK, all 4 | error, all 4 | OK on #4, 5, 8; error on `12d13'N` (#7) | OK, all 4 | OK, all 4 | wrong on #4, 5, 8 (-451.6, 40256, 55260.5); OK on #7 | error |
| Letter touching the number, or first (#1 `45N54.2356`, #3, #6 `S45`) | OK | error; #3 read as a pair (45, 4.26): wrong | error | OK | OK | #1 wrong (46.55), #3 wrong (4933.4), #6 OK | error |
| Letter in the middle (#23 `45W54.2356`) | -45.9039, OK | error | error | +45.9039: wrong sign | +45.9039: wrong sign | -46.5544: wrong value | error |
| Spelled out `North 45` (#15) | NA + warning | error | error | 45, OK | 45, OK | 45, OK | error |
| Decimal comma `45,5` (#9) | 45.0833 (D,M), no warning | pair (45, 5) | `parseDMS` error; `parse3llh` pair (45, 5) | 45.5 | 45.5 | 45.0833 | error |
| Decimal minutes with comma (#13 `10°30,12345`) | NA + warning | (30, 105): wrong | error | 10.502 | 10.502 | 13.93: wrong | error |
| Range check, `95N` (#14) | NA + warning | error | 95 by default; error with `clip=90` | 95 | 95 by default; error with `coord_type="latitude"` | 95 | 95.0 accepted |
| Minus sign vs letter (#10 `N -45`) and Unicode minus (#11) | NA + warning; -45.5 | error | error | 45 and +45.5: sign lost | 45 and +45.5: sign lost | 45 and 45.08: wrong | error |
| Malformed (#12 `40.25.30`, #16 `abc`, #17 empty) | NA + warning (empty: NA, no warning) | raises | raises | raises, all 3 | #12 gives 40.75: wrong; raises on the others | #12 gives 40.425: wrong; IndexError on the others | AttributeError |
| Packed digits (#18, 19, 20, 21) | OK with `format`; NA + hint without | error | `parseDDDMMSS` reads #18, 20 without a format; #21 wrong (4556.99); `parseDMS` gives 4530 and 512839: wrong | error | error | 4530 and 512839: wrong | error |
| Packed pair (#35) | OK with `format` | error | error | error | error | wrong | error |
| Pair, DMS with letters (#25) | OK | OK | `parse3llh` OK | TypeError | error | wrong | error |
| Pair, longitude first with letters (#26 `74.5W, 45.5N`) | OK, swapped to lat/lon | error | `parse3llh` OK, swapped | error | 75.26: wrong | wrong | error |
| Mixed formats in one pair (#27) | OK | error | error | error | 40.89: wrong | wrong | error |
| Plain numbers (#28, #30) | OK | OK | #28 OK with comma; #30 error (`parse3llh`) or 44.26: wrong (`parseDMS`) | error | error | wrong | error |
| Lat out of range (#29 `101.347, 4.9196`) | NA + hint "valid as a longitude" | range error | `RangeError`; `wrap=True` gives lat -78.65: wrong | error | 101.4: wrong | wrong | error |
| Pair, geopy style (#32) | NA | OK | error | TypeError | error | error | error |
| Altitude (#34, 3 numbers) | NA | (-74.5, 100, alt 0): wrong | `parse3llh` OK only with commas | error | error | wrong | error |
| ISO 6709 (#33) | NA | error | error | error | error | error | OK, with altitude 8850 |
| Vector input | OK, NA per bad value | not tested | not tested | list rejected | list rejected | not tested | not tested |
| Writes coordinates back to text | no (13 exports, none write) | `format_decimal` | not tested | `to_str_deg_min_sec` | no | no | not tested |

## Gaps in parzer (tested)

1. Decimal comma: `45,5` gives 45.0833 with no warning, where lat-lon-parser and coordinate-parser give 45.5. `10°30,12345` gives NA where they give 10.502.
2. Spelled-out direction: `North 45` gives NA. lat-lon-parser and coordinate-parser read it.
3. Pair forms: geopy-style `N 39°20' 0'' / W 74°35' 0''` (#32), altitude (#34) and ISO 6709 (#33) give NA. geopy and iso6709 read them, and `parse3llh` reads altitude when commas are used.
4. Packed digits: pygeodesy's `parseDDDMMSS` reads `4530N` and `512839N` without a format argument. parzer returns NA until `format` is given.
5. No function writes coordinates back to text. geopy and lat-lon-parser do.
6. Bug: `74E54` and `74E5423` give NA while the W versions behave correctly. See the next section.

## Parzer-only strengths (tested)

1. No silent wrong numbers. In the other libraries, wrong values came back with no error for: a Unicode minus (#11), `N -45` (#10), a letter in the middle (#23), `40.25.30` (#12), packed digits returned as a raw number (#18 to 21), and mixed pairs (#26, #27). pygeodesy and geopy raise more often than the rest, but still return wrong numbers on some rows.
2. Formats for forms no library read: NMEA `4556.98735` (#21) and the packed pair (#35).
3. Mixed formats in one pair (#27). Only parzer read it.
4. Range check by default. pygeodesy and coordinate-parser only check when given `clip` or `coord_type`. lat-lon-parser, dms2dec and iso6709 had no range option in what was called.
5. Vector input with NA and a message. Missing values are not exceptions. The two Python libraries tested with lists reject them.
6. Not parzer-only: swapping a longitude-first pair when letters say so. pygeodesy `parse3llh` does it too.

## Docs claims that failed or stayed open

- "One summary warning per bad row" is wrong as stated. With 3 bad values in one `parse_lat()` call, parzer gave 3 warnings, one per bad value. A single list-style warning comes from the `format` route (NEWS, and seen once with one bad value).
- geopy altitude: not confirmed. `45.5 -74.5 100` returned (-74.5, 100, alt 0). `41.5,-81.0,12` returned (-81.0, 12.0).
- geopy 256-character limit: not confirmed. A 300-character string raised "unknown format", not a length error.
- coordinate-parser decimal comma: confirmed (45.5, also with `coord_type="latitude"`).
- lat-lon-parser spelled-out North: confirmed. Converts both ways: confirmed (`to_str_deg_min_sec`).
- pygeodesy `parse3llh` swaps lat and lon when letters say so: confirmed. `parseDDDMMSS` reads packed digits: confirmed for hemisphere-letter cases.
- Docs only, not tested: coordinate-parser maritime formats, lat-lon-parser "no dependencies", dms2dec and iso6709 release dates, all of LatLon23.

## parzer bug: E hemisphere letter read as an exponent

Reproduced on 0.6.1:

| Input | Result | Reason |
|---|---|---|
| `parse_lon("74W54")` | -74.9 | OK |
| `parse_lon("74E54")` | NA, "invalid characters" | bug |
| `parse_lon("74E54.5")` | 74.90833 | OK (the dot breaks the pattern) |
| `parse_lon("74W5423")` | NA, "minutes or seconds not within 0/60 range", hint to use `format` | by design (packed digits need `format`) |
| `parse_lon("74E5423")` | NA, "invalid characters" | same bug, misleading message |
| `parse_lon("74E5423", format = "DDHMMSS")` | 74.9064 | works, not part of the bug |

Cause: `has_e_with_trailing_numbers()` in `src/latlong.cpp` (about lines 153 to 164). It rejects exponents such as `-45.23232e24` and is described as the regex `[0-9]+e[0-9]+$`. After lowercasing, `74e54` matches. The 0.4.4 NEWS says `74E5423` was fixed; that fix appears lost in the 0.5.0 rewrite (0.4.4 not tested). Existing tests only cover `45e2` and `-45.23232e24` (`test-parse_lon.R:195`), nothing with an E hemisphere letter. Not fixed here (parzer was read-only in this work).

## PyGeodesy observations (possible issue, not reported)

Tested on pygeodesy 26.11.11, `parseDMS` with default options:

| Input | Result |
|---|---|
| `74E5423` | `inf` |
| `74E5423N` | `inf` (trailing hemisphere letter is accepted, still `inf`) |
| `74E54` | `7.4e+55` |
| `74E5` | `7400000.0` |
| `45e2` | `4500.0` |
| `74W54` | ParseError (suffix letters only valid at the end) |
| `45.5 -74.5` | `44.25833` (the `-74.5` is taken as negative minutes) |
| `95N` with `clip=90` | RangeError (OK) |

Reading: Python's `float()` accepts exponents, so `74E5423` becomes a float with no error. The docs say the function is "very flexible" and `clip` defaults to 0 (no limit), so this is arguably by design. The case for an issue is modest: a function that parses a latitude or longitude can return `inf` or `7.4e+55`, and negative minutes are accepted. No matching issue was found with a GitHub search on "parseDMS" and on "exponent OR inf OR nan" (the search can miss things). The repo had 2 open issues and its last push was 2026-11-10.
