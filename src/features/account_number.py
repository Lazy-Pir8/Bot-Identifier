"""
The age of an account from its number. Reddit numbers accounts in the order they are made ("t2_abc123", base 36),
so the newest numbers seen at the start of a month are the numbers of that day. Measured from the monthly files
with scripts/account_dates.py; the numbers rise in every month. Tested in docs/18.
"""
import re
from bisect import bisect_right
from datetime import datetime, timezone

# month, newest account number in its first minutes (the third highest, against stray values)
_FULLNAME = re.compile(r"t2_([0-9a-z]{1,13})")
_SEEN = [
    ("2018-07", "1ohcntsh"), ("2019-01", "2wcxciit"), ("2019-04", "3inu83a7"), ("2019-07", "41x3a905"), ("2019-10", "4pa43n2c"), ("2020-01",
    "5cd56glr"), ("2020-04", "6377xldk"), ("2020-07", "746f88b2"), ("2020-10", "8aqjwk4b"), ("2021-01", "9ledh9bw"), ("2021-04", "b9ecyi2a"),
    ("2021-07", "d1aev9qp"), ("2021-10", "ezyxv51v"), ("2022-01", "i4fz31jl"), ("2022-04", "ldo6l8ih"), ("2022-07", "pf88lkw1"), ("2022-10",
    "syvjc7fu"), ("2023-01", "vbyk7an1"), ("2023-04", "8afke4bap"), ("2023-07", "eivgln9d7"), ("2023-10", "ktryd3cqo"), ("2024-01",
    "r4ohexgmm"), ("2024-04", "xd44oh2qz"), ("2024-07", "13ljw7e3il"), ("2024-10", "19wgeaijaj"), ("2025-01", "1g7cxvldgp"), ("2025-04",
    "1mdc1kghw1"), ("2025-07", "1slrkfap7c"), ("2025-10", "1ywod204km"), ("2025-11", "2114r5noz9"), ("2025-12", "2334ej8le2"),
]
_NUMBERS = [int(n, 36) for _, n in _SEEN]
_TIMES = [datetime(int(m[:4]), int(m[5:]), 1, tzinfo=timezone.utc).timestamp() for m, _ in _SEEN]


def created(fullname: str | None) -> float | None:
    """When the account was made (seconds since 1970). Before July 2018 there is no table: such accounts get that date."""
    m = _FULLNAME.fullmatch(fullname or "")       # int("None", 36) is a number too, so the form is checked
    if not m:
        return None
    n = int(m[1], 36)
    if n <= _NUMBERS[0]:
        return _TIMES[0]
    k = min(bisect_right(_NUMBERS, n), len(_SEEN) - 1)       # newer than the table: go on at the last speed
    (a, b), (s, t) = _NUMBERS[k - 1:k + 1], _TIMES[k - 1:k + 1]
    return s + (n - a) / (b - a) * (t - s)
