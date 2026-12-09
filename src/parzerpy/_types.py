"""Type aliases for the signatures of the public functions."""

import decimal
from collections.abc import Iterable, Sequence

# one value, or an iterable of values: the overloads of the public functions
# tell the two apart (a str is one value, although it is also iterable)
One = str | float | decimal.Decimal | None
Many = Iterable[object]
Format = str | Sequence[str] | None
