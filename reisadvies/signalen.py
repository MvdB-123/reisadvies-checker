"""Signalen: actuele meldingen over veiligheid en rampen per land (versie 1).

Criteria (afgesproken met de eigenaar, 01-12-2026):
- Bron: officiële waarschuwingssystemen. Versie 1: GDACS (VN/EU, rampen), USGS (aardbevingen),
  WHO Disease Outbreak News (uitbraken). Versie 2: persbureaus en lokale bronnen.
- Onderwerp: GDACS alleen alarm oranje of rood; USGS alleen aardbevingen vanaf kracht 6; WHO alle
  uitbraakmeldingen voor het land.
- Actueel: laatste 14 dagen, nieuwste eerst, maximaal 5 per land.
- Letterlijk: de kop van de bron, met datum en link. Niets samengevat, geen oordeel.
- Een bron die niet kon worden opgehaald, staat er als "niet opgehaald"; geen signalen is nooit
  "geen risico".

Alles wordt één keer per ronde opgehaald (drie verzoeken in totaal) en daarna per land gefilterd.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
import math
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from functools import lru_cache

from bs4 import BeautifulSoup

import threading
import time
from urllib.parse import quote

from . import http
from .countries import _sleutels, koppel, normaliseer

DAGEN = 14
MAX_PER_LAND = 5
MIN_KRACHT = 6.0

GDACS = "https://www.gdacs.org/xml/rss.xml"
USGS = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_month.geojson"
WHO = (
    "https://www.who.int/api/news/diseaseoutbreaknews"
    "?$orderby=PublicationDate%20desc&$top=60"
)
WHO_ITEM = "https://www.who.int/emergencies/disease-outbreak-news/item/"

BRONNEN = {
    "gdacs": ("GDACS (VN/EU)", "https://www.gdacs.org", "natuurrampen met alarm oranje of rood"),
    "usgs": ("USGS", "https://earthquake.usgs.gov", "aardbevingen vanaf kracht 6"),
    "who": ("WHO", "https://www.who.int/emergencies/disease-outbreak-news", "uitbraken van ziekten"),
    "meteoalarm": ("Meteoalarm", "https://meteoalarm.org", "weerwaarschuwingen code rood van de Europese weerdiensten"),
    "weerdienst": ("Weerdiensten buiten Europa (WMO-register)", "https://alertingauthority.wmo.int",
                   "waarschuwingen met de hoogste ernst ('Extreme') van officiële weerdiensten"),
}

# 22-12-2026 (akkoord eigenaar): officiële waarschuwingen van weerdiensten buiten Europa, uit het WMO-register
# van alarmerende instanties (CAP-feeds). Alleen de hoogste ernst ('Extreme', vergelijkbaar met code rood); per
# land, soort weer en dag één signaal. Niet: de VS (de nationale weerdienst geeft 'Extreme' ook voor lokale
# sneeuwstormen en tornado's; orkanen komen via GDACS). Zonder feed: o.a. Turkije, Marokko, Japan.
WEERDIENSTEN = {
    "Egypt": "https://cap-sources.s3.amazonaws.com/eg-ema-en/rss.xml",
    "Tunisia": "https://cap-sources.s3.amazonaws.com/tn-meteo-en/rss.xml",
    "India": "https://cap-sources.s3.amazonaws.com/in-imd-en/rss.xml",
    "Tanzania": "https://cap-sources.s3.amazonaws.com/tz-tma-en/rss.xml",
    "Mauritius": "https://cap-sources.s3.amazonaws.com/mu-mms-en/rss.xml",
    "Costa Rica": "https://cap-sources.s3.amazonaws.com/cr-imn-en/rss.xml",
    "Jordan": "https://cap-sources.s3.amazonaws.com/jo-meteo-en/rss.xml",
    "Ecuador": "https://cap-sources.s3.amazonaws.com/ec-inamhi-es/rss.xml",
    "Sri Lanka": "https://was.meteo.gov.lk/cap/en/rss.xml",
    "Kenya": "https://meteo.go.ke/api/cap/rss.xml",
    "Seychelles": "https://www.meteo.sc/api/cap/rss.xml",
    "Maldives": "https://cap.meteorology.gov.mv/rss/alerts/",
    "Thailand": "https://www.tmd.go.th/en/api/xml/CAP",
    "Indonesia": "https://www.bmkg.go.id/alerts/nowcast/en",
    "Chile": "https://archivos.meteochile.gob.cl/portaldmc/rss/rss.php",
    "Argentina": "https://ssl.smn.gob.ar/CAP/AR.php",
    "New Zealand": "https://alerts.metservice.com/cap/rss",
    "South Korea": "https://www.weather.go.kr/w/rss/cap/warning.do",
}
WEERDIENST_DAGEN = 3  # alleen berichten van de laatste dagen openen
WEERDIENST_MAX = 60  # per feed hoogstens zoveel waarschuwingen openen
_WEERDIENST_FOUTEN: list[str] = []

# 22-12-2026 (akkoord eigenaar): Meteoalarm, de officiële weerwaarschuwingen van de nationale weerdiensten in
# Europa. Alleen code rood ('Extreme'), zodat het bord rustig blijft. Per land, soort weer en dag één signaal,
# met de gebieden in de tekst. Aanleiding: storm Diane in Noord-Spanje (Gijón) werd gemist.
METEOALARM = "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-{}"
METEOALARM_LANDEN = {
    "austria": "Austria", "belgium": "Belgium", "bosnia-herzegovina": "Bosnia and Herzegovina",
    "bulgaria": "Bulgaria", "croatia": "Croatia", "cyprus": "Cyprus", "czechia": "Czechia", "denmark": "Denmark",
    "estonia": "Estonia", "finland": "Finland", "france": "France", "germany": "Germany", "greece": "Greece",
    "hungary": "Hungary", "iceland": "Iceland", "ireland": "Ireland", "israel": "Israel", "italy": "Italy",
    "latvia": "Latvia", "lithuania": "Lithuania", "luxembourg": "Luxembourg", "malta": "Malta",
    "moldova": "Moldova", "montenegro": "Montenegro", "netherlands": "Netherlands",
    "republic-of-north-macedonia": "North Macedonia", "norway": "Norway", "poland": "Poland",
    "portugal": "Portugal", "romania": "Romania", "serbia": "Serbia", "slovakia": "Slovakia",
    "slovenia": "Slovenia", "spain": "Spain", "sweden": "Sweden", "switzerland": "Switzerland",
    "ukraine": "Ukraine", "united-kingdom": "United Kingdom",
}
_METEOALARM_FOUTEN: list[str] = []
_PER_LAND_FOUTEN = {"meteoalarm": _METEOALARM_FOUTEN, "weerdienst": _WEERDIENST_FOUTEN}


# --- Nieuws (versie 2a): persbureaus en internationale media via Google News --------------------
# Afspraak met de eigenaar (01-12-2026): alleen deze bronnen; de kop moet de landnaam én een
# veiligheidswoord bevatten. Selectie op trefwoorden, dus zonder oordeel en niet volledig.
NIEUWS_SITES = {
    "apnews.com": "AP", "reuters.com": "Reuters", "afp.com": "AFP", "france24.com": "France 24",
    "bbc.com": "BBC", "aljazeera.com": "Al Jazeera", "dw.com": "DW",
    "rnz.co.nz": "RNZ", "abc.net.au": "ABC (Australië)",
    # 22-12-2026 (akkoord eigenaar): Euronews bericht veel over Europees weer en noemt het land in de kop
    # ("Storm Diane batters western Europe as Spain braces for 12-metre waves").
    "euronews.com": "Euronews",
}


# Eigen nieuwsfeeds van media: die geven de directe link naar het artikel (Google News geeft een
# doorverwijzing). Ze bevatten alleen de laatste berichten, dus Google blijft de bron voor 14 dagen;
# staat dezelfde kop in de eigen feed, dan nemen we die link.
EIGEN_FEEDS = [
    "https://feeds.bbci.co.uk/news/world/rss.xml",
    "https://feeds.bbci.co.uk/news/world/africa/rss.xml",
    "https://feeds.bbci.co.uk/news/world/asia/rss.xml",
    "https://feeds.bbci.co.uk/news/world/europe/rss.xml",
    "https://feeds.bbci.co.uk/news/world/latin_america/rss.xml",
    "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml",
    "https://www.aljazeera.com/xml/rss/all.xml",
    "https://www.france24.com/en/rss",
    "https://rss.dw.com/rdf/rss-en-all",
    "https://www.rnz.co.nz/rss/world.xml",
    "https://www.rnz.co.nz/rss/pacific.xml",
    "https://www.abc.net.au/news/feed/2942460/rss.xml",
]


def _kop_sleutel(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", normaliseer(t)).strip()


FEED_TELLING: dict[str, int] = {"lokale_bronnen": 0, "lokale_feeds": 0}


def _snel(url: str) -> str | None:
    """Eén poging, korte time-out: voor het zoeken naar feeds (geen herhaalpogingen nodig)."""
    try:
        r = http._sessie.get(url, timeout=6)
    except Exception:  # noqa: BLE001
        return None
    return r.text if r.status_code == 200 else None


def _feed_van_site(domein: str) -> str | None:
    """Zoek de nieuwsfeed van een site: eerst de vaste plekken (/feed, /rss), dan de link in de homepage."""
    for pad in ("/feed/", "/rss", "/rss.xml"):
        t = _snel(f"https://{domein}{pad}")
        if t and ("<rss" in t[:2000] or "<feed" in t[:2000] or "<rdf" in t[:2000].lower()):
            return f"https://{domein}{pad}"
    t = _snel(f"https://{domein}/")
    if t:
        alt = BeautifulSoup(t, "lxml").find("link", rel="alternate", type=re.compile(r"rss|atom"))
        if alt and alt.get("href"):
            from urllib.parse import urljoin

            return urljoin(f"https://{domein}/", alt["href"])
    return None


def _links_uit_feed(url: str) -> dict[str, str]:
    t = _snel(url)
    if not t:
        return {}
    uit: dict[str, str] = {}
    for it in BeautifulSoup(t, "xml").find_all(["item", "entry"]):
        titel = it.find("title").get_text(strip=True) if it.find("title") else ""
        link = it.find("link")
        href = (link.get_text(strip=True) or link.get("href", "")) if link else ""
        if titel and href.startswith("http"):
            uit.setdefault(_kop_sleutel(titel), href.split("?at_medium=")[0])
    return uit


@lru_cache(maxsize=1)
def _internationale_links() -> dict[str, str]:
    uit: dict[str, str] = {}
    for url in EIGEN_FEEDS:
        for k, v in _links_uit_feed(url).items():
            uit.setdefault(k, v)
    return uit


@lru_cache(maxsize=256)
def _lokale_links(domein: str) -> dict[str, str]:
    FEED_TELLING["lokale_bronnen"] += 1
    feed = _feed_van_site(domein)
    if not feed:
        return {}
    FEED_TELLING["lokale_feeds"] += 1
    return _links_uit_feed(feed)


def directe_links(iso: str) -> dict[str, str]:
    """{genormaliseerde kop: directe artikellink} uit de eigen feeds van de internationale media en van de
    lokale bronnen van dít land. Een feed die faalt of niet bestaat: dan blijft de link via Google News."""
    uit = dict(_internationale_links())
    for b in lokale_bronnen().get(iso, []):
        for k, v in _lokale_links(b["domein"]).items():
            uit.setdefault(k, v)
    return uit


@lru_cache(maxsize=1)
def lokale_bronnen() -> dict[str, list[dict]]:
    """Engelstalige lokale bronnen per land, uit de lijst van de eigenaar
    ('Nieuwsbronnen veiligheidsmonitor reisadviezen', 01-12-2026). Alleen Engels: de trefwoorden zijn Engels."""
    import json
    from pathlib import Path

    return json.loads((Path(__file__).parent / "data_nieuwsbronnen.json").read_text(encoding="utf-8"))
NIEUWS_ZOEK = ('(curfew OR "state of emergency" OR "state of disaster" OR disaster OR coup OR airstrike OR attack OR evacuation OR airport '
               'OR earthquake OR clashes OR protests OR killed OR explosion OR border)')
from .trefwoorden import (  # noqa: E402
    TE_BREED, TREFWOORDEN as NIEUWS_WOORDEN, extra_namen, reden_uitgesloten, zonder_andere_betekenis,
)

# Koppen die de landnaam en een trefwoord hadden maar toch zijn weggefilterd, met de reden: voor steekproeven
# door de eigenaar (uitgefilterd.json op de site), niet voor het overzicht.
UITGEFILTERD: list[dict] = []
_uitgefilterd_slot = threading.Lock()

MAX_NIEUWS = 5
GOOGLE_NIEUWS = "https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
_nieuws_slot = threading.Lock()
_nieuws_laatste = 0.0


@dataclass
class Signaal:
    bron: str  # sleutel uit BRONNEN
    land: str  # landnaam zoals de bron hem schrijft (om te koppelen)
    datum: datetime
    kop: str  # letterlijk
    url: str
    ernst: str = ""  # bv. 'oranje', 'rood', 'M 6.4'
    tekst: str = ""  # korte letterlijke tekst uit de bron (intro), Engels
    ook: list = field(default_factory=list)  # zelfde bericht bij andere media: [(bron, url, kop), ...]
    taal: str = "en"  # taal van de kop (voor DeepL); de weerdienst van Ecuador schrijft Spaans

    def ook_media(self) -> list[tuple[str, str, str]]:
        """'Ook bij': elk ander medium één keer (niet het medium van de getoonde kop zelf)."""
        gezien, uit = {self.ernst}, []
        for b, u, k in self.ook:
            if b not in gezien:
                gezien.add(b)
                uit.append((b, u, k))
        return uit


def _gdacs() -> list[Signaal]:
    s = BeautifulSoup(http.text(GDACS), "xml")
    uit = []
    for it in s.find_all("item"):
        niveau = (it.find("alertlevel") or it.find("gdacs:alertlevel"))
        niveau = niveau.get_text(strip=True) if niveau else ""
        if niveau not in ("Orange", "Red"):
            continue
        land = it.find("country")
        datum = it.find("pubDate")
        if not land or not datum:
            continue
        for naam in re.split(r",\s*", land.get_text(strip=True)):
            uit.append(
                Signaal(
                    "gdacs",
                    naam,
                    parsedate_to_datetime(datum.get_text(strip=True)),
                    it.find("title").get_text(strip=True),
                    it.find("link").get_text(strip=True).replace("http://", "https://"),
                    {"Orange": "oranje", "Red": "rood"}[niveau],
                    _kort((it.find("description").get_text(" ", strip=True) if it.find("description") else "")),
                )
            )
    return uit


def _meteoalarm_feed(tekst: str, land: str) -> list[Signaal]:
    """Code rood uit één Meteoalarm-feed (Atom): één signaal per soort weer en dag, de gebieden in de tekst."""
    groepen: dict[tuple[str, str], list[dict]] = {}
    for e in re.findall(r"<entry>(.*?)</entry>", tekst, re.S):
        veld = {k: html.unescape(v.strip()) for k, v in re.findall(r"<cap:(\w+)>([^<]*)</cap:\1>", e)}
        if veld.get("severity") != "Extreme" or veld.get("status", "Actual") != "Actual":
            continue
        titel = re.search(r"<title>([^<]*)</title>", e)
        gebied = re.search(r'<link title="[^"]*" href="([^"]+)"', e)
        if not titel or not veld.get("sent"):
            continue
        item = {"kop": html.unescape(titel.group(1).strip()), "gebied": veld.get("areaDesc", ""),
                "url": html.unescape(gebied.group(1)) if gebied else "https://meteoalarm.org",
                "datum": datetime.fromisoformat(veld["sent"].replace("Z", "+00:00"))}
        dag = (veld.get("onset") or veld["sent"])[:10]
        groepen.setdefault((veld.get("event", ""), dag), []).append(item)
    uit = []
    for (soort, dag), items in groepen.items():
        items.sort(key=lambda x: x["datum"])
        gebieden = list(dict.fromkeys(x["gebied"] for x in items if x["gebied"]))
        uit.append(Signaal("meteoalarm", land, items[0]["datum"], items[0]["kop"],
                           f"{items[0]['url']}&onset={dag}&event={quote(soort)}", "rood",
                           _kort(f"Areas: {', '.join(gebieden)}.") if gebieden else ""))
    return uit


def _meteoalarm() -> list[Signaal]:
    _METEOALARM_FOUTEN.clear()
    uit = []
    for slug, land in METEOALARM_LANDEN.items():
        try:
            uit += _meteoalarm_feed(http.text(METEOALARM.format(slug)), land)
        except Exception:  # noqa: BLE001 - per land; de ontbrekende landen worden gemeld
            _METEOALARM_FOUTEN.append(land)
    if len(_METEOALARM_FOUTEN) == len(METEOALARM_LANDEN):
        raise RuntimeError("geen enkele feed opgehaald")
    return uit


def _cap_velden(tekst: str, naam: str) -> list[str]:
    return [html.unescape(x.strip()) for x in re.findall(rf"<(?:\w+:)?{naam}>([^<]*)</(?:\w+:)?{naam}>", tekst)]


def _cap_waarschuwing(tekst: str) -> dict | None:
    """Een CAP-bericht: de Engelse <info> als die er is, anders de eerste. None als het geen actuele 'Extreme' is."""
    if (_cap_velden(tekst, "status") or ["Actual"])[0] != "Actual" or "Cancel" in _cap_velden(tekst, "msgType"):
        return None
    infos = re.findall(r"<(?:\w+:)?info>(.*?)</(?:\w+:)?info>", tekst, re.S) or [tekst]
    info = next((i for i in infos if (_cap_velden(i, "language") or [""])[0].lower().startswith("en")), infos[0])
    if (_cap_velden(info, "severity") or [""])[0] != "Extreme":
        return None
    verzonden = (_cap_velden(tekst, "sent") or [""])[0]
    if not verzonden:
        return None
    soort = (_cap_velden(info, "event") or [""])[0]
    return {"soort": soort, "kop": (_cap_velden(info, "headline") or [soort])[0] or soort,
            "gebieden": _cap_velden(info, "areaDesc"),
            "datum": datetime.fromisoformat(verzonden.replace("Z", "+00:00")),
            "dag": ((_cap_velden(info, "onset") or [verzonden])[0] or verzonden)[:10],
            "taal": ((_cap_velden(info, "language") or ["en"])[0] or "en")[:2].lower()}


def _cap_links(tekst: str, grens: datetime) -> list[str]:
    """Links naar de CAP-berichten in een RSS- of Atom-feed, alleen van na grens (zonder datum: wel)."""
    uit = []
    for _, it in re.findall(r"<(item|entry)\b[^>]*>(.*?)</\1>", tekst, re.S):
        link = re.search(r"<link>([^<]+)</link>", it) or re.search(r'<link[^>]*href="([^"]+)"', it)
        datum = re.search(r"<(?:pubDate|updated)>([^<]+)</", it)
        try:
            d = parsedate_to_datetime(datum.group(1)) if datum else None
        except (TypeError, ValueError):
            try:
                d = datetime.fromisoformat(datum.group(1).strip().replace("Z", "+00:00"))
            except ValueError:
                d = None
        if link and (d is None or d >= grens):
            uit.append(html.unescape(link.group(1).strip()))
    return list(dict.fromkeys(uit))[:WEERDIENST_MAX]


def _weerdienst_groepen(land: str, waarschuwingen: list[tuple[str, dict]]) -> list[Signaal]:
    """Per soort weer en dag één signaal: de kop van de eerste waarschuwing letterlijk, de gebieden in de tekst."""
    groepen: dict[tuple[str, str], list[tuple[str, dict]]] = {}
    for url, w in waarschuwingen:
        groepen.setdefault((w["soort"].lower(), w["dag"]), []).append((url, w))
    uit = []
    for items in groepen.values():
        items.sort(key=lambda x: x[1]["datum"])
        url, eerste = items[0]
        gebieden = list(dict.fromkeys(g for _, w in items for g in w["gebieden"] if g))
        uit.append(Signaal("weerdienst", land, eerste["datum"], eerste["kop"], url, "hoogste ernst",
                           _kort(f"Areas: {', '.join(gebieden)}.") if gebieden else "",
                           taal=eerste.get("taal", "en") if eerste.get("taal") in ("en", "es", "fr") else "en"))
    return uit


def _weerdiensten() -> list[Signaal]:
    from concurrent.futures import ThreadPoolExecutor

    _WEERDIENST_FOUTEN.clear()
    grens = datetime.now(UTC) - timedelta(days=WEERDIENST_DAGEN)

    def een_land(land_url: tuple[str, str]) -> list[Signaal]:
        land, feed = land_url
        try:
            links = _cap_links(http.text(feed), grens)
        except Exception:  # noqa: BLE001 - per land; de ontbrekende landen worden gemeld
            _WEERDIENST_FOUTEN.append(land)
            return []
        gevonden = []
        for url in links:
            try:
                w = _cap_waarschuwing(http.text(url))
            except Exception:  # noqa: BLE001 - één bericht dat niet opent, slaan we over
                continue
            if w:
                gevonden.append((url, w))
        return _weerdienst_groepen(land, gevonden)

    with ThreadPoolExecutor(6) as pool:
        uit = [s for lijst in pool.map(een_land, WEERDIENSTEN.items()) for s in lijst]
    if len(_WEERDIENST_FOUTEN) == len(WEERDIENSTEN):
        raise RuntimeError("geen enkele feed opgehaald")
    return uit


def _usgs() -> list[Signaal]:
    uit = []
    for f in http.json(USGS).get("features", []):
        p = f.get("properties", {})
        if (p.get("mag") or 0) < MIN_KRACHT or not p.get("place"):
            continue
        land = p["place"].rsplit(",", 1)[-1].strip()
        uit.append(
            Signaal(
                "usgs",
                land,
                datetime.fromtimestamp(p["time"] / 1000, UTC),
                p.get("title") or f"M {p['mag']} - {p['place']}",
                p.get("url", ""),
                f"M {p['mag']:.1f}",
                " ".join(
                    x for x in (
                        f"PAGER alert level: {p['alert']}." if p.get("alert") else "",
                        f"Felt reports: {p['felt']}." if p.get("felt") else "",
                    ) if x
                ),
            )
        )
    return uit


def _who() -> list[Signaal]:
    uit = []
    for v in http.json(WHO).get("value", []):
        kop = (v.get("OverrideTitle") or v.get("Title") or "").strip()
        # 'Ziekte – Land' of 'Ziekte- Land'; een streepje zonder spatie (Guinea-Bissau) splitst niet.
        delen = re.split(r"\s*[–-]\s+|\s+[–-]\s*", kop)
        if len(delen) < 2 or not v.get("PublicationDate"):
            continue
        for naam in re.split(r",|\band\b", delen[-1]):
            uit.append(
                Signaal(
                    "who",
                    naam.strip(),
                    datetime.fromisoformat(v["PublicationDate"].replace("Z", "+00:00")),
                    kop,
                    WHO_ITEM + v.get("UrlName", ""),
                    tekst=_kort(BeautifulSoup(v.get("Summary") or v.get("Overview") or "", "lxml").get_text(" ", strip=True)),
                )
            )
    return uit


def _kort(tekst: str, lengte: int = 320) -> str:
    """De eerste zinnen letterlijk; alleen aan het eind ingekort, met ' …'."""
    t = " ".join(tekst.split())
    if len(t) <= lengte:
        return t
    zinnen, uit = re.split(r"(?<=[.!?])\s+", t), ""
    for z in zinnen:
        if len(uit) + len(z) + 1 > lengte:
            break
        uit = (uit + " " + z).strip()
    return (uit or t[:lengte].rsplit(" ", 1)[0]) + " …"


def teksten(iso: str, nu: datetime | None = None) -> list[tuple[str, str]]:
    """(taal, tekst) om vooraf te vertalen: kop en intro van elk signaal."""
    uit = []
    r = voor_land(iso, nu)
    for s in [*r["items"], *r["nieuws"]]:
        uit.append((s.taal, s.kop))
        if s.tekst:
            uit.append(("en", s.tekst))
    return uit


@lru_cache(maxsize=1)
def alle() -> tuple[dict[str, list[Signaal]], dict[str, str]]:
    """({bron: signalen}, {bron: foutmelding}). Eén keer per ronde."""
    signalen, fouten = {}, {}
    for sleutel, functie in (("gdacs", _gdacs), ("usgs", _usgs), ("who", _who), ("meteoalarm", _meteoalarm),
                             ("weerdienst", _weerdiensten)):
        try:
            signalen[sleutel] = functie()
        except Exception as e:  # noqa: BLE001 - een bron die faalt, tonen we als 'niet opgehaald'
            signalen[sleutel] = []
            fouten[sleutel] = f"{type(e).__name__}"
    if _METEOALARM_FOUTEN and "meteoalarm" not in fouten:
        fouten["meteoalarm"] = "niet opgehaald voor " + ", ".join(_METEOALARM_FOUTEN)
    if _WEERDIENST_FOUTEN and "weerdienst" not in fouten:
        fouten["weerdienst"] = "niet opgehaald voor " + ", ".join(sorted(_WEERDIENST_FOUTEN))
    return signalen, fouten


@lru_cache(maxsize=1024)
def _landnamen(iso: str, alle: bool = False) -> list[str]:
    """Genormaliseerde namen van het land: eerst de officiële (Babel), dan de extra namen uit trefwoorden.py
    (andere schrijfwijzen, bijvoeglijke vorm, hoofdstad, steden, gebieden), in die volgorde. Zonder de namen
    die voor dit land te breed zijn (TE_BREED), tenzij alle=True."""
    officieel = sorted({n for n in _sleutels(iso, "en") if len(n) > 3}, key=len, reverse=True)
    extra = [normaliseer(n) for n in extra_namen(iso)]
    namen = list(dict.fromkeys([*officieel, *[n for n in extra if n]]))
    return namen if alle else [n for n in namen if n not in TE_BREED.get(iso, ())]


VOORZETSELS = {"in", "near", "off", "at", "across", "outside", "on", "into"}
# 'X strike/attack/drone … Y': Y is het gebeurtenisland.
AANVALSWOORDEN = {"strike", "strikes", "struck", "attack", "attacks", "attacked", "drone", "drones", "missile",
                  "missiles", "shelling", "airstrike", "airstrikes", "bombing", "raid", "raids"}
# Een land vóór deze woorden bepaalt het gebeurtenisland niet ('German embassy in Kyiv', '15 French nationals').
DIPLOMATIEK = {"embassy", "embassies", "ambassador", "ambassadors", "envoy", "envoys", "consulate", "diplomat",
               "diplomats", "nationals", "citizens"}
# Ronde 4: groepen zijn geen plaats ('killed in Houthi attack in Saudi Arabia' gebeurt in Saoedi-Arabië).
ACTOREN = {"houthi", "houthis", "hezbollah", "hamas", "taliban"}
# Een bijvoeglijke naam vóór deze woorden is wel een plek: 'in Saudi military exercise'.
# Niet 'airspace': 'Russian airspace violation' is een schending dóór Rusland, elders.
LEGERPLEK = {"military exercise", "military exercises", "military drills", "military base", "exercise",
             "exercises", "drills"}
# Ronde 3: 'gunfire from Myanmar', 'Cambodia border fence': daar gebeurt het niet.
NIET_HIER = {"from"}
GRENS = {"border", "borders"}
# 06-12-2026: een land dat reageert, is niet waar het gebeurt ('Israel condemns attack on Greek church').
REACTIE = {"condemns", "condemn", "condemned", "denounces", "denounced", "slams", "deplores", "mourns",
           "welcomes", "welcomed", "hails", "praises"}
GRENS_PLAATS = {"city", "cities", "town", "towns", "village", "villages", "region", "area", "areas", "state",
                "province", "district"}


@lru_cache(maxsize=200_000)
def _vermelding(iso: str, kop: str) -> tuple[int, int]:
    """Sterkste vermelding van een land in een kop: (gewicht, -positie); (0, …) als het land er niet in staat.
    4 = naam met in/near/off/at/across/outside/on/into ervoor; 3 = naam ná een aanvalswoord ('Russia strikes
    heart of Kyiv'); 2 = gewone land-, stads- of streeknaam; 1 = bijvoeglijk naamwoord (Russian, Kenyan).
    Een naam direct vóór embassy/ambassador/envoy/nationals telt niet ('German embassy'), en ook niet na
    'ambassador to' of 'envoy to' ('Ukraine's Ambassador to Australia'), na 'from' ('gunfire from Myanmar') of
    vóór 'border' ('Cambodia border fence'): dat zegt niet waar het gebeurt (ronde 3)."""
    from .trefwoorden import BIJVOEGLIJK, gebeurtenis_plaatsen

    # Leestekens als scheiding bewaren: in 'Detained in United States, Embassy Says' hoort 'Embassy' niet bij de naam.
    kop = re.sub(r"\bU\.?S\.?(?=\W|$)", "United States", kop)  # 'detained in US' (hoofdletters: het land)
    kop = re.sub(r"\bU\.?K\.?(?=\W|$)", "United Kingdom", kop)
    norm = f" {zonder_andere_betekenis(iso, normaliseer(re.sub(r'[,;:–—|]', ' zzscheiding ', kop)))} "
    beste = (0, -10**6)
    for n in dict.fromkeys([*_landnamen(iso), *gebeurtenis_plaatsen(iso)]):
        for m in re.finditer(re.escape(f" {n} "), norm):
            na = norm[m.end() - 1:].split()[:2]
            grens = na and na[0] in GRENS and not (na[1:2] and na[1] in GRENS_PLAATS)  # 'Mexico border city' telt wel
            if na and (na[0] in DIPLOMATIEK or na[0] in REACTIE or grens
                       or (na[0] == "s" and na[1:2] and na[1] in DIPLOMATIEK)):
                continue
            voor = [w for w in norm[: m.start()].split() if w != "the"]
            if voor and (voor[-1] in NIET_HIER or voor[-2:] in (["ambassador", "to"], ["envoy", "to"],
                                                                ["ambassadors", "to"], ["envoys", "to"])):
                continue
            if n in BIJVOEGLIJK or n in ACTOREN or (na and na[0] == "s"):
                # Bijvoeglijk, een groep (Houthi) of een bezitsvorm (Syria's): geen plaats. Wel zwaarder als er
                # een plek van het leger op volgt ('in Saudi military exercise').
                # 06-12-2026: ook na een voorzetsel, als er geen aanvalswoord op volgt ('at Indian temple', 'in Saudi
                # crash'); 'in Russian attack' zegt niet waar het gebeurt.
                gewicht = 3 if (" ".join(na) in LEGERPLEK or (na and na[0] in LEGERPLEK)
                                or (n in BIJVOEGLIJK and voor and voor[-1] in VOORZETSELS
                                    and not (na and na[0] in AANVALSWOORDEN))) else 1
            elif voor and voor[-1] in VOORZETSELS:
                gewicht = 4
            elif any(w in AANVALSWOORDEN for w in voor):
                gewicht = 3
            else:
                gewicht = 2
            beste = max(beste, (gewicht, -m.start()))
    return beste


def gebeurtenisland(koppen: str | list[str], landen: list[str], ook_mogelijk: list[str] = ()) -> str:
    """Bij welk land hoort een bericht dat bij meerdere landen staat? Het land met de sterkste vermelding
    (zie _vermelding), over alle koppen van het voorval; bij gelijkspel het land dat het eerst in de kop staat.
    ook_mogelijk: landen die het bericht (nog) niet hebben maar wel in de kop staan ('detained in Congo'); zo'n
    land wint alleen bij een duidelijk sterkere vermelding dan alle landen die het bericht al hebben."""
    koppen = [koppen] if isinstance(koppen, str) else list(koppen)

    def score(iso: str) -> tuple[int, int]:
        return max((_vermelding(iso, k) for k in koppen), default=(0, -10**6))

    eigen = max(landen, key=score)
    anders = [i for i in ook_mogelijk if i not in landen]
    if anders:
        beste_ander = max(anders, key=score)
        if score(beste_ander)[0] > score(eigen)[0]:
            return beste_ander
    return eigen


def noemt_land(iso: str, kop: str, afkorting: bool = False) -> bool:
    """Staat een naam van dit land in de kop (zonder zinsdelen die voor dit land iets anders betekenen)?
    afkorting: ook 'US' en 'UK' in hoofdletters (voor de 'Zie'-regel; bij het ophalen niet, anders komt al het
    nieuws waarin de VS iets doen bij de VS)."""
    if afkorting:
        kop = re.sub(r"\bU\.?S\.?(?=\W|$)", "United States", kop)
        kop = re.sub(r"\bU\.?K\.?(?=\W|$)", "United Kingdom", kop)
    norm = f" {zonder_andere_betekenis(iso, normaliseer(kop))} "
    return any(f" {n} " in norm for n in _landnamen(iso))


# 25-12-2026: bij de BBC gaat 'Canterbury' of 'Christchurch' meestal over Engeland. Daar telt alleen de landnaam zelf.
BRITSE_PLAATSNAMEN = {"NZ": ("bbc.com", "bbc.co.uk")}


def _noemt_officieel(iso: str, kop: str) -> bool:
    norm = f" {normaliseer(kop)} "
    return any(f" {n} " in norm for n in _sleutels(iso, "en") if len(n) > 3)


# Ronde 4: nieuws dat niet is opgehaald, wordt na de hele ronde één keer opnieuw geprobeerd (herkans_nieuws).
_herkansing: dict[str, tuple[list, str]] = {}
NIEUWS_FOUTMELDING: dict[str, str] = {}  # land -> foutmelding (voor het log)
ALLE_NIEUWS: dict[str, list] = {}  # land -> alle voorvallen van deze ronde (het bord toont er MAX_NIEUWS)


def nieuws(iso: str) -> tuple[list[Signaal], str]:
    """(berichten, fout) voor één land: koppen van de vaste lijst media, laatste DAGEN dagen."""
    return _herkansing.get(iso) or _nieuws_eenmaal(iso)


def _nieuws_cache_clear() -> None:
    _nieuws_eenmaal.cache_clear()
    _herkansing.clear()
    ALLE_NIEUWS.clear()


nieuws.cache_clear = _nieuws_cache_clear  # type: ignore[attr-defined]


STOP_NA = 3  # herkansingen die op rij mislukken: dan weigert Google nog steeds en stoppen we


def herkans_nieuws(landen, log=print, pauze: float = 30.0) -> list[str]:
    """Landen waarvan het nieuws niet is opgehaald: na een korte pauze één keer opnieuw, langs dezelfde weg
    (geen andere route, geen andere User-Agent; docs/bronnen.md). Geeft de landen die daarna nog mislukken."""
    mis = [iso for iso in landen if nieuws(iso)[1]]
    if not mis:
        return []
    for iso in mis:
        log(f"Nieuws {iso} niet opgehaald: {NIEUWS_FOUTMELDING.get(iso, nieuws(iso)[1])}")
    log(f"Nieuws: {len(mis)} landen over {round(pauze)} s opnieuw proberen")
    time.sleep(pauze)
    nog, op_rij = [], 0
    for n, iso in enumerate(mis):
        if op_rij >= STOP_NA:
            # Google weigert nog steeds (04-12-2026: HTTP 503 bij alle 226 landen; één voor één opnieuw proberen
            # duurde langer dan de 90 minuten van de ronde, die daardoor helemaal mislukte). De rest blijft
            # 'niet opgehaald' en staat zo onderaan de melding.
            log(f"Nieuws: {op_rij} herkansingen op rij mislukt; {len(mis) - n} landen niet opnieuw geprobeerd")
            nog += mis[n:]
            break
        _herkansing[iso] = _nieuws_eenmaal.__wrapped__(iso)
        if _herkansing[iso][1]:
            nog.append(iso)
            op_rij += 1
            log(f"Nieuws {iso} ook bij de tweede poging niet opgehaald: {NIEUWS_FOUTMELDING.get(iso, '')}")
        else:
            op_rij = 0
    log(f"Nieuws: {len(mis) - len(nog)} van {len(mis)} alsnog opgehaald")
    return nog


@lru_cache(maxsize=512)
def _nieuws_eenmaal(iso: str) -> tuple[list[Signaal], str]:
    global _nieuws_laatste
    namen = _landnamen(iso)
    if not namen:
        return [], ""
    # In de zoekopdracht: de twee kortste officiële namen (meestal de gangbare) en de eerste zes extra namen.
    officieel = sorted((n for n in namen if n in _sleutels(iso, "en")), key=len)[:2]
    extra = [n for n in namen if n not in _sleutels(iso, "en")][:6]
    zoek = " OR ".join(f'"{n}"' for n in dict.fromkeys([*officieel, *extra]))
    # Google News geeft maximaal 100 berichten per zoekopdracht; één grote bron verdringt dan de rest.
    lokaal = {b["domein"]: b for b in lokale_bronnen().get(iso, [])}
    groepen = [
        (["apnews.com"], True), (["reuters.com"], True),
        ([d for d in NIEUWS_SITES if d not in ("apnews.com", "reuters.com")], True),
    ]
    if lokaal:
        # Lokale media: zonder de lange trefwoordenlijst in de zoekopdracht (Google negeert dan de site-filter);
        # de trefwoorden en de landnaam worden daarna in de kop gecontroleerd.
        groepen.append((list(lokaal), False))
    items, fout = [], ""
    for groep, met_naam in groepen:
        sites = " OR ".join(f"site:{d}" for d in groep)
        q = f"({zoek}) ({sites}) when:{DAGEN}d"  # trefwoorden filteren we achteraf (lange zoekopdracht = Google negeert delen)
        for poging in range(2):
            with _nieuws_slot:  # rustig aan: één verzoek per seconde
                wacht = 1.0 - (time.monotonic() - _nieuws_laatste)
                if wacht > 0:
                    time.sleep(wacht)
                _nieuws_laatste = time.monotonic()
            try:
                items += BeautifulSoup(http.text(GOOGLE_NIEUWS.format(q=quote(q))), "xml").find_all("item")
                break
            except Exception as e:  # noqa: BLE001
                fout = type(e).__name__
                NIEUWS_FOUTMELDING[iso] = str(e)[:300]
                time.sleep(5)
        else:
            return [], fout
    grens = datetime.now(UTC) - timedelta(days=DAGEN)
    uit = []
    for it in items:
        bron = it.find("source")
        domein = (bron.get("url", "") if bron else "").split("//")[-1].removeprefix("www.").rstrip("/")
        naam_bron = NIEUWS_SITES.get(domein)
        is_lokaal = False
        if not naam_bron:
            b = lokaal.get(domein) or next((v for k, v in lokaal.items() if domein.endswith("." + k) or k.endswith("." + domein)), None)
            if b:
                naam_bron = b["naam"] + (" (staatsgebonden)" if b.get("staatsgebonden") == "Ja" else "")
                is_lokaal = True
        titel = it.find("title").get_text(strip=True) if it.find("title") else ""
        if bron is not None:
            for sep in (" - ", " | "):  # naam van de bron achter de kop weghalen
                if titel.endswith(sep + bron.get_text(strip=True)):
                    titel = titel[: -len(sep + bron.get_text(strip=True))]
        # Rubrieken achter de kop weghalen ('… - Society - Egypt', '… - War on Gaza'): korte stukjes na ' - '.
        delen = titel.split(" - ")
        while len(delen) > 1 and len(delen[-1]) <= 30:
            delen.pop()
        titel = " - ".join(delen)
        try:
            datum = parsedate_to_datetime(it.find("pubDate").get_text(strip=True))
        except Exception:  # noqa: BLE001
            continue
        if not (naam_bron and datum >= grens and NIEUWS_WOORDEN.search(titel)):
            continue
        if domein in BRITSE_PLAATSNAMEN.get(iso, ()) and not _noemt_officieel(iso, titel):
            continue  # Canterbury, Christchurch en Wellington liggen ook in Engeland
        reden = ""
        if not noemt_land(iso, titel):
            if not any(f" {n} " in f" {normaliseer(titel)} " for n in _landnamen(iso, alle=True)):
                continue  # gaat niet over dit land
            reden = "naam betekent hier iets anders (bv. 'Congo' zonder toevoeging, 'Anglo American')"
        reden = reden or reden_uitgesloten(titel, datum.year)
        if reden:
            with _uitgefilterd_slot:
                UITGEFILTERD.append({"land": iso, "datum": datum.isoformat(), "bron": naam_bron, "kop": titel,
                                     "reden": reden})
            continue
        link = directe_links(iso).get(_kop_sleutel(titel)) or it.find("link").get_text(strip=True)
        uit.append(Signaal("nieuws", iso, datum, titel, link, naam_bron))
    uniek = {s.kop: s for s in uit}
    alle = bundel(sorted(uniek.values(), key=lambda s: s.datum, reverse=True))
    ALLE_NIEUWS[iso] = alle  # voor het archief: alle voorvallen, niet alleen de 5 van het bord
    return alle[:MAX_NIEUWS], ""


# --- Hetzelfde bericht bij meerdere media samenvoegen ----------------------------------------------------
_STOP = set("a an the of in on at to for and or as by with from after over into is are was were be has have had "
            "its it this that says say said amid near new more than up down out about against".split())
_GETAL = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
          "nine": "9", "ten": "10"}
ZELFDE_DREMPEL = 0.45  # aandeel (gewogen) gedeelde woorden; getest op koppen uit UA, IL, LB, PS en IR
ZELFDE_UREN = 36


# Woorden die voor het samenvoegen hetzelfde betekenen.
_ZELFDE_WOORD = {"protesters": "protest", "protester": "protest", "protests": "protest", "protesting": "protest",
                 "demonstrators": "protest", "demonstrations": "protest", "demonstration": "protest",
                 "journalistic": "journalist", "journalists": "journalist", "reporter": "journalist",
                 "reporters": "journalist", "correspondent": "journalist", "correspondents": "journalist",
                 "riot": "unrest", "riots": "unrest", "rioting": "unrest", "rioters": "unrest", "clashes": "unrest",
                 "clash": "unrest",
                 # 05-12-2026: drie koppen over dezelfde racistische moord in Frankrijk bleven los staan.
                 "racist": "racism", "racists": "racism", "racially": "racism", "racial": "racism",
                 "honors": "tribute", "honours": "tribute", "honored": "tribute", "honoured": "tribute",
                 "tributes": "tribute", "homage": "tribute", "commemorates": "tribute", "commemorated": "tribute"}


def _stam(w: str) -> str:
    w = _ZELFDE_WOORD.get(w, w)
    w = _GETAL.get(w, w)
    if w.isdigit():
        return w
    for achter in ("ing", "ed"):
        if w.endswith(achter) and len(w) > len(achter) + 2:
            return w[: -len(achter)]
    if w.endswith("s") and len(w) > 3:
        w = w[:-1]
    if w.endswith("e") and len(w) > 3:
        w = w[:-1]
    return w


# Tweede regel (ronde 2): twee koppen binnen ZELFDE_UREN die 2 of meer onderscheidende woorden delen, gaan over
# hetzelfde voorval. Onderscheidend = alles behalve stopwoorden, de woorden hieronder (komen in heel veel koppen
# voor) en de naam van het land zelf (officiële naam en bijvoeglijke vorm; steden en groepen tellen wél).
GEWOON = set("""
official officials people police government military army forces force troops security president minister
ministry prime country state states nation national week day days year years month months hour hours 24
report reports news world war wars attack attacks attacked kill kills killed killing dead death deaths strike
strikes least man men woman women first second last more most warn warns warned urge urges urged call calls
called set make take back still us uk eu un amid over after against new latest live update updates video
photos watch could would will may should can what why how where who when injured injures injuring
toll rise rises rising old all
wounded hurt ambassador ambassadors summon summons summoned
detained detains arrested arrests arrest
""".split())
# 11-12-2026: de formules 'EXCLUSIVE:', 'documents show' en 'sources say' zijn geen onderwerp (een kerncentrale in
# Rusland en een mijnongeval in Chili werden één voorval). Alleen de vaste formule: 'air show' blijft onderscheidend.
_FORMULE = re.compile(r"\bexclusive\b|\bdocuments? show(s|ed)?\b|\bsources? (say|says|said)\b", re.IGNORECASE)
# Gewone trefwoorden (ronde 2): de algemene woorden over geweld tellen niet als onderscheidend. Specifieke
# termen (cyberattack, protest, flood, ebola …) wel.
from .trefwoorden import CATEGORIEEN as _CAT  # noqa: E402

GEWOON |= {w for c in ("Gewapend geweld en oorlog", "Raketten, drones en explosieven", "Terrorisme en aanslagen",
                       "Criminaliteit en ontvoering", "Reizen, grenzen en vervoer") for t in _CAT[c] for w in t.split()}
MIN_ONDERSCHEIDEND = 2
# Over landen heen (dagelijkse melding) strenger: 3 woorden, en geen enkele land- of bijvoeglijke naam telt mee
# ('migrant boat' in Kreta en in Mauritanië; 'Russia border' in Letland en in Estland).
MIN_ONDERSCHEIDEND_LANDEN = 3


@lru_cache(maxsize=1)
def trefwoord_stammen() -> frozenset[str]:
    """Alle woorden uit de trefwoorden (over landen heen geen onderscheidende woorden)."""
    return frozenset(_stam(w) for lijst in _CAT.values() for t in lijst for w in t.split())


@lru_cache(maxsize=1)
def alle_landwoorden() -> frozenset[str]:
    """Woorden van alle officiële landnamen en bijvoeglijke vormen."""
    from .trefwoorden import BIJVOEGLIJK

    uit = {_stam(w) for b in BIJVOEGLIJK for w in b.split()}
    for iso in _alle_iso():
        uit |= _eigen_woorden(iso)
    return frozenset(uit)


def _alle_iso() -> list[str]:
    from babel import Locale

    return [k for k in Locale("en").territories if len(k) == 2 and k.isalpha()]


@lru_cache(maxsize=1024)
def _eigen_woorden(iso: str) -> frozenset[str]:
    """Woorden van de eigen landnaam en bijvoeglijke vorm (die staan in bijna elke kop van dat land)."""
    from .trefwoorden import BIJVOEGLIJK

    try:
        namen = [*_sleutels(iso, "en"), *(n for n in extra_namen(iso) if n in BIJVOEGLIJK)]
    except Exception:  # noqa: BLE001 - onbekend land
        return frozenset()
    return frozenset(_stam(w) for n in namen for w in normaliseer(n).split())


def onderscheidend(kop: str, eigen: set[str] = frozenset()) -> set[str]:
    """Bijvoeglijke vormen (Israeli, Russian) zijn geen eigennamen en tellen niet."""
    from .trefwoorden import BIJVOEGLIJK

    bijv = {_stam(w) for b in BIJVOEGLIJK for w in b.split()}
    return {w for w in _woorden(kop) if w not in _GEWOON_STAM and w not in eigen and w not in bijv}


def _woorden(kop: str) -> set[str]:
    # 'US' en 'UK' in hoofdletters zijn landen, 'us' is ook een voornaamwoord: voluit schrijven.
    kop = re.sub(r"\bU\.?S\.?(?=\W|$)", "United States", kop)
    kop = re.sub(r"\bU\.?K\.?(?=\W|$)", "United Kingdom", kop)
    kop = _FORMULE.sub(" ", kop).lower().replace("\u2019", "'").replace("'s", "")
    # 02-01-2027: '6,211' is één getal. Los geknipt deelde 'Bali airport records 6,211 aircraft movements during
    # holidays' een '6' met 'six civilians killed during new year truce' en stond het onder Oekraïne.
    kop = re.sub(r"(?<=\d),(?=\d{3}\b)", "", kop)
    return {_stam(w) for w in re.findall(r"[a-z0-9]+", kop) if w not in _STOP and (len(w) > 1 or w.isdigit())}


# Rampen: koppen over dezelfde soort ramp op dezelfde plek (een stad of streek uit de lijst extra namen) binnen
# RAMP_UREN gaan over hetzelfde voorval, ook als de woorden verder verschillen ('Storm pummels Southern
# California' en 'Rain totals set records in California'). Ziektes: alleen dezelfde ziekte.
RAMP_UREN = 72
RAMP_SOORTEN = {
    "weer": ["storm", "storms", "tropical storm", "cyclone", "hurricane", "typhoon", "flood", "floods", "flooding",
             "flash flood", "flash floods", "landslide", "landslides", "mudslide", "mudslides", "rain", "rains",
             "rainfall", "snowstorm", "blizzard"],
    "beving": ["earthquake", "quake", "aftershock", "aftershocks", "tsunami"],
    "vulkaan": ["volcano", "volcanic", "eruption", "erupts", "erupted", "ash cloud"],
    "brand": ["wildfire", "wildfires", "bushfire", "bushfires", "forest fire", "forest fires"],
    "hitte": ["heatwave", "heat wave", "drought"],
    **{z: [z] for z in ["cholera", "ebola", "mpox", "dengue", "malaria", "measles", "marburg", "bird flu",
                        "avian influenza", "plague", "yellow fever", "zika"]},
}
_RAMP_PATROON = {k: re.compile(r"\b(?:" + "|".join(re.escape(w) for w in v) + r")\b", re.I) for k, v in RAMP_SOORTEN.items()}
# Voorvallen die twee woorden nodig hebben (03-12-2026): grenssluiting en scheepsramp. Hier telt ook de naam van
# het land zelf als plek ('Estonia closes its border' en 'Estonia seals Russia border' zijn één voorval).
VOORVAL_PAREN = {
    "grenssluiting": (r"\bborders?\b", r"\b(?:close|closes|closed|closing|shut|shuts|seal|seals|sealed)\b"),
    "scheepsramp": (r"\b(?:boat|boats|ship|ships|vessel|vessels|tanker|tankers)\b",
                    r"\b(?:capsize|capsizes|capsized|sink|sinks|sinking|sunk|sank)\b"),
}
_PAAR_PATROON = {k: (re.compile(a, re.I), re.compile(b, re.I)) for k, (a, b) in VOORVAL_PAREN.items()}
# 14-12-2026 (verzoek eigenaar): een ontploffing bij een fabriek of depot is één voorval, ook als de koppen weinig
# woorden delen ('Serbia explosion: Death toll rises to 14' en 'Serbia blast survivors recall shock'). Telt als
# de kop een fabriekswoord of slachtofferwoord heeft ('death toll from blasts rises to 14') of '<land> explosion/blast' (niet 'Brazil blasts …': dat is 'bekritiseert'). Niet bij een aanval (drones, raketten, bommen):
# in een oorlog zijn ontploffingen in hetzelfde land vaak verschillende voorvallen.
_EXPLOSIE = re.compile(r"\b(?:explosions?|blasts?)\b", re.I)
_EXPLOSIE_PLEK = re.compile(r"\b(?:factory|factories|plant|depot|munitions|explosives|industrial|facility|facilities"
                            r"|warehouse|refinery|defen[cs]e sites?|death toll|deadly|killed|kills|dead|injured"
                            r"|injures|survivors|victims)\b", re.I)
_AANVAL = re.compile(r"\b(?:drones?|strikes?|attacks?|attacked|missiles?|shelling|bombs?|bombing|rockets?|shells?"
                     r"|suicide|terror\w*|gunmen|militants?)\b", re.I)


# Woorden met een vaste gelijke betekenis (_ZELFDE_WOORD: clashes = unrest) zijn niet gewoon.
_GEWOON_STAM = {_stam(w) for w in GEWOON if w not in _ZELFDE_WOORD} | (set(GEWOON) - set(_ZELFDE_WOORD))


# 14-12-2026 (verzoek eigenaar: minder herhaling): een storm met een naam ('Cyclone Kaani') is één voorval, waar
# hij ook is; bij een aardbeving telt de naam van het land ook als plek ('earthquake in northwest China').
# Niet los 'storm': ook een werkwoord ('Militants storm Canadian-run gold mine') en 'Storm Shadow' (raket).
_STORMNAAM = re.compile(r"\b(?i:cyclone|hurricane|typhoon|tropical storm)\s+([A-Z][a-z]{2,})\b")
_GEEN_STORMNAAM = {"Warning", "Warnings", "Season", "Damage", "Surge", "Watch", "Death", "Deaths", "Hits", "Kills",
                   "Leaves", "Brings", "Lashes", "Batters", "Makes", "Victims", "Relief", "Recovery", "Aid", "Toll",
                   "Alert", "Alerts", "Shelter", "Shelters", "Center", "Centre", "Path", "Track", "Tracker", "The",
                   "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "Season"}


def _ramp(kop: str, plekken: list[str], landnamen: list[str] = ()) -> tuple[set[str], set[str]]:
    """(soorten ramp of voorval, plekken) in een kop."""
    norm = f" {normaliseer(kop)} "
    soorten = {k for k, p in _RAMP_PATROON.items() if p.search(kop)}
    namen = {m.group(1).lower() for m in _STORMNAAM.finditer(kop) if m.group(1) not in _GEEN_STORMNAAM}
    if namen:
        return {f"storm:{n}" for n in namen}, {"naam"}  # alleen de naam: Kaani en Yani zijn verschillende stormen
    paren = {k for k, (a, b) in _PAAR_PATROON.items() if a.search(kop) and b.search(kop)}
    plek = {p for p in plekken if f" {p} " in norm}
    if _EXPLOSIE.search(kop) and not _AANVAL.search(kop) and (
            _EXPLOSIE_PLEK.search(kop) or any(re.search(rf" {re.escape(n)} (?:explosions?|blast)\b", norm) for n in landnamen)):
        paren.add("explosie")
    if paren or "beving" in soorten:
        # 'China' en 'Chinese' zijn hetzelfde land (bundel werkt per land)
        plek |= {"land" for n in landnamen if f" {n} " in norm}
    return soorten | paren, plek


# Ronde 3: welke kop van een bundel wordt getoond? De ernstigste, niet per se de nieuwste.
_AANTAL_WOORD = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
                 "ten": 10, "dozens": 24, "scores": 40, "hundreds": 200, "thousands": 2000}
_SLACHTOFFER = r"(?:killed|dead|deaths|died|injured|wounded|hurt|missing|stolen|displaced|evacuated|kidnapped|abducted)"
_GETAL_RE = r"(\d[\d,.]*|" + "|".join(_AANTAL_WOORD) + r")"
_AANTAL_SLACHTOFFERS = re.compile(
    rf"\b{_GETAL_RE}\b(?:\s+[\w'-]+){{0,3}}?\s+{_SLACHTOFFER}\b"
    rf"|\b(?:kills?|killing|toll\b.{{0,40}}?\b(?:rises to|climbs to|jumps to|reaches|hits|at|of))\s+"
    rf"(?:at least |more than |over |nearly )?{_GETAL_RE}\b", re.IGNORECASE)
_ERNST_ZWAAR = re.compile(rf"\b({_SLACHTOFFER}|death toll|explosions?|evacuat\w*|clos(es|ed|ure)|bombing|"
                          r"shot dead|massacre)\b", re.IGNORECASE)


def _getal(t: str) -> int:
    t = t.lower()
    if t in _AANTAL_WOORD:
        return _AANTAL_WOORD[t]
    try:
        return int(float(t.replace(",", "").rstrip(".")))
    except ValueError:
        return 0


def zwaarte(kop: str) -> tuple[int, int]:
    """(niveau, aantal) van een kop: 3 = slachtoffers, gestolen, explosie, evacuatie of sluiting; 2 = een ander
    hard kernwoord; 1 = een overig hard woord; 0 = geen. Aantal: het hoogste getal bij een slachtofferwoord
    ('17 killed', 'death toll rises to 10', '125,000 files stolen'). Alleen om te kiezen welke letterlijke kop
    vooraan staat; er wordt niets beoordeeld of samengevat."""
    from .trefwoorden import HARD_EXTRA, HARD_KERN

    aantal = max((_getal(next(g for g in m.groups() if g)) for m in _AANTAL_SLACHTOFFERS.finditer(kop)), default=0)
    if _ERNST_ZWAAR.search(kop) or aantal:
        niveau = 3
    elif HARD_KERN.search(kop):
        niveau = 2
    elif HARD_EXTRA.search(kop):
        niveau = 1
    else:
        niveau = 0
    return niveau, aantal


def kies_hoofd(berichten: list[Signaal]) -> Signaal:
    """De getoonde kop van een bundel: nooit een staatsgebonden bron als er een andere bij zit; dan de
    ernstigste (zwaarte); bij gelijke zwaarte de nieuwste."""
    vrij = [s for s in berichten if "(staatsgebonden)" not in s.ernst]
    return max(vrij or berichten, key=lambda s: (zwaarte(s.kop), s.datum))


def bundel(berichten: list[Signaal]) -> list[Signaal]:
    """Koppen over hetzelfde voorval samenvoegen (de ernstigste vooraan, zie kies_hoofd; de rest in .ook).

    Twee koppen gaan over hetzelfde als ze binnen ZELFDE_UREN vallen en een groot deel van hun woorden delen.
    Woorden die in bijna alle koppen van dit land staan (de landnaam, 'attack', 'war') tellen weinig mee;
    zeldzame woorden (een stad, een aantal doden, 'bus station') tellen zwaar. Daarnaast voor rampen: zelfde
    soort ramp en zelfde plek binnen RAMP_UREN (zie RAMP_SOORTEN).
    """
    w = [_woorden(s.kop) for s in berichten]
    plekken = [p for p in dict.fromkeys(normaliseer(n) for s in berichten[:1] for n in extra_namen(s.land)) if p]
    try:
        landnamen = _landnamen(berichten[0].land) if berichten else []
    except Exception:  # noqa: BLE001 - onbekend land (bv. in een test): dan alleen de steden en streken
        landnamen = []
    rampen = [_ramp(s.kop, plekken, landnamen) for s in berichten]
    eigen = _eigen_woorden(berichten[0].land) if berichten else set()
    kern = [onderscheidend(s.kop, eigen) for s in berichten]
    # Woorden die in veel koppen van dit land staan ('Israeli', 'settler' bij de Palestijnse gebieden), zijn
    # niet onderscheidend: meer dan een kwart van de koppen, en meer dan 6.
    kern_df: dict[str, int] = {}
    for t in kern:
        for x in t:
            kern_df[x] = kern_df.get(x, 0) + 1
    vaak = {x for x, d in kern_df.items() if d > max(6, len(kern) / 4)}
    kern = [t - vaak for t in kern]
    df: dict[str, int] = {}
    for t in w:
        for x in t:
            df[x] = df.get(x, 0) + 1
    idf = {x: math.log((len(w) + 1) / d) for x, d in df.items()}

    def gewicht(t: set[str]) -> float:
        return sum(idf[x] for x in t)

    groepen: list[list[int]] = []
    for i, s in enumerate(berichten):
        def lijkt(j: int) -> float:
            uren = abs((berichten[j].datum - s.datum).total_seconds()) / 3600
            (soort_i, plek_i), (soort_j, plek_j) = rampen[i], rampen[j]
            if uren <= RAMP_UREN and soort_i & soort_j and plek_i & plek_j:
                return 1.0
            if uren > ZELFDE_UREN:
                return 0.0
            noemer = min(gewicht(w[i]), gewicht(w[j]))
            return gewicht(w[i] & w[j]) / noemer if noemer else 0.0

        # De groep waar de kop gemiddeld het meest op lijkt (gemiddeld over álle koppen in de groep, zodat een
        # groep niet via één tussenkop uitdijt naar een ander voorval).
        score, beste = max(((sum(lijkt(j) for j in g) / len(g), n) for n, g in enumerate(groepen)), default=(0.0, -1))
        # 14-12-2026: dezelfde kop binnen ZELFDE_UREN (artikel opnieuw geplaatst) hoort altijd bij dezelfde groep.
        gelijk = [n for n, g in enumerate(groepen) if any(
            normaliseer(berichten[j].kop) == normaliseer(s.kop)
            and abs((berichten[j].datum - s.datum).total_seconds()) <= ZELFDE_UREN * 3600 for j in g)]
        if gelijk:
            score, beste = 1.0, gelijk[0]
        if score >= ZELFDE_DREMPEL:
            groepen[beste].append(i)
        else:
            groepen.append([i])
    # Stap 2 (ronde 2): groepen samenvoegen als een kop uit de ene en een kop uit de andere binnen ZELFDE_UREN
    # MIN_ONDERSCHEIDEND onderscheidende woorden delen ('Global Affairs cyberattack' en 'data stolen in cyberattack').
    groepen = _voeg_samen_op_woorden(groepen, berichten, kern)
    uit = []
    for g in groepen:
        hoofd = kies_hoofd([berichten[i] for i in g])
        hoofd.ook = [(berichten[i].ernst, berichten[i].url, berichten[i].kop) for i in g if berichten[i] is not hoofd]
        uit.append(hoofd)
    return uit


def _deelt_woorden(a: Signaal, b: Signaal, ka, kb, minimum: int = MIN_ONDERSCHEIDEND) -> bool:
    """ka en kb: de woorden van één kop (set), of per kop van een gebundeld bericht (list van sets): dan moet
    één kop van a met één kop van b genoeg woorden delen (niet de woorden van alle koppen bij elkaar)."""
    uren = abs((a.datum - b.datum).total_seconds()) / 3600
    if uren > ZELFDE_UREN:
        return False
    la = ka if isinstance(ka, list) else [ka]
    lb = kb if isinstance(kb, list) else [kb]
    return any(len(x & y) >= minimum for x in la for y in lb)


def _voeg_samen_op_woorden(groepen: list[list[int]], berichten: list[Signaal], kern: list[set[str]],
                           minimum: int = MIN_ONDERSCHEIDEND) -> list[list[int]]:
    """Twee groepen samenvoegen als minstens de helft van de koppenparen (één uit elke groep) de woordregel haalt.
    De helft, en niet één paar: anders ontstaat via tussenkoppen een keten van verschillende voorvallen."""
    groepen = [list(g) for g in groepen]

    def deel(x: list[int], y: list[int]) -> float:
        raak = sum(_deelt_woorden(berichten[i], berichten[j], kern[i], kern[j], minimum) for i in x for j in y)
        return raak / (len(x) * len(y))

    while True:
        beste = max(((deel(groepen[x], groepen[y]), x, y) for x in range(len(groepen))
                     for y in range(x + 1, len(groepen))), default=(0.0, 0, 0))
        if beste[0] < 0.5:
            break
        _, x, y = beste
        groepen[x] = sorted(groepen[x] + groepen.pop(y))
    return sorted(groepen, key=lambda g: g[0])


def voor_land(iso: str, nu: datetime | None = None) -> dict:
    """Signalen voor één land: {'items': [...], 'bronnen': [...], 'fouten': {...}}."""
    nu = nu or datetime.now(UTC)
    grens = nu - timedelta(days=DAGEN)
    signalen, fouten = alle()
    items: list[Signaal] = []
    for lijst in signalen.values():
        per_naam: dict[str, list[Signaal]] = {}
        for s in lijst:
            per_naam.setdefault(s.land, []).append(s)
        for naam, groep in per_naam.items():
            if koppel(iso, "en", {naam: True}):
                items += [s for s in groep if s.datum >= grens]
    # Dezelfde aardbeving bij GDACS en USGS: één keer tonen (GDACS heeft het alarmniveau).
    gdacs_tijden = [s.datum for s in items if s.bron == "gdacs" and "earthquake" in s.kop.lower()]
    items = [
        s for s in items
        if not (s.bron == "usgs" and any(abs((s.datum - t).total_seconds()) < 3600 for t in gdacs_tijden))
    ]
    uniek = {(s.bron, s.url): s for s in items}
    items = sorted(uniek.values(), key=lambda s: s.datum, reverse=True)[:MAX_PER_LAND]
    nieuwsberichten, nieuws_fout = nieuws(iso)
    return {
        "items": items,
        "nieuws": nieuwsberichten,
        "nieuws_fout": nieuws_fout,
        "nieuws_bronnen": sorted(set(NIEUWS_SITES.values())),
        "nieuws_lokaal": [b["naam"] for b in lokale_bronnen().get(iso, [])],
        "bronnen": [{"sleutel": k, "naam": n, "url": u, "wat": w} for k, (n, u, w) in BRONNEN.items()],
        # Meteoalarm en de weerdiensten per land: een land dat niet opgehaald is, alleen bij dat land melden.
        "fouten": {BRONNEN[k][0]: v for k, v in fouten.items()
                   if not (k in _PER_LAND_FOUTEN and v.startswith("niet opgehaald voor ")
                           and not any(koppel(iso, "en", {n: True}) for n in _PER_LAND_FOUTEN[k]))},
        "dagen": DAGEN,
        "alles": "\n\n".join(f"{s.kop}\n{s.tekst}".strip() for s in items),
    }
