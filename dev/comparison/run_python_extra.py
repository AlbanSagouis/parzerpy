"""Second-round checks: each library called in its own documented form."""

import warnings

import coordinate_parser
import geopy.point
import iso6709
import lat_lon_parser
import pygeodesy

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    import dms2dec.dms_convert

MINUS = chr(0x2212)  # Unicode minus sign


def _geopy_lla(text):
    p = geopy.point.Point(text)
    return p.latitude, p.longitude, p.altitude


def _iso(text, *, alt=False):
    loc = iso6709.Location(text)
    out = (loc.lat.decimal, loc.lng.decimal)
    return out + (loc.alt,) if alt else out


CASES = {
    "coordinate_parser lat 95N": lambda: coordinate_parser.parse_coordinate(
        "95N", coord_type="latitude"
    ),
    "coordinate_parser lon 181E": lambda: coordinate_parser.parse_coordinate(
        "181E", coord_type="longitude"
    ),
    "coordinate_parser lat 45.5 (ok)": lambda: coordinate_parser.parse_coordinate(
        "45.5", coord_type="latitude"
    ),
    "coordinate_parser lat '45,5'": lambda: coordinate_parser.parse_coordinate(
        "45,5", coord_type="latitude"
    ),
    "coordinate_parser 74E5423 lon": lambda: coordinate_parser.parse_coordinate(
        "74E5423", coord_type="longitude"
    ),
    "pygeodesy parseDMS 95N clip=90": lambda: pygeodesy.parseDMS("95N", clip=90),
    "pygeodesy parseDMS 95 (no letter) clip=90": lambda: pygeodesy.parseDMS(
        "95", clip=90
    ),
    "pygeodesy parseDDDMMSS 4556.98735N sexagecimal": lambda: pygeodesy.parseDDDMMSS(
        "4556.98735N", sexagecimal=True
    ),
    "pygeodesy parseDDDMMSS 4556.98735 sexagecimal": lambda: pygeodesy.parseDDDMMSS(
        "4556.98735", sexagecimal=True
    ),
    "pygeodesy parseDDDMMSS 0002741W": lambda: pygeodesy.parseDDDMMSS("0002741W"),
    "pygeodesy parseDMS 74E5423": lambda: pygeodesy.parseDMS("74E5423"),
    "pygeodesy parseDMS 74 54 23 E": lambda: pygeodesy.parseDMS("74 54 23 E"),
    "pygeodesy parse3llh '74.5W, 45.5N'": lambda: pygeodesy.parse3llh("74.5W, 45.5N"),
    "pygeodesy parse3llh '45.5, -74.5, 100'": lambda: pygeodesy.parse3llh(
        "45.5, -74.5, 100"
    ),
    "pygeodesy parse3llh '101.347, 4.9196' wrap": lambda: pygeodesy.parse3llh(
        "101.347, 4.9196", wrap=True
    ),
    "dms2dec docs example 48°53'10.18\"N": lambda: dms2dec.dms_convert.dms2dec(
        "48°53'10.18\"N"
    ),
    "dms2dec 4°51'36\"S": lambda: dms2dec.dms_convert.dms2dec("4°51'36\"S"),
    "dms2dec 95°N": lambda: dms2dec.dms_convert.dms2dec("95°N"),
    "geopy '41.5,-81.0,12'": lambda: geopy.point.Point(
        "41.5,-81.0,12"
    ).format_decimal(),
    "geopy '41.5 -81.0 12'": lambda: geopy.point.Point(
        "41.5 -81.0 12"
    ).format_decimal(),
    "geopy '45.5 -74.5 100' lat/lon/alt": lambda: _geopy_lla("45.5 -74.5 100"),
    "geopy '41.5N 81.0W'": lambda: geopy.point.Point("41.5N 81.0W").format_decimal(),
    "geopy '41.5 N -81.0 W'": lambda: geopy.point.Point(
        "41.5 N -81.0 W"
    ).format_decimal(),
    "geopy 300-char string": lambda: geopy.point.Point("1" * 300),
    "iso6709 +4530-07400/": lambda: _iso("+4530-07400/"),
    "iso6709 +27.5916+086.5640+8850/ alt": lambda: _iso(
        "+27.5916+086.5640+8850/", alt=True
    ),
    "iso6709 +95.0+086.5640/ (bad lat)": lambda: _iso("+95.0+086.5640/"),
    "lat_lon_parser '45,5'": lambda: lat_lon_parser.parse("45,5"),
    "lat_lon_parser to_str_deg_min_sec(45.5)": lambda: (
        lat_lon_parser.to_str_deg_min_sec(45.5)
    ),
    "lat_lon_parser '-45.5' and unicode minus": lambda: (
        lat_lon_parser.parse("-45.5"),
        lat_lon_parser.parse(MINUS + "45.5"),
    ),
    "lat_lon_parser 'S 45'": lambda: lat_lon_parser.parse("S 45"),
    "lat_lon_parser '45 S' and '-45 S'": lambda: (
        lat_lon_parser.parse("45 S"),
        lat_lon_parser.parse("-45 S"),
    ),
    "lat_lon_parser '10°30,12345'": lambda: lat_lon_parser.parse("10°30,12345"),
    "coordinate_parser '-45 S'": lambda: coordinate_parser.parse_coordinate("-45 S"),
    "coordinate_parser unicode minus": lambda: coordinate_parser.parse_coordinate(
        MINUS + "45.5"
    ),
    "coordinate_parser list input (vector)": lambda: coordinate_parser.parse_coordinate(
        ["45.5", "46.5"]
    ),
    "lat_lon_parser list input (vector)": lambda: lat_lon_parser.parse(
        ["45.5", "46.5"]
    ),
}

for name, func in CASES.items():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            out = repr(func())
        except Exception as err:  # noqa: BLE001  keep going on any error
            out = f"ERR {type(err).__name__}: {str(err)[:90]}"
    extra = f" [warning: {caught[0].message}]" if caught else ""
    print(f"{name:<52} {out[:110]}{extra}")
