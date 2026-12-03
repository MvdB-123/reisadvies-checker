"""Aanvulling 'Signalen verbeteren' ronde 2 (03-12-2026): gebeurtenisland, samenvoegen, ruis.
Testinvoer: koppen uit de melding 'Nieuw sinds 02-12-2026 11:48'."""
from datetime import UTC, datetime, timedelta

import pytest

from reisadvies import melding
from reisadvies.signalen import Signaal, bundel, gebeurtenisland
from reisadvies.trefwoorden import reden_uitgesloten

NU = datetime(2026, 12, 3, 10, 48, tzinfo=UTC)


def sig(iso, kop, uren=0.0, bron="Reuters", url=None, ook=()):
    return Signaal("nieuws", iso, NU - timedelta(hours=uren), kop, url or f"https://{iso}/{abs(hash(kop))}", bron,
                   ook=list(ook))


# --- Prioriteit 1: gebeurtenisland ---------------------------------------------------------------------------
P1 = [
    ("German embassy in Kyiv damaged as 25 killed in Russian attacks across Ukraine, officials say", ["DE"], "UA"),
    ("Russia strikes heart of Kyiv, damaging historic opera house and German embassy", ["DE"], "UA"),
    ("Russian attacks in Kyiv and Kharkiv kill 14 people, Ukrainian officials say", ["RU"], "UA"),
    ("Ukraine: Downed Russian drone sparks fire near German Embassy in Kyiv", ["RU", "DE"], "UA"),
    ("France seeks answers over 15 French nationals detained in Congo", ["FR"], "CD"),
    ("Kenyan man found dead in Alabama lake after eight-day search", ["KE"], "US"),
    ("Greek Jewish community condemns settler attacks on West Bank churches", ["GR"], "PS"),
    ("Türkiye condemns attacks on West Bank churches", ["TR"], "PS"),
    ("Two arrested in UK on suspicion of assisting Iran", ["IR"], "GB"),
]


@pytest.mark.parametrize("kop,houders,verwacht", P1)
def test_gebeurtenisland(kop, houders, verwacht):
    genoemd = ["UA", "RU", "DE", "CD", "FR", "US", "KE", "PS", "GR", "TR", "GB", "IR", "CG"]
    assert gebeurtenisland(kop, houders, genoemd) == verwacht


def test_gelijke_weging_eerste_land_en_geen_verhuizing_bij_gelijkspel():
    assert gebeurtenisland("Germany warns Ukraine against widening its war with Russia", ["DE"], ["UA", "RU"]) == "DE"
    assert gebeurtenisland("Sudanese child arrested for steering migrant boat from Libya to Crete", ["GR"],
                           ["LY", "SD"]) == "GR"


def _melding(per_land):
    alle = {iso: {"items": [], "nieuws": []} for iso in ["UA", "DE", "RU", "AE", "SD", "MR", "SN", "PS", "IL", "CD", "FR", "GR", "LY", "MX"]}
    for iso, lijst in per_land.items():
        alle[iso]["nieuws"] = lijst
    gezien = {f"{s.bron}|{u}": NU.isoformat() for lijst in per_land.values() for s in lijst
              for u in [s.url, *(x[1] for x in s.ook)]}
    return melding.tekst({"gezien": gezien, "wijzigingen": []}, NU, alle)[1]


def test_bericht_verhuist_naar_gebeurtenisland_met_zie():
    kop = "German embassy in Kyiv damaged as 25 killed in Russian attacks across Ukraine, officials say"
    md = _melding({"DE": [sig("DE", kop, url="https://bbc/25")]})
    ua_blok = md.split(f"({melding.SITE}landen/UA.html)**")[1].split("\n- **")[0]
    assert f"[{kop}](https://bbc/25)" in ua_blok
    assert f"{kop} -> Zie [Oekraïne]({melding.SITE}landen/UA.html)" in md


def test_congo_detained_naar_cd():
    kop = "France seeks answers over 15 French nationals detained in Congo"
    md = _melding({"FR": [sig("FR", kop, url="https://ap/fr")]})
    assert f"{kop} -> Zie [Congo-Kinshasa]({melding.SITE}landen/CD.html)" in md
    assert "landen/CG.html" not in md


# --- Prioriteit 2: samenvoegen ------------------------------------------------------------------------------
P2 = [
    ("NP", ["Nepal declares dead thousands of people missing after August floods",
            "Nepal confirms thousands more deaths from August floods",
            "Nepal declares 3,915 people dead months after a flash flood devastated its Himalayan border region"]),
    ("CA", ["CBC's Aarti Pole speaks to Curtis Carmichael on AI-assisted cyberattack detected on Canada's government network",
            "At least 125,000 files stolen from Global Affairs Canada system in cyberattack",
            "Canada confirms government data stolen in cyberattack as Carney warns of AI threat"]),
    ("LB", ["Hezbollah supporters protest in Beirut for second evening",
            "Lebanon: Hezbollah protesters block roads during protest over weapons case",
            "Aoun stresses need to preserve 'the authority of institutions,' after Hezbollah protests"]),
    ("JP", ["Russia says detained Japanese reporter was not operating as a journalist",
            "Russia says arrested Japanese reporter was engaged in non-journalistic activity"]),
    ("UA", ["Russian strike on Kyiv shopping mall kills four, after days of deadly attacks",
            "Russia strikes shopping center in Kyiv, killing at least 4, injuring 26"]),
    ("PS", ["Israeli troops demolish six settler outposts, military says, in rare West Bank crackdown",
            "Israeli authorities demolish settler outposts after church attacks"]),
    ("ID", ["17 killed in Indonesia's Papua region in independence anniversary unrest",
            "Death toll from Papua riots rises to 10, officials say"]),
]


@pytest.mark.parametrize("iso,koppen", P2)
def test_zelfde_gebeurtenis_een_voorval(iso, koppen):
    b = bundel([sig(iso, k, uren=i * 3) for i, k in enumerate(koppen)])
    assert len(b) == 1
    assert {b[0].kop, *(k for _, _, k in b[0].ook)} == set(koppen)  # één kop vooraan, de rest onder "Ook bij"


def test_verschillende_voorvallen_blijven_los():
    b = bundel([
        sig("UA", "Russian strike on Kyiv shopping mall kills four, after days of deadly attacks"),
        sig("UA", "4 killed, 14 injured in Zaporizhzhia following Russian glide bomb attack", uren=2),
        sig("UA", "Russian drone strike on Kharkiv injures four, sets house ablaze", uren=3),
    ])
    assert len(b) == 3
    b = bundel([
        sig("PS", "Pope Leo XIV condemns Israeli settlers' attacks on West Bank churches, and other Mideast news"),
        sig("PS", "Gaza winter storm floods 20,000 tents, raises fears of meningitis outbreak", uren=10),
    ])
    assert len(b) == 2


def test_alleen_stad_en_gewoon_woord_niet_samen():
    b = bundel([
        sig("US", "Old-Fashioned Turf War May Decide New York Senate Leadership Battle"),
        sig("US", "Javitz Frimpong death: New York police gbab all three suspects for di murder of 15-year-old Ghanaian",
            uren=9),
    ])
    assert len(b) == 2


def test_vae_soedan_een_keer_volledig_zie_bij_soedan():
    ae = bundel([
        sig("AE", "United Arab Emirates quits US-led Sudan peace group, citing lack of consensus as war grinds on",
            uren=1, bron="AP"),
        sig("AE", "UAE pulls out of Sudan 'Quad' mediation group that has been leading efforts to end fighting",
            uren=1.1, bron="DW"),
    ])
    assert len(ae) == 1
    sd = [sig("SD", "US urges Sudan ceasefire as UAE withdraws from Quad group set up to end war", uren=4,
              bron="Al Jazeera")]
    md = _melding({"AE": ae, "SD": sd})
    assert md.count("[United Arab Emirates quits US-led Sudan peace group") == 1
    # Eén "zie"-regel, met de kop die bij de VAE getoond wordt; de Al Jazeera-kop staat daar onder "Ook bij".
    assert md.count(f"-> Zie [Verenigde Arabische Emiraten]({melding.SITE}landen/AE.html)") == 1
    assert "[Al Jazeera](https://SD/" in md


def test_migrantenboot_mauritanie_en_senegal():
    mr = [sig("MR", "Eye on Africa - Over 100 feared dead on migrant boat off Mauritania", bron="France 24")]
    sn = [sig("SN", "At least 100 dead as migrant boat attempts crossing to Europe from Senegal", uren=6,
              bron="France 24")]
    md = _melding({"MR": mr, "SN": sn})
    assert f"At least 100 dead as migrant boat attempts crossing to Europe from Senegal -> Zie [Mauritanië]({melding.SITE}landen/MR.html)" in md


def test_ander_land_zelfde_onderwerp_niet_samen():
    md = _melding({
        "MR": [sig("MR", "Eye on Africa - Over 100 feared dead on migrant boat off Mauritania")],
        "GR": [sig("GR", "Sudanese child arrested for steering migrant boat from Libya to Crete", uren=2)],
    })
    assert "-> Zie [Mauritanië]" not in md


def test_storm_elders_niet_samen_met_gaza():
    """Samen hebben de koppen van het Mexicaanse bericht genoeg woorden gemeen met Gaza, maar geen enkele kop
    los: dan geen 'zie'. Trefwoorden (storm, floods) tellen over landen heen niet."""
    mx = sig("MX", "Mud, debris on roads, cars scattered in Mexico border city by storm which also impacted California",
             ook=[("Al Jazeera", "https://aj/mx", "Winter storm floods southern California and northern Mexico"),
                  ("AP", "https://ap/mx", "Fears grow as rains lash Tijuana"),
                  ("Reuters", "https://r/mx", "Storm leaves 20,000 without power in Tijuana")])
    ps = sig("PS", "Gaza winter storm floods 20,000 tents, raises fears of meningitis outbreak", uren=3)
    md = _melding({"MX": [mx], "PS": [ps]})
    assert "-> Zie [Mexico]" not in md


def test_st_lucia_in_zuid_afrika():
    from reisadvies.signalen import noemt_land
    kop = "St Lucia hippo attack: Russian doctor killed in South African tourist town"
    assert not noemt_land("LC", kop) and noemt_land("ZA", kop)
    assert noemt_land("LC", "Saint Lucia braces for hurricane")


# --- Prioriteit 3: ruis -------------------------------------------------------------------------------------
P3_WEG = [
    "Estonian envoy discusses Ukraine war, European security with Egyptian university students",
    "Windsor's playground upgrades will cost $1.5M more — the Canada-U.S. trade war is behind it",
    "East London mental health staff to strike over £25m savings plan",
    "Moroccan MPs seen laughing during debate on three miners' deaths as parliamentary conduct faces scrutiny",
    "IDAC modernizes Dominican airspace with new Punta Cana runway operations",
    "Athens airport launches €70 million runway upgrade program",
    "Fiji Rugby halts training due to El Niño drought",
    "Haiti's efforts to save traditional metal art from gang violence earn UNESCO recognition",
    "Stokes urges Australia captain Cummins to ride out Sandpapergate storm",
    "'The New Zealand death' and one of the country's worst floods",
    "Russian army loses 2,367 troops in past 24 hours, Ukraine says",
]
P3_BLIJFT = [
    "Russian strike on airport kills 4",
    "Drought declared emergency in Kenya",
    "Airport staff strike grounds flights",
    "Mexico lawmakers camp inside electoral authority, nationwide protests planned",
    "Israeli strike on Hamas training camp in Gaza",
    "Nepal hit by worst floods in decades",
    "Russian strike hits UNESCO heritage site in Odesa",
]


@pytest.mark.parametrize("kop", P3_WEG)
def test_ruis_weg(kop):
    assert reden_uitgesloten(kop, 2026) != ""


@pytest.mark.parametrize("kop", P3_BLIJFT)
def test_hard_woord_of_echt_nieuws_blijft(kop):
    assert reden_uitgesloten(kop, 2026) == ""
