from datetime import UTC, datetime, timedelta

from reisadvies.melding import _met_filtergegevens
from reisadvies.signalen import Signaal, bundel

T = datetime(2026, 12, 2, 12, tzinfo=UTC)


def _s(kop, bron, uur=0):
    return Signaal("nieuws", "UA", T - timedelta(hours=uur), kop, f"https://x/{bron}/{uur}", bron)


KOPPEN = [
    _s("A Russian attack on a bus station in Kharkiv kills 6 people, Ukrainian officials say", "AP", 0),
    _s("Russian strike kills six at Kharkiv bus station, Zelenskiy demands sanctions", "Reuters", 1),
    _s("Rubio warns against widening the Ukraine war as Poland seeks missile shootdowns at NATO", "AP", 2),
    _s("At least six killed in Russian strike on Ukraine's Kharkiv", "Al Jazeera", 2),
    _s("Rubio warns of Russia-Ukraine war spillover with 'unimaginable' dangers", "Reuters", 3),
    _s("Russian attack on Kyiv kills four, injures 32", "Ukrinform", 4),
    _s("Ukraine says it shot down 57 of 77 drones launched by Russia overnight", "Ukrinform", 5),
    _s("Ukraine strikes Russian plant producing Iskander missile parts, military says", "Kyiv Independent", 6),
    _s("Witkoff and Kushner brief U.S. senators on Ukraine peace efforts", "Ukrinform", 7),
    _s("Russian attack damages UK ambassador's residence in Kyiv, no injuries", "Reuters", 8),
]


def test_zelfde_voorval_samengevoegd():
    uit = bundel(list(KOPPEN))
    kharkiv = uit[0]
    assert kharkiv.ernst == "AP"
    assert [b for b, _, _ in kharkiv.ook_media()] == ["Reuters", "Al Jazeera"]
    # Andere voorvallen blijven los
    assert any(s.kop.startswith("Russian attack on Kyiv") and not s.ook for s in uit)
    assert any(s.kop.startswith("Ukraine strikes Russian plant") for s in uit)


def test_ver_uit_elkaar_in_tijd_niet_samen():
    a = _s("Russian strike kills six at Kharkiv bus station", "Reuters", 0)
    b = _s("Russian strike kills six at Kharkiv bus station", "AP", 48)
    assert len(bundel([a, b])) == 2


def test_filtergegevens_op_landblok():
    html = '<ul>\n<li><strong><a href="https://x/landen/TH.html">Thailand</a></strong><ul><li>kop</li></ul></li>\n</ul>'
    uit = _met_filtergegevens(html)
    assert 'data-regio="zuidoost-azie"' in uit and "thailand" in uit
    assert uit.count("data-regio") == 1


def test_zelfde_ramp_zelfde_plek_samen():
    def us(kop, bron, uur):
        return Signaal("nieuws", "US", T - timedelta(hours=uur), kop, f"https://x/{bron}/{uur}", bron)

    koppen = [
        us("Storm brought mud, water rescues and a closed border crossing in Southern California and Mexico", "AP", 0),
        us("A Month of Rain in 24 Hours: How a Major Storm Swamped Southern California", "NYT", 3),
        us("California officials vote to strip John Wayne's name from airport", "BBC", 5),
        us("'Gnarly' storm causes flash flooding and prompts rescues across southern California", "BBC", 8),
        us("What to Know About the Storm That Pummeled Southern California", "NYT", 30),
        us("Magnitude 5.0 earthquake, multiple aftershocks rattle California", "France 24", 40),
        us("Winter storm brings heavy snow to Minnesota", "AP", 10),
    ]
    uit = bundel(koppen)
    storm = uit[0]
    assert len(storm.ook) == 3
    assert {s.kop.split()[0] for s in uit} == {"Storm", "California", "Magnitude", "Winter"}


def test_mail_te_lang_controle_blijft():
    from reisadvies.melding import MAX_TEKENS, voor_mail

    md = ("intro\n## Prio-landen\n" + "".join(f"    - kop {i} {'x' * 200}\n" for i in range(600))
          + "\n## Controle van de tool\n- Australië: bij 70 landen niet opgehaald.\n")
    uit = voor_mail(md)
    assert len(uit) <= MAX_TEKENS
    assert uit.endswith("## Controle van de tool\n- Australië: bij 70 landen niet opgehaald.\n")
    assert "de rest staat op" in uit


def test_zie_springt_naar_land_op_deze_pagina():
    """Verzoek eigenaar 07-12-2026: op de landpagina staat het nieuws niet; op deze pagina wel."""
    import markdown

    from reisadvies.melding import _zie_op_deze_pagina

    md = ("- **[Spanje](https://x/landen/ES.html)**: Canada: nieuw\n\n"
          "- **[Marokko](https://x/landen/MA.html)**\n    - kop -> Zie [Spanje](https://x/landen/ES.html)\n"
          "    - kop -> Zie [Algerije](https://x/landen/DZ.html)\n"
          "- **[Spanje](https://x/landen/ES.html)**\n    - Moroccan man shot dead in Spain\n")
    uit = _zie_op_deze_pagina(_met_filtergegevens(markdown.markdown(md)))
    assert uit.count('id="land-ES"') == 1 and 'href="#land-ES"' in uit
    assert uit.index('id="land-ES"') > uit.index("Marokko")  # het nieuwsblok, niet de wijziging erboven
    assert 'href="https://x/landen/DZ.html"' in uit  # Algerije staat niet op de pagina


def test_exclusive_documents_show_is_geen_onderwerp():
    # Melding 11-12-2026: een kerncentrale in Rusland en een mijnongeval in Chili werden één voorval.
    uit = bundel([
        _s("EXCLUSIVE: Russian nuclear plant blast killed scientists behind experimental military project, "
           "documents show", "Reuters", 0),
        _s("EXCLUSIVE: Chile regulator charges Codelco over mine accident, document shows", "Reuters", 6),
    ])
    assert len(uit) == 2


def test_explosie_bij_fabriek_een_voorval():
    # Verzoek eigenaar 14-12-2026: de explosie in Servië stond 5 keer los op het bord.
    koppen = [
        ("Serbia increases security at military facilities following deadly blasts, acting president says", 2),
        ("Newshour | Serbia tightens security after munitions explosion", 6),
        ("Serbia explosion: Death toll rises to 14 as thousands still displaced", 8),
        ("Serbia explosion: What we know about deadly blast at Prva Iska factory in Barič", 9),
        ("‘Sheer luck we’re still alive’: Serbia blast survivors recall shock, horror", 13),
        ("Record-low Danube flow exposes drought impact across Serbia", 40),
    ]
    uit = bundel([Signaal("nieuws", "RS", T - timedelta(hours=u), k, f"https://x/{u}", "BBC") for k, u in koppen])
    assert len(uit) == 2


def test_explosies_in_oorlog_niet_samen():
    uit = bundel([
        _s("Ukrainian drones hit Russian refinery, blast reported", "Reuters", 0),
        _s("Explosion at Russian chemical plant after missile strike", "AP", 20),
    ])
    assert len(uit) == 2


def test_nhk_is_geen_japan():
    from reisadvies.signalen import noemt_land
    assert not noemt_land("JP", "Israeli protesters rally against new government | NHK WORLD-JAPAN News")
    assert noemt_land("JP", "Earthquake hits Japan | NHK WORLD-JAPAN News")


def test_land_blasts_is_kritiek_geen_explosie():
    from reisadvies.signalen import _ramp
    soorten, _ = _ramp("Brazil blasts 'unacceptable' new US tariff proposals", [], ["brazil"])
    assert "explosie" not in soorten


def _k(iso, koppen):
    return [Signaal("nieuws", iso, T - timedelta(hours=u), k, f"https://x/{n}", "BBC") for n, (k, u) in enumerate(koppen)]


def test_storm_met_naam_een_voorval():
    # Verzoek eigenaar 14-12-2026: Cyclone Kaani stond 7 keer los bij de Malediven.
    uit = bundel(_k("MV", [
        ("Pakistan to send humanitarian aid to Maldives after Cyclone Kaani", 0),
        ("Cyclone Kaani cancels 65% of Maldivian flights, disrupting travel for 2,200 passengers", 11),
        ("MTCC drained 140,000 tonnes of floodwater from Male' during Cyclone Kaani", 14),
        ("Cyclone Kaani: Sri Lanka prepared to aid Maldives", 19),
        ("Cyclone Kaani: tracking the storm as it moves away from the Maldives", 56),
        ("Cook Islands braces for Cyclone Yani", 2),
    ]))
    assert len(uit) == 2


def test_aardbeving_in_land_een_voorval():
    uit = bundel(_k("CN", [
        ("Earthquake in northwest China kills at least 62, damages thousands of houses", 0),
        ("China earthquake kills at least 61: Why Gansu region is so vulnerable", 6),
        ("Scores killed as earthquake strikes mountainous Chinese region", 6),
        ("Magnitude-5.8 earthquake kills at least 62 people in China", 12),
        ("China to open new Xiamen airport just across from Taiwan in January", 11),
    ]))
    assert len(uit) == 2


def test_zelfde_kop_altijd_samen():
    uit = bundel(_k("CO", [
        ("Six Colombian soldiers killed in attack near Venezuelan border", 0),
        ("Colombia’s president declares 20 FARC rebels killed in gang camp strike", 1),
        ("Six Colombian soldiers killed in attack near Venezuelan border", 3),
    ]))
    assert len(uit) == 2


def test_explosie_met_slachtoffers_een_voorval():
    uit = bundel(_k("RS", [
        ("Serbia tightens security as death toll from blasts rises to 14", 0),
        ("The deadly blast in Serbia follows fires and other incidents at European defense sites", 26),
        ("Blast at Serbia explosives factory kills 11 and injures more than 1,700", 30),
    ]))
    assert len(uit) == 1


def test_zelfde_kop_bij_twee_landen_een_keer_volledig():
    from reisadvies.melding import verdeel
    kop = "Six Colombian soldiers killed in attack near Venezuelan border"
    a = Signaal("nieuws", "CO", T, kop, "https://aj/1", "Al Jazeera")
    b = Signaal("nieuws", "VE", T - timedelta(hours=3), kop, "https://aj/2", "Al Jazeera")
    zie, verhuisd, _, _ = verdeel({"CO": [a], "VE": [b]})
    assert ("VE", "https://aj/2") in zie and zie[("VE", "https://aj/2")][0] == "CO"
    assert not verhuisd


def test_zelfde_kop_twee_keer_bij_een_land():
    from reisadvies.melding import verdeel
    kop = "Six Colombian soldiers killed in attack near Venezuelan border"
    a = Signaal("nieuws", "CO", T, kop, "https://aj/1", "Al Jazeera")
    b = Signaal("nieuws", "CO", T - timedelta(hours=3), kop, "https://aj/2", "Al Jazeera")
    _, _, extra_ook, verborgen = verdeel({"CO": [a, b]})
    assert len(verborgen) == 1 and sum(len(v) for v in extra_ook.values()) == 1


def test_nieuwsoverzicht_bij_elk_genoemd_land():
    # Verzoek eigenaar 15-12-2026: 'Bali Braces for Extreme Weather' hoort ook volledig bij Indonesië.
    from reisadvies.melding import verdeel
    kop = "Today’s Top 3 News: Serbia Factory Explosions, Bali Braces for Extreme Weather"
    a = Signaal("nieuws", "RS", T, kop, "https://tempo/1", "Tempo English")
    b = Signaal("nieuws", "ID", T, kop, "https://tempo/1", "Tempo English")
    zie, verhuisd, _, _ = verdeel({"RS": [a], "ID": [b]})
    assert not zie
    zie, verhuisd, _, _ = verdeel({"RS": [a], "ID": []})
    assert "ID" in verhuisd and not zie
