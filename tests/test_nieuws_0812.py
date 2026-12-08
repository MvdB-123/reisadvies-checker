"""Dagelijkse controle 08-12-2026: alleen wat zeker geen nieuws is."""
import pytest

from reisadvies.trefwoorden import reden_uitgesloten

WEG = [
    "Israel Gaza war | Latest News & Updates",
    "Ukraine War | Latest News & Updates",
    "The Global Story | Will the Iran war derail Vance and Rubio’s 2028 prospects?",
    "Judo: World champion Abe withdraws injured from Tokyo Grand Slam",
]
BLIJFT = [
    "Ukraine war latest: UK to supply Ukraine with new Storm Shadow missiles from January, Burnham says",
    "Newshour | Kremlin accuses UK and France of wanting to prolong Ukraine war",
    "Is Kyiv safe? Russian strike kills 5 in capital",
    "Reports of up to 100 killed in southern Somalia",
]


@pytest.mark.parametrize("kop", WEG)
def test_weg(kop):
    assert reden_uitgesloten(kop, 2026) != ""


@pytest.mark.parametrize("kop", BLIJFT)
def test_blijft(kop):
    assert reden_uitgesloten(kop, 2026) == ""
