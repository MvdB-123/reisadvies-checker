"""Verzoek eigenaar 04-12-2026: geen opinie en commentaar in het overzicht, en geen kop twee dagen achter elkaar.
Testinvoer: koppen uit de melding van 04-12-2026."""
from datetime import UTC, datetime, timedelta

import pytest

from reisadvies import melding
from reisadvies.signalen import Signaal
from reisadvies.trefwoorden import reden_uitgesloten

WEG = [
    "Opinion | Israel killed two of my colleagues in Gaza. Where was the Board of Peace?",
    "COMMENTARY: Gulf energy giants head overseas to hedge Iran war risks",
    "Salvadoran soldiers in Haiti: A PR coup for President Bukele or real progress on the ground?",
    "New Ebola vaccine now being tested in DRC: Is it a silver bullet?",
    "Telegram Alerting Washington to Pearl Harbor Attack Is Recovered 85 Years Later",
    "Iran's leaders are running out of options - analysis",
]
BLIJFT = [
    "Sudan war escalates in Blue Nile: At least 18 civilians killed in latest drone strikes",
    "Laos: Unexploded bombs still pose potent danger",
    "Nepal declares thousands missing in floods dead | NHK WORLD-JAPAN News",
    "Estonia border closure: After escalating Russian 'sabotage attacks' & other forms of hybrid warfare",
    "Ukraine: Germany's Pistorius warns Russia against 'escalation' after strike damages embassy",
    # Citaat vooraf met protesten (onrust): blijft staan, liever te veel dan te weinig.
    "'What’s the purpose?’: Hezbollah protests divide Shiite base",
    "Is Kyiv safe? Russian strike kills 5 in capital",  # vraag zonder dubbele punt ervoor
]


@pytest.mark.parametrize("kop", WEG)
def test_opinie_en_commentaar_weg(kop):
    assert reden_uitgesloten(kop, 2026) != ""


@pytest.mark.parametrize("kop", BLIJFT)
def test_nieuws_blijft(kop):
    assert reden_uitgesloten(kop, 2026) == ""


# --- Venster: wat de ronde van gisteren vond, komt vandaag niet terug ------------------------------------------
GISTEREN = datetime(2026, 12, 3, 6, 24, 22, tzinfo=UTC)   # ronde van gisteren (mail)
MIDDAG = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)         # een losse ronde zonder mail
VANDAAG = datetime(2026, 12, 4, 6, 24, 5, tzinfo=UTC)     # ronde van vandaag, 17 seconden eerder gestart


def _md(gezien_per_kop):
    nieuws = [Signaal("nieuws", "TR", VANDAAG - timedelta(hours=3), kop, f"https://x/{n}", "Daily Sabah")
              for n, kop in enumerate(gezien_per_kop)]
    gezien = {f"nieuws|https://x/{n}": t.isoformat() for n, t in enumerate(gezien_per_kop.values())}
    return melding.tekst({"gezien": gezien, "wijzigingen": []}, VANDAAG, {"TR": {"items": [], "nieuws": nieuws}})[1]


def test_kop_uit_mail_van_gisteren_komt_niet_terug():
    md = _md({"Erdoğan hosts key party in terror-free Türkiye process": GISTEREN,
              "Magnitude 5.5 earthquake strikes central Turkey, AFAD says": MIDDAG,
              "Turkey closes border with Syria": VANDAAG})
    assert "Erdoğan hosts" not in md
    assert "earthquake strikes central Turkey" in md and "Turkey closes border" in md
    assert "Gevonden sinds 03-12-2026 07:24" in md


def test_zonder_ronde_rond_de_grens_gewoon_24_uur():
    assert melding.begin_venster({"a": MIDDAG.isoformat()}, VANDAAG) == VANDAAG - melding.VENSTER - timedelta(
        microseconds=1)
    assert melding.begin_venster({"a": GISTEREN.isoformat(), "b": MIDDAG.isoformat()}, VANDAAG) == GISTEREN


def test_wijziging_uit_mail_van_gisteren_komt_niet_terug():
    gezien = {"x|y": GISTEREN.isoformat()}
    wijz = [{"tijd": GISTEREN.isoformat(), "iso": "OM", "naam": "Oman", "regels": ["Canada: oud"]},
            {"tijd": MIDDAG.isoformat(), "iso": "OM", "naam": "Oman", "regels": ["Canada: nieuw"]}]
    md = melding.tekst({"gezien": gezien, "wijzigingen": wijz}, VANDAAG, {})[1]
    assert "Canada: oud" not in md and "Canada: nieuw" in md


@pytest.mark.parametrize("kop,weg", [
    ("Leverkusen’s Medina banned 6 games for attack on Leipzig’s Gruda", True),
    ("Striker handed 3-match ban after attack on referee", True),
    ("Taiwan holds war games as China sends 20 warships", False),
    ("Thailand bans 6 foreigners after attack on Phuket bar", False),
])
def test_schorsing_in_sport(kop, weg):
    assert (reden_uitgesloten(kop, 2026) != "") is weg
