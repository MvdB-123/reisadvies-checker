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


@pytest.mark.parametrize("kop,weg", [
    # Verzoek eigenaar 09-12-2026: sporttermen uitsluiten.
    ("Socceroos-Argentina clash in Perth sunk amid political row", True),
    ("Mbappé trains indoors as Real Madrid sweats his availability for Arsenal clash", True),
    ("Ethiopian athletics mourns steeplechase medalist Frehiwot Gesese, found dead at home", True),
    ("Rebels seize arsenal of weapons after attack on army base", False),
    ("Striker killed as police fire on protesting miners", False),
])
def test_sporttermen(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop,weg", [
    # 09-12-2026: Typhoon is hier het gevechtsvliegtuig.
    ("Turkish pilot completes first solo Typhoon flight in UK", True),
    ("Turkey buys 20 Eurofighter jets from UK", True),
    ("Typhoon Kalmaegi forces flight cancellations in the Philippines", False),
    ("Typhoon kills 12 in Vietnam, flights grounded", False),
])
def test_typhoon_vliegtuig(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg


@pytest.mark.parametrize("kop", ["Typhoon jet crash kills 2 pilots in Saudi Arabia", "Typhoon flights cancelled across Taiwan"])
def test_typhoon_blijft(kop):
    assert reden_uitgesloten(kop, 2026) == ""
