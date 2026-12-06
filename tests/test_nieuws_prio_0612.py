"""Melding 06-12-2026, prio-landen: niet alles relevant (verzoek eigenaar)."""
import pytest

from reisadvies.signalen import gebeurtenisland
from reisadvies.trefwoorden import reden_uitgesloten

WEG = [
    "Iran’s national identity in the face of the US-Israeli War",
    "The bizarre US plan to build a giant nuclear missile base within Greenland's ice sheet",
    "Florida’s Moriah Murray addresses teammates’ dismissals: ‘I was physically attacked’",
    "Belgian king meets UNIFIL chief in south Lebanon town where Israel struck Hezbollah",
    "Bennett says Israel 'marching toward disaster' with Eisenkot-led minority gov't",
    "What’s next for Lebanon; could Hezbollah clash with the government?",
    "Mauritania reaches deal with gold miners relocated from Morocco border",
]
BLIJFT = [
    "Hezbollah vows campaign to defend its ‘existence’ as street clashes persist",
    "Tanker struck by unidentified projectile off UAE's Fujairah, UKMTO says",
    "Market building collapses in Indonesia’s East Java, leaving 3 dead and others feared trapped",
    "A video of a drone bombing offers a glimpse into modern criminal warfare in Mexico",
    "Rebels reach ceasefire deal after week of clashes",
    "King visits flood-hit region as death toll rises to 40",
    "Floods: the disaster that hit Valencia, explained",
]


@pytest.mark.parametrize("kop", WEG)
def test_weg(kop):
    assert reden_uitgesloten(kop, 2026) != ""


@pytest.mark.parametrize("kop", BLIJFT)
def test_blijft(kop):
    assert reden_uitgesloten(kop, 2026) == ""


@pytest.mark.parametrize("kop,houders,ook,verwacht", [
    ("Israel condemns attack on Greek church", ["IL"], ["GR"], "GR"),  # wie reageert, is niet waar het gebeurt
    ("French tourist killed, Israeli woman injured in elephant attack at Indian temple", ["IL"], ["IN", "FR"], "IN"),
    ("3 kids, 1 adult of UAE-based Indian family killed in Saudi crash: Indian media", ["AE"], ["SA", "IN"], "SA"),
    ("Iranian man killed in Israeli strike", ["IR", "IL"], [], "IR"),  # 'in Israeli strike' blijft zwak
])
def test_gebeurtenisland_0612(kop, houders, ook, verwacht):
    assert gebeurtenisland(kop, houders, ook) == verwacht
