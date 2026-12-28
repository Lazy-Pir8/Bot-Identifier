"""The hand rules about the text only count for accounts from before ChatGPT (docs/23, section 15)."""
import datetime as d
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from hand_rules import CHATGPT, calendar


def test_calendar():
    assert d.datetime.fromtimestamp(CHATGPT, d.timezone.utc).isoformat() == "2022-11-30T00:00:00+00:00"
    old, new = [{"created_utc": 1.4e9}], [{"created_utc": 1.75e9}]
    said = calendar({"old": old, "new": new, "fact": new, "no": old}, {"old": True, "new": True, "fact": True, "no": False},
                    {"old": ["even length"], "new": ["even length"], "fact": ["bot place", "even length"]})
    assert said == {"old": True, "new": False, "fact": True, "no": False}
