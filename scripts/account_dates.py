"""
The newest account numbers in the first minutes of a month, which date every account (src/features/account_number.py).
Reads about 5 MB of each monthly file. Results: docs/18.

Usage: python scripts/account_dates.py FOLDER MONTH [MONTH ...]      FOLDER for the downloaded pieces
"""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

URL = "https://huggingface.co/datasets/Binxk/pushshift-reddit/resolve/main/original_dump/comments/RC_{}.zst"

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    for month in sys.argv[2:]:
        file = folder / f"RC_{month}.zst"
        if not file.exists():
            subprocess.run(["curl", "-4", "-sfL", "-A", "research-script", "-r", "0-5000000", "-o", str(file), URL.format(month)], check=True)
        text = subprocess.run(["zstd", "-dc", "--long=31", str(file)], capture_output=True).stdout      # a cut file: the error at its end is expected
        ids = sorted({int(x, 36) for x in re.findall(rb'"author_fullname": ?"t2_([a-z0-9]+)"', text)})
        print(f'("{month}", "{np.base_repr(ids[-3], 36).lower()}")' if len(ids) > 30 else f"{month}: no account numbers in this file", len(ids), "accounts", flush=True)
