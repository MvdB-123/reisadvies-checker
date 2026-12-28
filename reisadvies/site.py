"""Statische site: startpagina met alle landen (zoeken, filteren) en per land het overzicht.

    python -m reisadvies site --uit site/            # alle landen (± 15 minuten)
    python -m reisadvies site --uit site/ TR UA IL   # alleen deze landen

Alles is gewone HTML zonder server: te openen vanaf schijf, een intranet, GitHub Pages of als
Claude-artifact. De startpagina is het bookmarkadres.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import shutil
import time
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import archief, melding, signalen
from .countries import naam
from .signalen import teksten as signaal_teksten
from .signalen import voor_land
from .model import Advies, Status
from .regios import opties as regio_opties
from .regios import regios_van
from .report import (
    RECENT_DAGEN,
    _dagen_geleden,
    _env,
    render,
    samenvatting,
    strengste,
    teksten_om_te_vertalen,
    verzamel,
)
from .vertalen import Vertalingen, maak_deepl, vertaal_nieuwe
from .sources import BRONNEN
from .sources import nl as nl_bron

PAUZE_SECONDEN = 0.5  # tussen landen: de overheidsservers niet onnodig belasten


def alle_nl_landen() -> list[str]:
    """De landen waarvoor Nederland een reisadvies heeft: dat is de lijst van de redactie."""
    return sorted(nl_bron.api_index())


def samenvat_rij(iso: str, adviezen: list[Advies], nu: datetime) -> dict:
    som = samenvatting(adviezen)
    bronnen = {}
    recent = []
    for a in adviezen:
        kleur = (
            a.landelijk.kleur.value if a.status == Status.OK and a.landelijk and a.landelijk.kleur else None
        )
        if a.status != Status.OK:
            stand = a.status.value
        elif a.landelijk is None:
            stand = "niet herkend"
        elif a.landelijk.kleur is None:
            stand = "geen kleur"
        else:
            stand = a.landelijk.soort.value
        strengste_gebied = max((g.niveau.kleur.ernst for g in a.gebieden if g.niveau.kleur), default=0)
        bronnen[a.bron] = {
            "kleur": kleur,
            "stand": stand,
            "gebieden": len(a.gebieden),
            "strengste_gebied": strengste_gebied,
            "gewijzigd": a.gewijzigd_op,
        }
        dagen = _dagen_geleden(a.gewijzigd_op, nu.date())
        if dagen is not None and dagen <= RECENT_DAGEN:
            recent.append(BRONNEN[a.bron].eigen_land)
    return {
        "iso": iso,
        "naam": naam(iso, "nl"),
        "zoek": " ".join({naam(iso, "nl"), naam(iso, "en"), iso}).lower(),
        "regios": regios_van(iso),
        "nl": som["nl_kleur"].value if som["nl_kleur"] else None,
        "bronnen": bronnen,
        "strenger": [b.eigen_land for b in BRONNEN.values() if b.naam in som["strenger"]],
        "strengere_gebieden": som["strengere_gebieden"],
        "handmatig": som["niet_beschikbaar"],
        "recent": recent,
    }


_ERNST = {0: "geen", 1: "groen", 2: "geel", 3: "oranje", 4: "rood"}
_NIET_VERGELIJKEN = {"handmatig", "fout", "n.v.t.", "niet gevonden"}  # ophaalproblemen zijn geen wijziging van het advies


def laatst_bekend(bekend: dict, vorige: list[dict], nieuwe: list[dict]) -> tuple[list[dict], dict]:
    """(basis om mee te vergelijken, bijgewerkt geheugen). Per land en overheid het laatst opgehaalde advies,
    ook als die overheid bij de vorige ronde 'niet opgehaald' was: anders viel een wijziging uit die tijd tussen
    wal en schip (04-12-2026). Eerste keer: de vorige ronde."""
    bekend = {iso: dict(b) for iso, b in (bekend or {}).items()}
    for r in vorige:
        for k, b in r["bronnen"].items():
            if b["stand"] not in _NIET_VERGELIJKEN:
                bekend.setdefault(r["iso"], {}).setdefault(k, b)
    basis = [{"iso": r["iso"], "naam": r["naam"], "bronnen": dict(bekend.get(r["iso"], {}))} for r in nieuwe]
    for r in nieuwe:
        for k, b in r["bronnen"].items():
            if b["stand"] not in _NIET_VERGELIJKEN:
                bekend.setdefault(r["iso"], {})[k] = {x: b.get(x) for x in
                                                      ("kleur", "stand", "gebieden", "strengste_gebied", "gewijzigd")}
    return basis, bekend


def wijzigingen(vorige: list[dict], nieuwe: list[dict]) -> list[dict]:
    """Wat er per land per overheid veranderd is sinds het laatst opgehaalde advies: landelijke kleur,
    strengste gebied en aantal gebieden. Niet als de wijzigingsdatum van die overheid gelijk bleef.
    Een bron die nu niet op te halen was, telt niet (en wordt de volgende keer alsnog vergeleken)."""
    oud = {r["iso"]: r for r in vorige}
    uit = []
    for r in nieuwe:
        v = oud.get(r["iso"])
        if not v:
            continue
        regels = []
        for sleutel, b in r["bronnen"].items():
            a = v["bronnen"].get(sleutel)
            if not a or a["stand"] in _NIET_VERGELIJKEN or b["stand"] in _NIET_VERGELIJKEN:
                continue
            if a.get("gewijzigd") and a.get("gewijzigd") == b.get("gewijzigd"):
                # De overheid heeft het advies niet aangepast; een verschil komt dan van de tool zelf
                # (bijvoorbeeld een verbeterde herkenning) en is geen wijziging van het reisadvies.
                # Zonder datum (Zweden bij de meeste landen) wordt wél vergeleken (besluit eigenaar 04-12-2026:
                # liever een melding te veel dan te weinig).
                continue
            naam_bron = BRONNEN[sleutel].naam
            if a["kleur"] != b["kleur"]:
                regels.append(f"{naam_bron}: landelijk {a['kleur'] or 'geen kleur'} → {b['kleur'] or 'geen kleur'}")
            if a["strengste_gebied"] != b["strengste_gebied"]:
                regels.append(
                    f"{naam_bron}: strengste gebied {_ERNST[a['strengste_gebied']]} → {_ERNST[b['strengste_gebied']]}"
                )
            elif a["gebieden"] != b["gebieden"]:
                regels.append(f"{naam_bron}: aantal afwijkende gebieden {a['gebieden']} → {b['gebieden']}")
        if regels:
            uit.append({"iso": r["iso"], "naam": r["naam"], "regels": regels})
    return uit


TRAGE_BRONNEN = ("ie", "au")
# Cloudflare Worker achter de knop 'Ververs dit land' (code: worker/ververs.js).
VERVERS_URL = "https://reisadvies-relay.martijnvdboom.workers.dev/"


def bouw(
    uit: Path,
    landen: list[str] | None = None,
    nu: datetime | None = None,
    log=print,
    vorige: Path | None = None,
    vertalingen_pad: Path | None = None,
    deepl=None,
    geschiedenis_pad: Path | None = None,
    dagelijks: bool = False,
) -> Path:
    nu = nu or datetime.now(UTC)
    landen = landen or alle_nl_landen()
    (uit / "landen").mkdir(parents=True, exist_ok=True)
    # Australië: adviezen van de vorige ronde (alleen hergebruikt als de LIVE landenlijst dezelfde datum toont).
    import os

    from .sources import au as au_bron

    if os.environ.get("AU_CACHE"):
        au_bron.laad_vorige(os.environ["AU_CACHE"])
    from .sources import de as de_bron

    if os.environ.get("DE_CACHE"):
        de_bron.laad_vorige(os.environ["DE_CACHE"])
    shutil.copytree(Path(__file__).parent / "static" / "fonts", uit / "fonts", dirs_exist_ok=True)
    # Fase 1: alles ophalen. Fase 2: vooraf vertalen, belangrijkste landen eerst. Fase 3: de pagina's schrijven.
    # Ierland en Australië lopen (in de cloud) via de leesdienst: trager en met een tempolimiet.
    # Die halen we daarom parallel aan de rest op, over alle landen heen.
    traag = [b for b in TRAGE_BRONNEN if b in BRONNEN]
    snel = [b for b in BRONNEN if b not in traag]
    alle: dict[str, list] = {}
    # Nieuws (Google News, één verzoek per seconde) en de feeds van lokale bronnen lopen tegelijk met het
    # ophalen van de reisadviezen; anders kwamen ze er na afloop nog eens 30+ minuten bij.
    from .signalen import lokale_bronnen, nieuws as _nieuws, _lokale_links

    domeinen = sorted({b["domein"] for iso in landen for b in lokale_bronnen().get(iso, [])})
    bijzaak = ThreadPoolExecutor(max_workers=16)
    feeds_klaar = [bijzaak.submit(_lokale_links, d) for d in domeinen]
    nieuws_klaar = [bijzaak.submit(_nieuws, iso) for iso in landen]
    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        later = {(iso, b): pool.submit(BRONNEN[b].haal, iso) for iso in landen for b in traag}
        for i, iso in enumerate(landen, 1):
            alle[iso] = verzamel(iso, snel)
            log(f"[{i}/{len(landen)}] {iso} {naam(iso)}")
            time.sleep(PAUZE_SECONDEN)
        for iso in landen:
            per_bron = {a.bron: a for a in alle[iso]}
            per_bron.update({b: later[(iso, b)].result() for b in traag})
            alle[iso] = [per_bron[b] for b in BRONNEN]
        # 22-12-2026: Australië niet (volledig) binnen omdat de export mislukte? Aan het eind nog één keer.
        if "au" in traag and any(a.bron == "au" and a.status.value != "ok" for iso in landen for a in alle[iso]):
            from .sources import au as _au

            if _au.herkans_export():
                opnieuw = [iso for iso in landen for a in alle[iso] if a.bron == "au" and a.status.value != "ok"]
                for iso in opnieuw:
                    alle[iso] = [BRONNEN["au"].haal(iso) if a.bron == "au" else a for a in alle[iso]]
                log(f"Australië: export bij de tweede poging binnen; {len(opnieuw)} landen opnieuw verwerkt")
            else:
                log("Australië: export ook bij de tweede poging niet binnen")
        log(f"Ierland en Australië: {sum(a.status.value == 'ok' for iso in landen for a in alle[iso] if a.bron in traag)} van {len(landen) * len(traag)} opgehaald")
    log(f"Reisadviezen opgehaald in {round((time.monotonic() - t0) / 60)} min")
    for f in [*feeds_klaar, *nieuws_klaar]:
        f.result()
    bijzaak.shutdown()
    from .signalen import herkans_nieuws

    herkans_nieuws(landen, log)  # ronde 4: mislukt nieuws één keer opnieuw, vóór de melding wordt gemaakt
    log(f"Nieuws en feeds klaar na {round((time.monotonic() - t0) / 60)} min")
    vertalingen = Vertalingen(vertalingen_pad)
    gevraagd = [
        x
        for iso in sorted(alle, key=lambda c: (-strengste(alle[c]), c))
        for x in teksten_om_te_vertalen(alle[iso])
    ]
    # Daarna pas de koppen van signalen en nieuws: de reisadviezen gaan voor als het DeepL-budget krap is.
    gevraagd += [x for iso in landen for x in signaal_teksten(iso, nu)]
    vertaal_nieuwe(deepl if deepl is not None else maak_deepl(), vertalingen, gevraagd, log)
    vertalingen.bewaar()
    rijen = []
    for iso in landen:
        adviezen = alle[iso]
        (uit / "landen" / f"{iso}.html").write_text(
            render(iso, adviezen, nu=nu, terug="../index.html", fonts="../fonts/", vertalingen=vertalingen,
                   signalen=voor_land(iso, nu), ververs_url=VERVERS_URL),
            encoding="utf-8",
        )
        rijen.append(samenvat_rij(iso, adviezen, nu))
    sig_per_land = {iso: voor_land(iso, nu) for iso in landen}
    sig = list(sig_per_land.values())
    log(
        f"Signalen: {sum(bool(x['items']) for x in sig)} landen met meldingen; nieuws: "
        f"{sum(bool(x['nieuws']) for x in sig)} landen met koppen, {sum(bool(x['nieuws_fout']) for x in sig)} niet opgehaald"
    )
    from .signalen import FEED_TELLING, UITGEFILTERD

    # Weggefilterde koppen met reden (03-12-2026): voor steekproeven door de eigenaar, niet in het overzicht.
    weg = list({(u["land"], u["kop"]): u for u in UITGEFILTERD}.values())
    weg.sort(key=lambda u: (u["land"], u["datum"]))
    (uit / "uitgefilterd.json").write_text(json.dumps(weg, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"Nieuws: {len(weg)} koppen weggefilterd (met reden in uitgefilterd.json)")

    berichten = [n for x in sig for n in x["nieuws"]]
    log(
        f"Directe artikellinks: {sum(not n.url.startswith('https://news.google.com') for n in berichten)} van "
        f"{len(berichten)} nieuwsberichten; feeds van lokale bronnen gevonden: "
        f"{FEED_TELLING.get('lokale_feeds', 0)} van {FEED_TELLING.get('lokale_bronnen', 0)}"
    )
    rijen.sort(key=lambda r: r["naam"])
    vorige_rijen = []
    if vorige and vorige.exists():
        try:
            vorige_rijen = json.loads(vorige.read_text(encoding="utf-8"))
        except ValueError:
            log(f"Vorige ronde ({vorige}) niet leesbaar; geen wijzigingen getoond.")
    oude_geschiedenis = melding.lees(geschiedenis_pad)
    basis, bekend = laatst_bekend(oude_geschiedenis.get("laatst_bekend"), vorige_rijen, rijen)
    gewijzigd = wijzigingen(basis, rijen)
    # Op de startpagina: alle wijzigingen van de afgelopen 24 uur (niet alleen sinds de vorige ronde; bij
    # meerdere rondes per dag viel een wijziging anders al na één ronde weg).
    geschiedenis = melding.werk_bij(oude_geschiedenis, nu, sig_per_land, gewijzigd)
    geschiedenis["laatst_bekend"] = bekend
    van_24u = {}
    for w in geschiedenis["wijzigingen"]:
        if datetime.fromisoformat(w["tijd"]) >= nu - melding.VENSTER:
            van_24u.setdefault(w["iso"], {"iso": w["iso"], "naam": w["naam"], "regels": []})["regels"] += w["regels"]
    bronnen = [{"sleutel": b.sleutel, "naam": b.naam, "vlag": b.vlag} for b in BRONNEN.values()]
    html = (
        _env()
        .get_template("index.html")
        .render(
            rijen=rijen,
            data=json.dumps({"rijen": rijen, "bronnen": bronnen}, ensure_ascii=False),
            bronnen=bronnen,
            gegenereerd=nu.astimezone(ZoneInfo("Europe/Amsterdam")).strftime("%d-%m-%Y %H:%M"),
            recent_dagen=RECENT_DAGEN,
            gewijzigd=sorted(van_24u.values(), key=lambda w: w['naam']),
            regio_opties=regio_opties(),
            fonts="fonts/",
            vergeleken=bool(vorige_rijen),
        )
    )
    (uit / "index.html").write_text(html, encoding="utf-8")
    (uit / "data.json").write_text(json.dumps(rijen, ensure_ascii=False, indent=1), encoding="utf-8")
    au_cache = {a.url: a.to_dict() for iso in landen for a in alle[iso] if a.bron == "au" and a.status == Status.OK and a.url}
    (uit / "au-cache.json").write_text(json.dumps(au_cache, ensure_ascii=False), encoding="utf-8")
    log(f"Australië: {sum(1 for u in au_cache if u in au_bron.LIVE_DATUM and au_bron.VORIGE.get(u, {}).get('gewijzigd_op') == au_bron.LIVE_DATUM[u])} "
        f"landen ongewijzigd volgens de live lijst (niet opnieuw opgehaald)")
    # Duitsland: details bewaren; een volgende ronde haalt alleen landen met een nieuwe lastModified op.
    # Mislukt het ophalen, dan blijven de details van de vorige ronde bewaard.
    (uit / "de-cache.json").write_text(json.dumps({**de_bron.VORIGE, **de_bron.OPGEHAALD}, ensure_ascii=False), encoding="utf-8")
    log(f"Duitsland: {len(de_bron.HERGEBRUIKT)} van {len(de_bron.OPGEHAALD)} landen ongewijzigd (niet opnieuw opgehaald)")
    # Dagelijkse melding: wat er de afgelopen 24 uur nieuw is (geschiedenis gaat mee van ronde naar ronde).
    # Controle: alleen wat er mis ging (niet opgehaald, mislukt). Alles goed: dan staat het er niet.
    extra = []
    for b in BRONNEN.values():
        mis = sorted(naam(iso) for iso in landen for a in alle[iso]
                     if a.bron == b.sleutel and a.status in (Status.HANDMATIG, Status.FOUT))
        if mis:
            # 15-12-2026: de eerste foutmelding in het log, zodat de oorzaak achteraf te zien is.
            eerste = next((a.melding for iso in landen for a in alle[iso]
                           if a.bron == b.sleutel and a.status == Status.FOUT and a.melding), "")
            if eerste:
                log(f"{b.naam}: {len(mis)} niet opgehaald, bv. {eerste[:300]}")
            extra.append(f"{b.naam}: bij {len(mis)} {'land' if len(mis) == 1 else 'landen'} niet opgehaald"
                         + (f" ({', '.join(mis)})" if len(mis) <= 10 else "")
                         + ". Daar staat 'niet opgehaald'; controleer die handmatig via de bron.")
    nieuws_fout = sorted(naam(iso) for iso, x in sig_per_land.items() if x["nieuws_fout"])
    if nieuws_fout:
        extra.append(f"Nieuws: bij {len(nieuws_fout)} {'land' if len(nieuws_fout) == 1 else 'landen'} niet opgehaald"
                     + (f" ({', '.join(nieuws_fout)})" if len(nieuws_fout) <= 10 else "") + ".")
    # 22-12-2026: een signaalbron (GDACS, Meteoalarm, weerdiensten …) die (deels) niet opgehaald is.
    from . import signalen as _sig

    for sleutel, fout in _sig.alle()[1].items():
        extra.append(f"Signalen, {_sig.BRONNEN[sleutel][0]}: {fout if fout.startswith('niet opgehaald') else 'niet opgehaald (' + fout + ')'}.")
    # 28-12-2026: ontbrekende vertalingen melden (van 25 t/m 28-12 stopten ze ongemerkt).
    if vertalingen.gemist:
        extra.append(f"Vertalingen: {vertalingen.gemist} {'tekst' if vertalingen.gemist == 1 else 'teksten'} niet vertaald "
                     "(DeepL-limiet bereikt of DeepL niet bereikbaar). Daar staat alleen de brontekst.")
    titel, md, aantal = melding.tekst(
        geschiedenis, nu, sig_per_land, vertaal=vertalingen.zoek,
        controle_regels=melding.controle(vorige_rijen, rijen, extra),
    )
    na = None if dagelijks else melding.na_de_mail(geschiedenis, nu, sig_per_land, vertalingen.zoek)
    melding.schrijf(uit, geschiedenis, titel, md, nu, dagelijks=dagelijks, na=na)
    # Voor het archief (tak 'archief', zie reisadvies/archief.py); de workflow haalt dit bestand uit de site.
    (uit / "archief-ronde.json").write_text(json.dumps({
        "tijd": nu.isoformat(),
        "nieuws": archief.records(sig_per_land, geschiedenis["gezien"], nu.isoformat(), signalen.ALLE_NIEUWS),
        "wijzigingen": [{"tijd": nu.isoformat(), **w} for w in gewijzigd],
    }, ensure_ascii=False), encoding="utf-8")
    log(f"Melding: {aantal} nieuwe regels in de laatste 24 uur.")
    return uit / "index.html"


def ververs(uit: Path, iso: str, nu: datetime | None = None, log=print, vertalingen_pad: Path | None = None, deepl=None) -> Path:
    """Eén land opnieuw ophalen en alleen die landpagina vervangen (knop 'Ververs dit land').

    `uit` bevat de huidige site (in de workflow eerst gedownload). De startpagina blijft staan tot de
    volgende volledige ronde; data.json krijgt wel de nieuwe rij van dit land."""
    nu = nu or datetime.now(UTC)
    (uit / "landen").mkdir(parents=True, exist_ok=True)
    shutil.copytree(Path(__file__).parent / "static" / "fonts", uit / "fonts", dirs_exist_ok=True)
    adviezen = verzamel(iso)
    log(f"{iso} {naam(iso)}: " + ", ".join(f"{a.bron} {a.status.value}" for a in adviezen))
    vertalingen = Vertalingen(vertalingen_pad)
    vertaal_nieuwe(
        deepl if deepl is not None else maak_deepl(), vertalingen,
        [*teksten_om_te_vertalen(adviezen), *signaal_teksten(iso, nu)], log,
    )
    vertalingen.bewaar()
    (uit / "landen" / f"{iso}.html").write_text(
        render(iso, adviezen, nu=nu, terug="../index.html", fonts="../fonts/", vertalingen=vertalingen,
               signalen=voor_land(iso, nu), ververs_url=VERVERS_URL),
        encoding="utf-8",
    )
    data = uit / "data.json"
    if data.exists():
        try:
            rijen = [r for r in json.loads(data.read_text(encoding="utf-8")) if r["iso"] != iso]
            rijen.append(samenvat_rij(iso, adviezen, nu))
            rijen.sort(key=lambda r: r["naam"])
            data.write_text(json.dumps(rijen, ensure_ascii=False, indent=1), encoding="utf-8")
        except (ValueError, KeyError):
            log("data.json niet leesbaar; alleen de landpagina is ververst.")
    melding.paginas(uit, melding.lees(uit / "geschiedenis.json"))  # meldingpagina's blijven bestaan
    log(f"Ververst: landen/{iso}.html")
    return uit / "landen" / f"{iso}.html"
