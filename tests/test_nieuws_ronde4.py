"""Aanvulling 'Signalen verbeteren' ronde 4 (03-12-2026): herkansing nieuws, 'in <land>' wint, ruis.
Testinvoer: koppen uit de melding van issue 118."""
from datetime import UTC, datetime, timedelta

import pytest

from reisadvies import melding, signalen
from reisadvies.signalen import Signaal, gebeurtenisland
from reisadvies.trefwoorden import reden_uitgesloten

NU = datetime(2026, 12, 3, 12, 51, tzinfo=UTC)
LANDEN = ["SA", "YE", "SY", "UA", "AU", "DE", "EE", "LT", "PL", "FR", "GB", "NL", "IT", "US", "RU"]


def sig(iso, kop, uren=0.0, bron="Reuters", url=None, ook=()):
    return Signaal("nieuws", iso, NU - timedelta(hours=uren), kop, url or f"https://{iso}/{abs(hash(kop))}", bron,
                   ook=list(ook))


def _melding(per_land):
    alle = {iso: {"items": [], "nieuws": []} for iso in LANDEN}
    for iso, lijst in per_land.items():
        alle[iso]["nieuws"] = lijst
    gezien = {f"{s.bron}|{u}": NU.isoformat() for lijst in per_land.values() for s in lijst
              for u in [s.url, *(x[1] for x in s.ook)]}
    return melding.tekst({"gezien": gezien, "wijzigingen": []}, NU, alle)[1]


def _blok(md, iso):
    return md.split(f"({melding.SITE}landen/{iso}.html)**")[1].split("\n- **")[0].split("\n#")[0]


# --- Prioriteit 1: nieuws dat niet is opgehaald, één keer opnieuw ----------------------------------------------
def _rss(kop):
    return (f"<rss><channel><item><title>{kop}</title><link>https://x/1</link>"
            f"<pubDate>{datetime.now(UTC).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>"
            f'<source url="https://www.reuters.com">Reuters</source></item></channel></rss>')


@pytest.fixture
def nep_google(monkeypatch):
    stand = {"kapot": True, "pauzes": []}

    def text(*_a, **_k):
        if stand["kapot"]:
            raise signalen.http.OphaalFout("news.google.com: HTTP 503", 503)
        return _rss("Poland detains teen over alleged bomb plot")

    monkeypatch.setattr(signalen.http, "text", text)
    monkeypatch.setattr(signalen.time, "sleep", lambda s: stand["pauzes"].append(s))
    monkeypatch.setattr(signalen, "directe_links", lambda _iso: {})
    monkeypatch.setattr(signalen, "lokale_bronnen", lambda: {})
    signalen.nieuws.cache_clear()
    yield stand
    signalen.nieuws.cache_clear()


def test_mislukt_nieuws_wordt_een_keer_herhaald(nep_google):
    assert signalen.nieuws("PL")[1]  # eerste ronde mislukt
    nep_google["kapot"] = False
    log = []
    assert signalen.herkans_nieuws(["PL", "NL"], log.append, pauze=30) == []
    assert 30 in nep_google["pauzes"]
    assert [s.kop for s in signalen.nieuws("PL")[0]] == ["Poland detains teen over alleged bomb plot"]
    assert any("HTTP 503" in r for r in log)  # de fout staat in het log


def test_blijft_mislukken_dan_niet_opgehaald(nep_google):
    assert signalen.nieuws("PL")[1]
    assert signalen.herkans_nieuws(["PL"], lambda _r: None, pauze=1) == ["PL"]
    assert signalen.nieuws("PL")[1]  # de regel 'niet opgehaald' onderaan blijft


# --- Prioriteit 2: 'in <land>' wint van groepsnamen en bezitsvormen -------------------------------------------
P2 = [
    ("At least 4 Syrian military personnel killed in Houthi attack in Saudi Arabia, officials say", ["YE", "SY"],
     ["SA"], "SA"),
    ("Syria's navy commander among four senior officers killed in Saudi military exercise, source says",
     ["SY", "SA"], [], "SA"),
    ("Finland's ends probe of suspected Russian airspace violation", ["FI"], ["RU"], "FI"),
]


@pytest.mark.parametrize("kop,houders,ook,verwacht", P2)
def test_gebeurtenisland_ronde4(kop, houders, ook, verwacht):
    assert gebeurtenisland(kop, houders, ook) == verwacht


def test_saoedi_volledig_zie_bij_jemen_en_syrie():
    kop = "At least 4 Syrian military personnel killed in Houthi attack in Saudi Arabia, officials say"
    md = _melding({"YE": [sig("YE", kop, url="https://ap/sa", bron="AP")],
                   "SY": [sig("SY", kop, url="https://ap/sa", bron="AP")],
                   "SA": [sig("SA", "Debris from intercepted Houthi missile in Riyadh injures 4", uren=1)]})
    assert f"[{kop}](https://ap/sa)" in _blok(md, "SA")
    assert "-> Zie [Saoedi-Arabië]" in _blok(md, "YE") and "-> Zie [Saoedi-Arabië]" in _blok(md, "SY")


# --- Prioriteit 3 en 4: ruis ----------------------------------------------------------------------------------
WEG = [
    "VIDEO: Ukraine's Ambassador to Australia responds to Russia's latest attacks on Kyiv",
    "OSCE meets in Switzerland with future clouded by Ukraine war deadlock",
    "The Trump administration's immigration crackdown in 2026, documented in AP photos across the United States.",
    "John Wayne's name stripped from California airport over racist remarks",
    "Can Iran break the US economic blockade using the regional ECO group?",
]
BLIJFT = [
    "Javitz Frimpong death: New York police gbab all three suspects for di murder of 15-year-old Ghanaian for US",
    "Kenyan man found dead in Alabama lake after eight-day search",
    "US charges four British men in kidnapping-for-crypto case",
    "400 kg of cocaine seized from a truckload of bananas at Mexico's southern border",
    "Indonesia faces school violence emergency",
    # Een aanval of doden houdt een kop over de defensie-industrie of een diplomaat wel staan.
    "Drone attack hits Ukrainian defence industry plant, two killed",
    "Tinder, drones and threats put Norway's defence industry on alert",  # besluit eigenaar: drones blijven
    "German ambassador condemns missile strike that killed 25 in Kyiv",
]


@pytest.mark.parametrize("kop", WEG)
def test_ruis_ronde4_weg(kop):
    assert reden_uitgesloten(kop, 2026) != ""


@pytest.mark.parametrize("kop", BLIJFT)
def test_ronde4_blijft(kop):
    assert reden_uitgesloten(kop, 2026) == ""


def test_geen_zie_als_eigen_kop_het_land_niet_noemt():
    """Duitsland had een bericht over Estland (via een bundellid) waarvan de kop Duitsland niet noemt."""
    ee = sig("EE", "Estonia closes its border with Russia after officials blame Moscow for sabotage", url="https://ap/ee",
             bron="AP")
    de = sig("DE", "Estonia closes its border with Russia after officials blame Moscow for sabotage", url="https://ap/ee",
             bron="AP")
    md = _melding({"EE": [ee], "DE": [de, sig("DE", "Germany summons Russian ambassador after Kyiv drone incident",
                                               uren=2)]})
    assert "-> Zie [Estland]" not in md


# --- Feedback: een gebeurtenis bij 6 of meer landen -----------------------------------------------------------
def test_gebeurtenis_bij_zes_landen_een_keer_volledig_en_overal_een_verwijzing():
    url = "https://reuters/kyiv"
    hoofd = "Russian missile strike on Kyiv kills 25, damages several embassies"
    reacties = {
        "DE": "Germany condemns Russian strike on Kyiv that damaged its embassy",
        "FR": "France condemns Russian strike on Kyiv",
        "GB": "UK summons Russian ambassador over Kyiv strike",
        "NL": "Netherlands condemns Russian strike on Kyiv",
        "IT": "Italy condemns Russian strike on Kyiv",
        "PL": "Poland scrambles jets as Russia strikes Kyiv",
        "US": "US condemns Russian strike on Kyiv",
    }
    per_land = {"UA": [sig("UA", hoofd, url=url)]}
    for n, (iso, kop) in enumerate(reacties.items()):
        per_land[iso] = [sig(iso, kop, uren=1 + n / 10, url=f"https://{iso}/reactie", bron=f"Medium {iso}",
                             ook=[("Reuters", url, hoofd)])]
    md = _melding(per_land)
    assert md.count(f"[{hoofd}]({url})") == 1  # één keer volledig, bij Oekraïne
    assert f"[{hoofd}]({url})" in _blok(md, "UA")
    for iso, kop in reacties.items():
        blok = _blok(md, iso)
        assert blok.count("-> Zie [Oekraïne]") == 1, iso  # bij elk van de 7 landen één verwijzing
        assert f"{kop} -> Zie [Oekraïne]" in blok


@pytest.mark.parametrize("kop,telt", [
    ("Morning Bid: Is this a dead turkey bounce?", False),
    ("Vance serves up turkey and 'unfiltered' conversation to Air Force troops at an Ohio base", False),
    ("Magnitude 5.5 earthquake strikes central Turkey, AFAD says", True),
    ("Turkey closes border with Syria", True),
])
def test_turkey_als_vogel_telt_niet_voor_turkije(kop, telt):
    assert signalen.noemt_land("TR", kop) is telt


def test_herkansing_stopt_als_google_blijft_weigeren(nep_google):
    """04-12-2026: alle 226 landen 503; één voor één opnieuw duurde langer dan de ronde mocht duren."""
    landen = ["PL", "NL", "DE", "FR", "IT", "ES"]
    for iso in landen:
        assert signalen.nieuws(iso)[1]
    log = []
    assert signalen.herkans_nieuws(landen, log.append, pauze=0) == landen  # allemaal nog 'niet opgehaald'
    assert sum("tweede poging" in r for r in log) == signalen.STOP_NA
    assert any("niet opnieuw geprobeerd" in r for r in log)
    assert all(signalen.nieuws(iso)[1] for iso in landen)
