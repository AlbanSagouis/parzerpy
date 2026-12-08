"""Parse messy geographic coordinates into decimal degrees."""

from parzerpy._hemisphere import parse_hemisphere
from parzerpy._latlong import ParzerpyWarning
from parzerpy._llstr import parse_llstr
from parzerpy._lonlat import parse_lon_lat
from parzerpy._parse import parse_lat, parse_lon
from parzerpy._parts import (
    parse_parts_lat,
    parse_parts_lon,
    pz_degree,
    pz_minute,
    pz_second,
)

ParzerpyWarning.__module__ = "parzerpy"  # shown as parzerpy.ParzerpyWarning

try:
    from parzerpy._version import __version__
except ImportError:  # a copy of the source that was never built has no _version.py
    __version__ = "0+unknown"

__all__ = [
    "__version__",
    "ParzerpyWarning",
    "parse_hemisphere",
    "parse_lat",
    "parse_llstr",
    "parse_lon",
    "parse_lon_lat",
    "parse_parts_lat",
    "parse_parts_lon",
    "pz_degree",
    "pz_minute",
    "pz_second",
]
