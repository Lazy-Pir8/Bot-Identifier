"""Deckard in the detector: limits, and what happens where he is not installed (docs/22, section 32)."""
from src.models import deckard
from src.models.deckard import deckard_score, verdict

LIMITS = {"book": {.03: [1.0, 3.0, 1.0, 3.0], .05: [.5, 2.5, .5, 2.5]}, "habits": {.03: [1.0, 3.0, 1.0, 3.0]}}
FAIR = {"20 or more posts": 4.0, "mostly over 18": 2.0}


def test_limits():
    say = lambda book, posts=0, adult=False, group=0, alone=0.0: verdict(book, alone, group, LIMITS, FAIR, posts, adult)
    assert say(1.1).bot and not say(.9).bot and say(.9).suspect and not say(.4).suspect
    assert say(.4, alone=1.1).suspect                                   # the habits alone are enough for SUSPECT
    heavy = say(3.5, posts=20)
    assert not heavy.bot and heavy.suspect and heavy.held_back and say(4.1, posts=20).bot
    assert not say(1.5, adult=True).bot and say(2.1, adult=True).bot
    assert not say(2.9, adult=True, group=1).bot                        # the fair limit never makes it looser


def test_not_installed(monkeypatch):
    monkeypatch.delenv("DECKARD_FOLDER", raising=False)
    deckard._load.cache_clear()
    assert deckard_score("somebody", [{"body": "hello there", "created_utc": 1.75e9 + i} for i in range(30)], []) is None
    deckard._load.cache_clear()
