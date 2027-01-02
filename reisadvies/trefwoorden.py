"""Trefwoorden en extra landnamen voor het nieuws in 'Signalen'.

Eén plek, zodat de redactie de lijst kan nalezen en aanvullen (zie ook docs/signalen.md). De bronnen zijn
Engelstalig; de trefwoorden dus ook. Een kop telt mee als hij een naam van het land bevat én een
trefwoord, en geen woord uit NIET_RELEVANT.
"""

from __future__ import annotations

import re

# --- Trefwoorden per categorie ------------------------------------------------------------------------
CATEGORIEEN: dict[str, list[str]] = {
    "Gewapend geweld en oorlog": [
        "war", "fighting", "clash", "clashes", "offensive", "invasion", "incursion", "airstrike", "air strike",
        "strike", "strikes", "struck", "shelling", "bombardment", "barrage", "artillery", "gunfire", "firefight",
        "troops", "militia", "militias", "rebels", "insurgents", "insurgency", "ceasefire", "truce", "escalation",
        "frontline", "front line",
    ],
    "Raketten, drones en explosieven": [
        "missile", "missiles", "ballistic", "rocket", "rockets", "drone", "drones", "intercept", "intercepted",
        "interceptor", "air defence", "air defense", "bomb", "bombs", "bombing", "car bomb", "explosion",
        "explosions", "explosive", "blast", "blasts", "grenade", "grenades", "landmine", "landmines", "mine",
        "ied", "detonated", "unexploded",
        # 05-12-2026 (gemist: F-16 neergestort bij de Straat van Hormuz)
        "shot down", "shoots down", "downed",
    ],
    "Terrorisme en aanslagen": [
        "terror", "terrorist", "terrorism", "attack", "attacks", "attacked", "attacker", "suicide bomber",
        "gunman", "gunmen", "shooting", "mass shooting", "stabbing", "jihadist", "isis", "islamic state",
        "al-qaeda", "al-shabaab", "boko haram", "hostage", "hostages", "plot",
    ],
    "Onrust en politiek": [
        "coup", "state of emergency", "emergency", "martial law", "curfew", "protest", "protests", "protesters",
        "riot", "riots", "unrest", "uprising", "crackdown", "clampdown", "tear gas", "general strike",
        "election violence", "assassination", "assassinated", "arrested", "detained",
    ],
    "Criminaliteit en ontvoering": [
        "kidnap", "kidnapped", "kidnapping", "abducted", "abduction", "cartel", "gang", "gangs", "murder",
        "killed", "killing", "dead", "deaths", "casualties", "wounded", "injured", "piracy", "pirates",
    ],
    "Rampen en weer": [
        "earthquake", "quake", "aftershock", "tsunami", "volcano", "volcanic", "eruption", "erupts", "ash cloud",
        "flood", "floods", "flooding", "flash flood", "landslide", "mudslide", "cyclone", "hurricane", "typhoon",
        "tropical storm", "storm", "wildfire", "wildfires", "bushfire", "forest fire", "heatwave", "drought",
        "disaster", "state of disaster", "evacuation", "evacuate", "evacuated", "evacuates", "blizzard", "avalanche",
        "monsoon", "sandstorm", "dam collapse",
    ],
    "Gezondheid": [
        "outbreak", "epidemic", "pandemic", "cholera", "ebola", "mpox", "dengue", "malaria", "measles",
        "marburg", "bird flu", "avian influenza", "plague", "yellow fever", "zika", "chikungunya", "polio", "nipah",
        "lassa", "typhoid", "meningitis", "quarantine",
    ],
    "Reizen, grenzen en vervoer": [
        "airport", "airports", "airspace", "flights cancelled", "flights suspended", "border", "borders",
        "border closed", "border crossing", "closed", "shut down", "blockade", "lockdown", "travel ban",
        "travel warning", "travel advisory", "tourists", "tourist", "flights grounded", "air traffic control",
        "rail strike", "ferry",
        # 05-12-2026: luchtvaartongelukken
        "plane crash", "plane crashes", "jet crash", "jet crashes", "helicopter crash", "helicopter crashes",
        "aircraft crash", "air crash", "crash-lands", "crash landing", "emergency landing",
    ],
    "Consulair": ["consulate", "foreign nationals", "foreigners", "stranded"],
    "Infrastructuur en voorzieningen": [
        "blackout", "power outage", "power cut", "internet shutdown", "cyberattack", "gps jamming", "looting",
        "fuel shortage",
        # 05-12-2026 (gemist: CIA en FBI gehackt door China). Niet 'hack' los: 'travel hack'.
        "hackers", "hacked", "hacking", "cyber attack", "cyber-attack", "data breach",
    ],
}

# Koppen met deze woorden tellen niet mee: dieren, showbizz, opinie en overlijdensberichten (sport: STERK_WEG).
NIET_RELEVANT_WOORDEN = [
    "bear", "bears", "cub", "cubs", "dog", "dogs", "cat", "cats", "animal", "animals", "wildlife", "zoo",
    "park director", "fans", "goal", "actor", "actress",
    "singer", "celebrity", "film", "movie", "music", "concert", "album", "award", "oscar", "dies at",
    "died aged", "obituary", "recipe", "fashion", "opinion", "editorial", "coach", "podcast", "recap",
    "years of", "stock", "stocks", "shares", "earnings", "profit", "road deaths",
    # 03-12-2026 (opdracht eigenaar): sport, economie, rechtszaken en achtergrond
    "fireworks", "parades", "defence industry", "defense industry",
    "nickel", "stake", "markets", "levy", "pact", "carbon", "tailings", "crypto",
    "sentenced", "jailed", "extradited", "extradites", "extradition", "scandal", "fugitives",
    "mourn", "decades", "who is", "songs of", "toxic waste",
    # ronde 2: cultuur (niet 'heritage' los: 'strike hits UNESCO heritage site' moet kunnen blijven)
    "art", "unesco recognition", "heritage list", "heritage status",
    # 14-12-2026 (verzoek eigenaar): bankzaken ('Banks scramble to block a credit card rate cap as Washington eyes a
    # crackdown'). Niet los 'bank(s)': West Bank, river banks.
    "credit card", "credit cards", "rate cap", "interest rate", "interest rates",
]


def _patroon(woorden: list[str]) -> re.Pattern:
    delen = sorted({re.escape(w).replace(r"\ ", r"\s+") for w in woorden}, key=len, reverse=True)
    return re.compile(r"\b(?:" + "|".join(delen) + r")\b", re.IGNORECASE)


TREFWOORDEN = _patroon([w for lijst in CATEGORIEEN.values() for w in lijst])
NIET_RELEVANT = _patroon(NIET_RELEVANT_WOORDEN)

# --- Extra namen per land ---------------------------------------------------------------------------
# Naast de officiële naam (Engels, uit Babel): andere schrijfwijzen, bijvoeglijke vorm, hoofdstad, grote
# steden en gebieden waar vaak iets speelt. Gescheiden door komma's (namen van meerdere woorden mogen).
ALIASSEN: dict[str, str] = {
    # Midden-Oosten
    "AE": "UAE, Emirati, Emirates, Dubai, Abu Dhabi, Sharjah",
    "BH": "Bahraini, Manama",
    "IL": "Israeli, Tel Aviv, Jerusalem, Haifa, Eilat, Golan",
    "IQ": "Iraqi, Baghdad, Erbil, Basra, Mosul, Kurdistan, Kirkuk",
    "IR": "Iranian, Tehran, Isfahan, Shiraz, Strait of Hormuz",
    "JO": "Jordanian, Amman, Aqaba, Petra",
    "KW": "Kuwaiti, Kuwait City",
    "LB": "Lebanese, Beirut, Hezbollah, Tyre, Sidon, Bekaa",
    "OM": "Omani, Muscat, Salalah, Strait of Hormuz, Musandam",
    "PS": "Palestinian, Palestinians, Gaza, West Bank, Ramallah, Jenin, Nablus, Hamas",
    "QA": "Qatari, Doha",
    "SA": "Saudi, Riyadh, Jeddah, Mecca, Medina",
    "SY": "Syrian, Damascus, Aleppo, Idlib, Homs, Latakia",
    "TR": "Turkish, Turkiye, Türkiye, Istanbul, Ankara, Antalya, Izmir, Hatay, Gaziantep",
    "YE": "Yemeni, Houthi, Houthis, Sanaa, Aden, Red Sea",
    # Noord-Afrika
    "DZ": "Algerian, Algiers",
    "EG": "Egyptian, Cairo, Sinai, Sharm el-Sheikh, Hurghada, Luxor, Alexandria",
    "LY": "Libyan, Tripoli, Benghazi",
    "MA": "Moroccan, Rabat, Casablanca, Marrakech, Marrakesh, Fez, Tangier, Agadir",
    "SD": "Sudanese, Khartoum, Darfur, Port Sudan, El Fasher, Kordofan",
    "TN": "Tunisian, Tunis, Djerba, Sousse",
    # Afrika bezuiden de Sahara
    "CG": "Brazzaville, Pointe-Noire",
    "CD": "Congolese, DRC, DR Congo, Kinshasa, Goma, North Kivu, South Kivu, Ituri",
    "ET": "Ethiopian, Addis Ababa, Tigray, Amhara, Oromia",
    "KE": "Kenyan, Nairobi, Mombasa",
    "ML": "Malian, Bamako",
    "MZ": "Mozambican, Maputo, Cabo Delgado",
    "NG": "Nigerian, Lagos, Abuja, Borno",
    "SN": "Senegalese, Dakar",
    "SO": "Somali, Mogadishu, Somaliland, Puntland",
    "SS": "South Sudanese, Juba",
    "TZ": "Tanzanian, Zanzibar, Dar es Salaam, Arusha, Kilimanjaro",
    "UG": "Ugandan, Kampala",
    "ZA": "South African, Johannesburg, Cape Town, Durban, Pretoria",
    # Azië
    "AF": "Afghan, Kabul, Kandahar, Taliban",
    "BD": "Bangladeshi, Dhaka",
    "CN": "Chinese, Beijing, Shanghai, Hong Kong",
    "ID": "Indonesian, Jakarta, Bali, Lombok, Papua, Java, Sumatra",
    "IN": "Indian, New Delhi, Delhi, Mumbai, Kashmir, Manipur, Goa",
    "KH": "Cambodian, Phnom Penh, Siem Reap",
    "LK": "Sri Lankan, Colombo",
    "MM": "Myanmar, Burmese, Yangon, Naypyidaw, Rakhine, Shan",
    "MV": "Maldivian, Male",
    "NP": "Nepalese, Nepali, Kathmandu, Pokhara",
    "PH": "Philippine, Filipino, Manila, Mindanao, Cebu",
    "PK": "Pakistani, Islamabad, Karachi, Lahore, Peshawar, Balochistan, Khyber Pakhtunkhwa",
    "TH": "Thai, Bangkok, Phuket, Chiang Mai, Pattaya, Krabi, Koh Samui",
    "VN": "Vietnamese, Hanoi, Ho Chi Minh City, Saigon, Da Nang",
    "MY": "Malaysian, Kuala Lumpur, Sabah, Penang",
    "JP": "Japanese, Tokyo, Osaka, Kyoto",
    "KR": "South Korean, Seoul, Busan",
    "KP": "North Korean, Pyongyang",
    "TW": "Taiwanese, Taipei",
    # Europa en Kaukasus
    "UA": "Ukrainian, Kyiv, Kiev, Kharkiv, Odesa, Odessa, Zaporizhzhia, Dnipro, Lviv, Donetsk, Crimea",
    "RU": "Russian, Moscow, St Petersburg, Belgorod, Kursk",
    "BY": "Belarusian, Minsk",
    "GE": "Georgian, Tbilisi, Abkhazia, South Ossetia",
    "AM": "Armenian, Yerevan",
    "AZ": "Azerbaijani, Baku, Nagorno-Karabakh",
    "GR": "Greek, Athens, Crete, Rhodes",
    "ES": "Spanish, Madrid, Barcelona, Canary Islands, Tenerife, Mallorca",
    "FR": "French, Paris, Marseille, Corsica",
    "IT": "Italian, Rome, Milan, Naples, Sicily",
    "DE": "German, Berlin, Munich",
    "GB": "British, London, Northern Ireland",
    # Oceanië (25-12-2026, gemist: natuurbrand en noodtoestand in Christchurch en Selwyn). RNZ noemt het eigen land
    # bijna nooit in de kop.
    "NZ": "Christchurch, Canterbury, Auckland, Queenstown, Wellington, Rotorua, Selwyn",
    # Amerika
    "MX": "Mexican, Mexico City, Cancun, Tulum, Playa del Carmen, Acapulco, Sinaloa, Chiapas, Guerrero, Jalisco",
    "US": "American, Washington, New York, Los Angeles, Florida, California, U.S.",
    "CU": "Cuban, Havana",
    "DO": "Dominican, Santo Domingo, Punta Cana",
    "HT": "Haitian, Port-au-Prince",
    "JM": "Jamaican, Kingston, Montego Bay",
    "VE": "Venezuelan, Caracas",
    "CO": "Colombian, Bogota, Medellin, Cartagena",
    "EC": "Ecuadorian, Quito, Guayaquil",
    "PE": "Peruvian, Lima, Cusco",
    "BR": "Brazilian, Rio de Janeiro, Sao Paulo, Brasilia",
    "SR": "Surinamese, Paramaribo",
    "CW": "Curacao, Willemstad",
    "AW": "Aruban, Oranjestad",
    "SX": "Sint Maarten, St Maarten, Philipsburg",
    "BQ": "Bonaire, Sint Eustatius, Statia, Saba, Kralendijk",
}


def extra_namen(iso: str) -> list[str]:
    """In de volgorde van de lijst (de eerste komen in de zoekopdracht)."""
    return [n.strip().lower() for n in ALIASSEN.get(iso, "").split(",") if n.strip()]


# --- Uitsluitingen en harde woorden, in lagen (03-12-2026, aangevuld in ronde 2) -----------------------------
# Volgorde (de eerste die past, beslist):
#   1. ALTIJD_WEG: terugblik op een eerder jaar en een paar zinsdelen die nooit actueel veiligheidsnieuws zijn.
#   2. HARD_KERN (lijst van de eigenaar, en 'killed/dead' met een aantal): de kop blijft staan.
#   3. STERK_WEG (sport, 'one of the country's worst'): weg, ook met een woord uit HARD_EXTRA.
#   4. HARD_EXTRA (alle ramp- en ziektewoorden, toeristen en buitenlanders): de kop blijft staan.
#   5. Gewone uitsluitingen (NIET_RELEVANT_WOORDEN en NIET_RELEVANT_ZINNEN): weg.
NIET_RELEVANT_ZINNEN: dict[str, str] = {
    # 06-12-2026 (prio-landen): beschouwing, staatsbezoek, overeenkomst.
    r"\bnational identity\b": "beschouwing ('national identity')",
    r"\b(king|queen|prince|princess|pope|crown prince)\b.{0,30}\b(meets|visits|tours|receives)\b":
        "bezoek van een vorst ('king meets')",
    r"\breach(es|ed)?\s+(a\s+|an\s+)?(deal|agreement)\b": "overeenkomst ('reaches deal')",
    r"\bstrike[sd]?\b.{0,40}\b(deal|pact|agreement)\b": "zakelijke deal ('strike … deal')",
    r"\bgeorgia (tech|state)\b": "Amerikaanse sport/universiteit ('Georgia Tech/State')",
    r"\b(envoy|envoys|ambassador|ambassadors)\b.{0,40}\b(discuss|discusses|discussed|meet|meets|met)\b":
        "gesprek van een diplomaat ('envoy … discusses')",
    r"\btrade war\b": "handelsoorlog",
    r"\bloses \d[\d,.]* (troops|soldiers|personnel)\b": "dagelijkse verliescijfers ('loses 2,367 troops')",
    r"\bturf war\b.{0,60}\b(senate|leadership|primary|party)\b|\b(senate|leadership)\b.{0,60}\bturf war\b":
        "politieke machtsstrijd ('turf war … Senate leadership')",
    r"\b(lecturer|professor|teacher)\b.{0,60}\bdrug lab\b": "drugszaak ('lecturer … drug lab')",
    r"\bbusiest\b.{0,30}\bairports?\b": "record ('busiest airport')",
    r"\bretains?\b.{0,40}\btitle\b": "record ('retains … title')",
    r"\(\d+\)|\bpart \d+\b|\bseries\b": "serie of feuilleton ('(3)', 'part 2')",
    r"\b(strip|strips|stripped|rename|renames|renamed|renaming)\b.{0,40}\bname\b": "naamswijziging",
    # Ronde 4
    r"\bname (is |was )?(stripped|removed|dropped)\b|\brenam(e|es|ed|ing)\b.{0,40}\bairports?\b": "naamswijziging",
    r"\b(ambassador|ambassadors|envoy|envoys)\b.{0,40}\b(responds|respond|reacts|says|said|condemns)\b":
        "reactie van een diplomaat ('ambassador … responds')",
    r"\bOSCE meets\b": "vergadering ('OSCE meets')",
    r"\b(military|army|forces|ministry|navy|defen[cs]e)\b.{0,20}\breleases? (footage|video)\b":
        "beelden van het leger ('military releases footage')",
    r"\b(documented|captured|seen) in (AP |AFP |Reuters )?photos\b": "fotoserie ('documented in AP photos')",
    r"\bregional ECO group\b": "economisch overleg ('regional ECO group')",
}
# Staking in de zorg, het onderwijs e.d.: weg, behalve als het over vervoer gaat.
STAKING = re.compile(
    r"\b(staff|nurses|doctors|workers|teachers|employees|unions?|junior doctors)\b.{0,40}\bstrike\b", re.I)
VERVOER = re.compile(r"\b(airports?|rail|railways?|trains?|flights?|ferry|ferries|airlines?|metro|bus|buses)\b", re.I)
_ZINNEN = [(re.compile(p, re.IGNORECASE), uitleg) for p, uitleg in NIET_RELEVANT_ZINNEN.items()]
TERUGBLIK = re.compile(r"\b(anniversary|years after|years on|years since|years ago|years later)\b", re.IGNORECASE)
_JAARTAL_OUD = re.compile(r"(?<!since )(?<!than )\b(19[5-9]\d|20\d\d)\b", re.IGNORECASE)

ALTIJD_WEG: dict[str, str] = {
    r"\bmoderni[sz](e|es|ed|ing)\b": "modernisering",
    r"\brunway upgrade\b": "verbouwing van een start- of landingsbaan",
    # 28-12-2026: niet bij een aanval ('Trump says US has launched strikes on Cuba's drone and missile program', AP).
    r"\blaunch(es|ed)?\b(?!.{0,50}\b(air|counter)?(strikes?|attacks?|raids?|offensives?|assaults?|invasions?|missiles?|rockets?)\b)"
    r".{0,50}\bprogra(m|mme)\b": "nieuw programma ('launches … programme')",
    # Ronde 3: ook met 'drone' of 'strike' erin geen veiligheidsnieuws.
    r"\bwhere to watch\b": "uitgaanstip ('where to watch')",
    # 29-12-2026: persoverzicht van de BBC ('Newspaper headlines: Trump's 'Cuban missile crisis' condemned').
    r"^newspaper headlines:": "persoverzicht",
    # Besluit eigenaar 03-12-2026: drones bij een aanval of in een militaire of veiligheidscontext blijven staan,
    # dus 'military releases footage' en 'defence industry' gaan niet vóór een hard woord (zie hieronder).
    # Verzoek eigenaar 04-12-2026: geen opinie en commentaar. Het medium zet er zelf 'Opinion' of 'COMMENTARY'
    # voor (of achter); zo'n stuk gaat ook weg als er 'killed' in staat.
    r"^\W*(opinion|commentary|comment|editorial|op-ed|column|analysis|perspective|viewpoint)\s*[|:•–—-]":
        "opinie of commentaar (label van het medium)",
    r"[|–—-]\s*(opinion|commentary|editorial|op-ed|analysis)\s*$": "opinie of commentaar (label van het medium)",
    # Een vraag na de dubbele punt is een beschouwing ('…: Is it a silver bullet?', '…: A PR coup … or …?').
    # 08-12-2026 ook na een streep ('The Global Story | Will the Iran war derail …?').
    r"[:;|]\s+(is|are|can|could|will|would|should|does|do|did|has|have|what|why|how|who|a|an|the)\b[^:;|]*\?\W*$":
        "beschouwing (vraag na de dubbele punt)",
    # 06-12-2026: achtergrondverhaal ('The bizarre US plan to build a giant nuclear missile base …') en beeldspraak
    # ('Israel marching toward disaster').
    r"^\W*the (bizarre|strange|secret|untold|forgotten|incredible|surprising|curious|remarkable)\b":
        "achtergrondverhaal",
    # 08-12-2026: overzichtspagina van een medium, geen bericht ('Ukraine War | Latest News & Updates').
    r"\|\s*latest news\s*(&|and)\s*updates\W*$": "overzichtspagina van het medium",
    # 01-01-2027: 'Friday news quiz: US strikes Cuba, a pull-up record and …' (ABC)
    r"\bnews quiz\b": "nieuwsquiz",
    r"\b(toward|towards|heading for|headed for|recipe for)\s+(a\s+)?disaster\b": "beeldspraak ('toward disaster')",
}
_ALTIJD = [(re.compile(p, re.IGNORECASE), uitleg) for p, uitleg in ALTIJD_WEG.items()]

STERK_WEG_WOORDEN = [
    # sport (ook als er 'storm' of 'drought' in staat: 'Fiji Rugby halts training due to El Niño drought')
    "football", "soccer", "cricket", "rugby", "basketball", "tennis", "golf", "f1", "formula 1", "grand prix",
    "match", "league", "olympic", "olympics", "world cup", "fifa", "round of 16", "u-17", "tournament",
    "century", "consolation", "wicket", "wickets", "innings", "stokes", "starc", "teammate", "teammates",
    "judo", "grand slam",
    # 12-12-2026: boksen (niet los "boxing": Boxing Day). "Anthony Joshua and Tyson Fury clash in biggest fight …".
    "boxer", "boxers", "boxing match", "boxing history", "tyson fury", "anthony joshua",
    # 09-12-2026 (verzoek eigenaar: sporttermen uitsluiten). Bewust níet: 'arsenal' (wapens), 'striker' (staker).
    "socceroos", "matildas", "wallabies", "all blacks", "black caps", "springboks", "real madrid", "champions league", "la liga",
    "bundesliga", "serie a", "nba", "nfl", "mlb", "nhl", "ufc", "wimbledon", "atp", "wta", "athletics",
    "steeplechase", "sprinter", "goalkeeper", "midfielder", "medallist", "medalist", "mbappé", "mbappe", "messi",
    "ronaldo", "socceroo",
    # Bewust níet: 'training' (training camp), 'captain' (scheepskapitein), 'ashes' (reduced to ashes).
]
STERK_WEG = _patroon(STERK_WEG_WOORDEN)
# Schorsing van een speler ('Leverkusen's Medina banned 6 games for attack on Leipzig's Gruda', 05-12-2026) en
# de opstelling voor een wedstrijd;
# niet 'games' los: 'war games' is een militaire oefening.
SPORT_SCHORSING = re.compile(r"\b(banned|suspended|ban|suspension)\b.{0,20}?\b\d+\s+(games|matches)\b"
                             r"|\b\d+-(game|match)\s+(ban|suspension)\b"
                             # Opstelling voor een wedstrijd ('Ntamack to partner Dupont in France team for Fiji clash')
                             r"|\b(team|squad|side|line-?up)\s+(for|against)\b.{0,30}\b(clash|match|game|fixture|test)\b"
                             # 27-12-2026: cricket rond kerst ('Temba Bavuma holds up tourists in Boxing Day Test')
                             r"|\bboxing day test\b|\brain-hit \w+ test\b|\btop-order (fizzer|collapse|batters?|batting)\b"
                             # 28-12-2026: 'Murphy strikes, Rae run out as New Zealand crawl to 174-5 in third test v Australia'
                             r"|\b(first|second|third|fourth|fifth) test vs?\b"
                             # 30-12-2026: 'South Africa vs England second Test player ratings: … struggle for tourists' en
                             # basketbaluitslagen aan het eind ('Georgia … blasts North Florida 106-61')
                             r"|\btest player ratings\b"
                             r"|\b(blasts?|beats?|routs?|downs|tops|crush(es)?|storms? past)\s+([\w'’.-]+\s+){1,4}\d{2,3}-\d{2,3}$"
                             # 18-12-2026: 'Pakistan v Ireland: Tourists name squad for historic tour of Pakistan'
                             r"|\b(names?|named|naming|announces?|announced|unveils?|unveiled)\s+(\w+\s+)?squad\b",
                             re.IGNORECASE)
TERUGBLIK_STERK = re.compile(r"\bone of the (country|nation|region|state|island)\W?s? worst\b", re.IGNORECASE)
PARLEMENT = re.compile(r"\b(mps|parliament|parliamentary|lawmakers)\b", re.IGNORECASE)
# Parlementsnieuws blijft staan als het over onrust gaat ('lawmakers camp inside …, nationwide protests planned').

# Harde veiligheidswoorden. HARD_KERN: de lijst van de eigenaar. HARD_EXTRA: alle woorden uit 'Rampen en weer'
# en 'Gezondheid', scheepsrampen, en toeristen en buitenlanders (consulair).
HARD_KERN_WOORDEN = [
    "missile", "missiles", "drone", "drones", "explosion", "explosions", "bomb", "bombs", "bombing", "gunmen",
    "gunman", "coup", "curfew", "state of emergency", "riot", "riots", "unrest", "kidnapping", "kidnapped",
    "earthquake", "tsunami", "eruption", "hurricane", "cyclone", "flash flood", "landslide", "evacuation",
    "ebola", "cholera", "outbreak", "airspace", "sabotage", "embassy", "border closed", "closes border",
    "closes its border", "closes the border",
]
HARD_EXTRA_WOORDEN = [
    *CATEGORIEEN["Rampen en weer"], *CATEGORIEEN["Gezondheid"],
    "capsize", "capsizes", "capsized", "shipwreck", "sank", "sinks",
    "consulate", "tourist", "tourists", "foreigner", "foreigners", "foreign nationals", "dutch",
]
HARDE_WOORDEN = list(dict.fromkeys([*HARD_KERN_WOORDEN, *HARD_EXTRA_WOORDEN]))  # voor de documentatie
_AANTAL = r"(?:\d[\d,.]*|dozens|scores|hundreds|thousands|two|three|four|five|six|seven|eight|nine|ten)"
_DODEN = re.compile(
    rf"\b{_AANTAL}\b(?:\s+\w+){{0,3}}\s+(?:killed|dead)\b"
    rf"|\b(?:kill|kills|killing|killed|death toll\s+\w+)\s+(?:at\s+least\s+|more\s+than\s+|over\s+)?{_AANTAL}\b",
    re.IGNORECASE,
)
HARD_KERN = _patroon(HARD_KERN_WOORDEN)
HARD_EXTRA = _patroon(HARD_EXTRA_WOORDEN)


ONRUST = _patroon(CATEGORIEEN["Onrust en politiek"])


def is_hard(kop: str) -> bool:
    return bool(HARD_KERN.search(kop) or _DODEN.search(kop) or HARD_EXTRA.search(kop))


def _nieuwsbrief(kop: str) -> bool:
    """Een kop met 3 of meer korte, door komma's gescheiden onderwerpen ('Nvidia contradiction, Epstein vote, gun
    rights and Hezbollah protests'), waarvan het eerste geen trefwoord of hard woord heeft. Staat er ergens een
    hard woord in, dan blijft hij al eerder staan (laag 3 en 5)."""
    delen = [d.strip() for d in kop.split(",")]
    if len(delen) < 3 or any(len(d.split()) > 4 for d in delen[:-1]):
        return False
    return not (TREFWOORDEN.search(delen[0]) or is_hard(delen[0]))


# 09-12-2026: de Eurofighter Typhoon is een gevechtsvliegtuig, geen tyfoon ('Turkish pilot completes first solo
# Typhoon flight in UK'). Na de doden-check: 'Typhoon jet crash kills 2' blijft. Niet bij hinder ('flights cancelled').
GEVECHTSVLIEGTUIG = re.compile(r"\beurofighter\b|\btyphoon\s+(jets?|fighters?|flights?|aircraft|squadrons?|pilots?)\b",
                               re.IGNORECASE)
VERSTORING = re.compile(r"\b(cancel\w*|grounded|suspend\w*|disrupt\w*|delay\w*|warning|landfall|evacuat\w*)\b",
                        re.IGNORECASE)

# 11-12-2026: 'shooting stars' is een meteorenregen, geen schietpartij ('Morocco could see up to 50 shooting stars an
# hour as the year's strongest meteor shower peaks'). Weg, tenzij er zonder die woorden nog een hard woord in staat.
STERRENKUNDE = re.compile(r"\bshooting stars?\b|\bmeteor showers?\b", re.IGNORECASE)

# 14-12-2026: de Dode Zee is een plaats ('Youth Ministry Launches 'Blue Jordan' Initiative to Clean Dead Sea Beaches').
# Weg als er zonder 'Dead Sea' geen enkel trefwoord meer in de kop staat.
# 16-12-2026: 'back/returned from the dead' is beeldspraak ('Ecuador's Jambato toad returned from the dead, now a
# highway threatens its second extinction'). Zelfde regel: weg als er zonder die woorden geen trefwoord meer staat.
# 17-12-2026: 'runs riot' is beeldspraak (cricket: 'Rohit runs riot against Sri Lanka as India roar back').
PLAATS_MET_TREFWOORD = re.compile(
    r"\bdead sea\b|\b(?:back|returns?|returned|rises?|rose|risen|raised) from the dead\b"
    r"|\b(?:runs?|ran|running) riot\b"
    # 18-12-2026: een prijzenoorlog is geen oorlog ('Why chip gaps and a price war with the United States threaten
    # China's AI push').
    r"|\bprice wars?\b"
    # 19-12-2026: 'Marseille handed suspended European ban, ordered to play behind closed doors'
    r"|\bbehind closed doors\b"
    # 22-12-2026: dronesport ('French pilot Killian Rousseau wins Drone Racing World Cup in Macau', Euronews)
    r"|\bdrone rac(?:ing|es?|ers?)\b"
    # 22-12-2026 (verzoek eigenaar): passagierscijfers ('Morocco's Airports Handle More Than 36 Million Passengers'),
    # drugsvangsten ('airport operation that seizes 1.36 tonnes of drugs') en vissterfte ('spilled into a stream,
    # killing fish'). Staat er nog een ander trefwoord in, dan blijft de kop staan.
    r"|\b(?:airports?|airlines?|ferr(?:y|ies)|ports?)\b[^,;:]{0,25}\b(?:handle[sd]?|handling|carr(?:y|ies|ied)"
    r"|welcome[sd]?|record(?:s|ed)?|serve[sd]?)\b[^,;:]{0,30}\bmillion (?:passengers|travell?ers|visitors|tourists)\b"
    r"|\b(?:airports?|ports?)\b[^,;:]{0,30}\bseiz(?:e|es|ed|ure|ing)\b[^,;:]{0,25}\b(?:tonnes?|tons?|kg|kilos?"
    r"|kilograms?) of (?:drugs|cocaine|cannabis|heroin|hashish|methamphetamine)\b"
    r"|\bkilling (?:thousands of |hundreds of )?fish\b|\bfish kills?\b"
    # 01-01-2027: 'Marrakech-Menara Airport Crosses 11 Mln Passenger Threshold …' en feest met vuurwerk en een
    # droneshow ('Barcelona kicks off 2027 with drones and fireworks').
    r"|\b(?:airports?|airlines?)\b[^,;:]{0,25}\b(?:cross(?:es|ed)?|surpass(?:es|ed)?|tops|topped|exceed(?:s|ed)?)\b"
    r"[^,;:]{0,15}\b(?:million|mln) passengers?\b"
    r"|\b(?:kicks? off|rings? in|welcomes?|greets?) 20\d\d with (?:(?:drones?|drone shows?|lasers?|lights?) and )?fireworks\b"
    # 02-01-2027: droneshow ('Drone display and fireworks adorn Bangkok skies'). Stond eerst bij ALTIJD_WEG; nu hier,
    # zodat 'Dozens injured at drone show' blijft staan.
    r"|\bdrone (?:light |laser )?shows?\b|\bdrone displays? and fireworks\b|\bfireworks and (?:a )?drone displays?\b"
    # 02-01-2027: jubileumtoerist ('Austrian national welcomed as Maldives' 2,027th tourist of 2027') en een optreden
    # ('Rain, the biggest K-pop act to perform since the coup').
    r"|\b\d[\d,.]*(?:st|nd|rd|th) tourists? of 20\d\d\b|\bact to perform since the coup\b"
    # 23-12-2026: beeldspraak ('Malawi's muddy gold rush offers a glint of hope in dollar drought').
    r"|\bdollar drought\b"
    # 23-12-2026 (verzoek eigenaar): onderschepte of aangehouden irreguliere migranten ('Afghans top list of irregular
    # migrants intercepted in Türkiye'). Met doden, een schipbreuk of een ander trefwoord blijft de kop staan.
    r"|\b(?:irregular|illegal|undocumented) (?:im)?migrants?\b[^,;:]{0,30}"
    r"\b(?:intercepted|detained|caught|held|arrested|apprehended)\b"
    r"|\b(?:intercept|detain|catch|arrest|apprehend)(?:s|es|ed)?\b[^,;:]{0,30}"
    r"\b(?:irregular|illegal|undocumented) (?:im)?migrants?\b"
    # 24-12-2026: 'Commuting returns to pre-pandemic levels in Japan'; 'Takaichi's LDP landslide election win';
    # '40 years after the Lake Nyos disaster in Cameroon' (herdenking; alleen als er verder niets in de kop staat).
    # 25-12-2026: 'The Arctic island that sparked Canada and Denmark's 'whisky war''
    r"|\bwhisk(?:e)?y wars?\b"
    # 26-12-2026: 'British invasion sweeps Brazil's carnival groups' (popmuziek); 'German prisoner of war forged lasting
    # friendship on Worcestershire farm' (Tweede Wereldoorlog).
    r"|\bbritish invasion\b"
    # 28-12-2026: 'Organ donations from brain-dead donors hit record high in Japan'
    r"|\bbrain[- ]dead\b"
    # 29-12-2026: 'Political earthquake: Serbia elects student-backed professor as president'; 'Malaria research earns
    # Tanzania's Dr … a place among 100 Most Influential Africans'.
    r"|\bpolitical (?:earthquake|storm|tsunami)s?\b"
    r"|\b(?:malaria|ebola|cholera|dengue) research(?:ers?)? (?:earns?|wins?)\b"
    # 27-12-2026: beeldspraak ('10 Greek Food Exports Taking the World by Storm'; 'Hundreds flood streets of London for
    # Critical Mass Christmas Day bike ride'). Alleen met mensen als onderwerp: 'Heavy rains flood streets' blijft.
    r"|\b(?:tak(?:e|es|en|ing)|took) (?:the )?(?:world|internet|social media) by storm\b"
    r"|\b(?:hundreds|thousands|crowds|santas|cyclists|fans|revell?ers) flood(?:s|ed|ing)? (?:the )?streets\b"
    r"|\bprisoners? of war forged? (?:an? )?(?:lasting |unlikely )?friendships?\b"
    # 31-12-2026: bankovername ('SMBC set to invest … in record cross-border deal') en een kale themapagina
    # ('Airports of Morocco', Hespress).
    r"|\b(?:cross-border (?:deals?|mergers?|acquisitions?|takeovers?))\b"
    r"|^airports of [a-z]+$"
    r"|\bpre[- ]pandemic\b"
    r"|\blandslide (?:election |electoral )?(?:win|wins|victory|victories|defeat|defeats)\b"
    r"|^\d\d years after the [^,;:]{0,30}\bdisaster(?: in [\w' -]{1,30})?$"
    # 21-12-2026: sportstatistiek en sporttaal ('Marcus Millender scores 20 on 7-of-10 shooting, Georgia beats
    # Gardner-Webb 71-50'; 'New Zealand eye drought-breaking victory in second test against Australia').
    r"|\b\d+-(?:of|for)-\d+ shooting\b|\bdrought-(?:breaking|ending) (?:wins?|victory|victories|title)\b", re.IGNORECASE)

# 14-12-2026 (verzoek eigenaar: archeologie hoeft niet). Ook met 'storm' of 'flood' erin ('Storm Reveals Ancient
# Marble Horse Head'); niet bij doden of een hard woord (die check gaat vóór).
ARCHEOLOGIE = re.compile(
    r"\barchaeolog\w*|\barcheolog\w*|\bexcavations?\b|\bfossils?\b|\bdinosaurs?\b"
    r"|\bancient\s+(marble|statues?|ruins|tombs?|artifacts?|artefacts?|mosaics?|shipwrecks?|coins?|skeletons?"
    r"|remains|pottery|relics?|horse head|head)\b",
    re.IGNORECASE,
)

# 14-12-2026 (akkoord eigenaar): terugblik op een eerder decennium ('the 1960s'). Niet bij een vergelijking
# ('worst floods since the 1990s', 'more than in the 1980s'), en niet bij doden of een hard woord.
_DECENNIUM = re.compile(r"(?<!since )(?<!since the )(?<!than )(?<!than the )(?<!than in the )\b(1[89]\d0|20\d0)s\b",
                        re.IGNORECASE)

# 14-12-2026 (verzoek eigenaar): reistips ('10 child-friendly tourist spots in Indonesia for year-end holidays').
# Vóór HARD_EXTRA ('tourist' is daar een hard woord); niet als er buiten de reistip nog een trefwoord staat
# ('Armed men take hostages in Cartagena, one of Colombia's top tourist destinations' blijft).
REISTIPS = re.compile(
    r"\b(tourist|tourism|holiday|travel) (spots?|attractions?|destinations?|guides?|tips)\b"
    r"|\bplaces to (visit|see|stay)\b|\bthings to do\b|\bmust-visit\b|\bbucket list\b",
    re.IGNORECASE,
)

# 15-12-2026: 'Japanese choose 'storm' as nation's word of the year' (het woord zelf is geen voorval).
# 16-12-2026: ook "'Storm' chosen as Japan's kanji of the year".
WOORD_VAN_HET_JAAR = re.compile(r"\b(?:words?|kanji) of the year\b", re.IGNORECASE)


def reden_uitgesloten(kop: str, jaar: int) -> str:
    """Waarom een kop niet meetelt ('' = hij telt mee). Zie de lagen hierboven. 'since 2014' en 'than 2014'
    (een vergelijking) tellen niet als terugblik."""
    oud = [m.group(1) for m in _JAARTAL_OUD.finditer(kop) if int(m.group(1)) < jaar]
    if oud:
        return f"terugblik ({oud[0]})"
    for p, uitleg in _ALTIJD:
        if m := p.search(kop):
            return f"uitgesloten zinsdeel '{m.group(0)}' ({uitleg})"
    if (m := PLAATS_MET_TREFWOORD.search(kop)) and not TREFWOORDEN.search(PLAATS_MET_TREFWOORD.sub(" ", kop)):
        return f"plaatsnaam of beeldspraak ('{m.group(0)}'), geen trefwoord"
    if m := STERRENKUNDE.search(kop):
        rest = STERRENKUNDE.sub(" ", kop)
        if not (HARD_KERN.search(rest) or _DODEN.search(rest) or HARD_EXTRA.search(rest)):
            return f"sterrenkunde ('{m.group(0)}'), geen schietpartij"
    if HARD_KERN.search(kop) or _DODEN.search(kop):
        return ""
    if m := SPORT_SCHORSING.search(kop):
        return f"uitgesloten zinsdeel '{m.group(0)}' (sport: schorsing of opstelling)"
    if m := STERK_WEG.search(kop):
        return f"uitgesloten woord '{m.group(0).lower()}' (sport)"
    if (m := _DECENNIUM.search(kop)) and int(m.group(1)) < jaar // 10 * 10:
        return f"terugblik ('{m.group(0)}')"
    if m := WOORD_VAN_HET_JAAR.search(kop):
        return f"woord van het jaar ('{m.group(0)}')"
    if (m := REISTIPS.search(kop)) and not VERSTORING.search(kop) and not TREFWOORDEN.search(REISTIPS.sub(" ", kop)):
        return f"reistips ('{m.group(0)}')"
    if m := ARCHEOLOGIE.search(kop):
        return f"archeologie ('{m.group(0)}')"
    if m := TERUGBLIK_STERK.search(kop):
        return f"terugblik ('{m.group(0)}')"
    if (m := GEVECHTSVLIEGTUIG.search(kop)) and not VERSTORING.search(kop):
        return f"gevechtsvliegtuig ('{m.group(0)}'), geen tyfoon"
    if HARD_EXTRA.search(kop):
        return ""
    if m := NIET_RELEVANT.search(kop):
        return f"uitgesloten woord '{m.group(0).lower()}'"
    for p, uitleg in _ZINNEN:
        if m := p.search(kop):
            return f"uitgesloten zinsdeel '{m.group(0)}' ({uitleg})"
    if _nieuwsbrief(kop):
        return "nieuwsbriefkop (3 of meer onderwerpen, het eerste zonder trefwoord)"
    if (m := STAKING.search(kop)) and not VERVOER.search(kop):
        return f"staking buiten het vervoer ('{m.group(0)}')"
    if (m := PARLEMENT.search(kop)) and not ONRUST.search(kop):
        return f"parlementsnieuws ('{m.group(0)}')"
    if m := TERUGBLIK.search(kop):
        return f"terugblik ('{m.group(0).lower()}')"
    return ""


# --- Namen die voor een land iets anders betekenen -----------------------------------------------------------
# 'Congo' zonder toevoeging is in het nieuws vrijwel altijd DR Congo: voor Congo-Brazzaville (CG) telt alleen
# Brazzaville, Pointe-Noire of 'Republic of (the) Congo' zonder 'Democratic' ervoor.
TE_BREED: dict[str, set[str]] = {"CG": {"congo"}}
# Zinsdelen die voor een land niet meetellen (op de genormaliseerde kop): ze worden weggelaten vóór de landnaam
# gezocht wordt. 'Anglo American' is een mijnbedrijf, geen Amerikaans nieuws.
_PERSBUREAU_SABA = r"\b(houthi|yemen|yemeni|state)([ -](run|controlled|affiliated|state))? saba\b|\bsaba (news agency|says|reports?|reported)\b"
NIET_VOOR_LAND: dict[str, str] = {
    "US": r"\b(anglo|latin|south|central|north|african|somali|asian|native|arab|mexican|chinese|indian|korean"
          r"|japanese|cuban|haitian) american\b"
          # 14-12-2026: Washington in Noordoost-Engeland ('Washington Wetland Centre crayfish')
          r"|\bwashington (wetland|wwt)\b|\bwashington,? (tyne and wear|sunderland)\b"
          # 22-12-2026: San Francisco in Chili ('… into Chile's San Francisco estuary', Reuters)
          r"|\bchile\W{0,2}s san francisco\b",
    "GE": r"\bgeorgia (tech|state|bulldogs)\b"
          # 27-12-2026: American football, positie vóór de naam ('Georgia S Rasean Dinkins arrested on speeding charge')
          r"|\bgeorgia (s|de|qb|rb|wr|lb|cb|dt|te|ol|dl|db) (?=[a-z]+ [a-z]+ (arrested|charged|suspended)\b)",
    # 25-12-2026: Denmark is ook een plaats in West-Australië ('Bushfire (KORDABUP, SHIRE OF DENMARK, …)', ABC).
    "DK": r"\bshire of denmark\b|\bdenmark,? (western australia|wa)\b",
    # 14-12-2026: de zendernaam in de kop ('Israeli protesters rally … | NHK WORLD-JAPAN News').
    "JP": r"\bnhk world japan( news)?\b",
    # 14-12-2026: Bolivia is ook een plaats in New South Wales ('Bushfire | NEW ENGLAND HWY, BOLIVIA', ABC).
    "BO": r"\b(hwy|highway|rd|road)\W+bolivia\b",
    "SD": r"\bsouth sudan(ese)?\b",
    "NE": r"\bniger (delta|state)\b",
    "IN": r"\bindian ocean\b",
    "CG": r"\bdemocratic republic of (the )?congo\b",
    "MX": r"\bnew mexico\b",
    # 'turkey' als vogel (Thanksgiving, beurstaal 'dead turkey bounce'), niet het land.
    "TR": r"\b(dead turkey|turkey (bounce|dinner|dinners|day|trot|pardon|pardons|pardoned|sandwich)|"
          r"(serves?|served|serving|carves?|carved|roast|roasted|thanksgiving|wild|frozen) (up )?turkey|turkeys)\b",
    # St Lucia in KwaZulu-Natal (Zuid-Afrika), niet het land Saint Lucia: alleen als Zuid-Afrika in de kop staat.
    # 'male' als hoofdstad Malé alleen na in/to/from/at/capital of vóór city/area/region/atoll; niet 'male chicks'.
    "MV": r"(?<!\bin )(?<!\bto )(?<!\bfrom )(?<!\bat )(?<!\bcapital )(?<!\bgreater )\bmale\b"
          r"(?! (city|area|region|atoll|hulhumale|police|court|airport|harbour|harbor)\b)",
    # 29-12-2026: het Jemenitische persbureau Saba ('Houthi-run Saba says at least 15 killed …'), niet het eiland.
    "BQ-SA": _PERSBUREAU_SABA,
    # 31-12-2026: Tripoli in Noord-Libanon ('Israeli strike in Tripoli marks first attack in northern Lebanon …').
    # Alleen als Libanon of Hezbollah in de kop staat; dan hoort de kop al bij Libanon.
    "LY": r"\btripoli\b(?=.*\b(lebanon|lebanese|hezbollah)\b)|(?<=\blebanon\b).*\btripoli\b"
          r"|(?<=\blebanese\b).*\btripoli\b|(?<=\bhezbollah\b).*\btripoli\b",
    "BQ": _PERSBUREAU_SABA,
    # 10-12-2026: cavia's en parelhoenders, niet het land ('St Helens murder accused's guinea pigs …').
    # 28-12-2026: andere landen met Guinea in de naam (de kop over Papua New Guinea stond ook bij Guinee).
    "GN": r"\bguinea (pigs?|fowls?|worms?)\b|\b(papua new|new|equatorial) guinea\b|\bguinea[ -]bissau\b",
    "LC": r"\b(st|saint) lucia\b(?=.*\b(south africa|south african|kwazulu|zululand|isimangaliso)\b)"
          r"|(?<=south africa).*\b(st|saint) lucia\b",
}
_NIET_VOOR_LAND = {iso: re.compile(p) for iso, p in NIET_VOOR_LAND.items()}


def zonder_andere_betekenis(iso: str, kop_norm: str) -> str:
    """De genormaliseerde kop zonder de zinsdelen die voor dit land iets anders betekenen."""
    p = _NIET_VOOR_LAND.get(iso)
    return p.sub(" ", kop_norm) if p else kop_norm


# Bijvoeglijke vormen (landen van herkomst; wegen het minst bij het kiezen van het gebeurtenisland).
BIJVOEGLIJK = {n.lower() for n in """
Emirati Bahraini Israeli Iraqi Iranian Jordanian Kuwaiti Lebanese Omani Palestinian Palestinians Qatari Saudi
Syrian Turkish Yemeni Algerian Egyptian Libyan Moroccan Sudanese Tunisian Congolese Ethiopian Kenyan Malian
Mozambican Nigerian Senegalese Somali Tanzanian Ugandan Afghan Bangladeshi Chinese Indonesian Indian
Cambodian Burmese Maldivian Nepalese Nepali Philippine Filipino Pakistani Thai Vietnamese Malaysian Japanese
Taiwanese Ukrainian Russian Belarusian Georgian Armenian Azerbaijani Greek Spanish French Italian German
British Mexican American Cuban Dominican Haitian Jamaican Venezuelan Colombian Ecuadorian Peruvian Brazilian
Surinamese Aruban""".split()} | {"south sudanese", "south african", "sri lankan", "south korean", "north korean"}


# --- Plaatsen voor het gebeurtenisland (ronde 2) -------------------------------------------------------------
# Alleen om te bepalen bij welk land een bericht hoort dat meerdere landen noemt; níet voor het zoeken en
# selecteren van nieuws (dan zouden bv. alle Amerikaanse staten veel extra koppen opleveren). Steden en
# streken die al in ALIASSEN staan (Kyiv, Gaza, Beirut, Tehran, Riyadh, Tokyo, Kabul, Khartoum), tellen ook.
GEBEURTENIS_PLAATSEN: dict[str, str] = {
    "US": "Alabama, Alaska, Arizona, Arkansas, Colorado, Connecticut, Delaware, Hawaii, Idaho, Illinois, Indiana, "
          "Iowa, Kansas, Kentucky, Louisiana, Maryland, Massachusetts, Michigan, Minnesota, Mississippi, Missouri, "
          "Montana, Nebraska, Nevada, New Hampshire, New Jersey, New Mexico, North Carolina, North Dakota, Ohio, "
          "Oklahoma, Oregon, Pennsylvania, Rhode Island, South Carolina, South Dakota, Tennessee, Texas, Utah, "
          "Vermont, Virginia, West Virginia, Wisconsin, Wyoming, Chicago, Houston, Miami, San Francisco, "
          "San Diego, Seattle, Boston, Atlanta, Minneapolis, Las Vegas",
    "GB": "UK, England, Scotland, Wales, Manchester, Birmingham, Liverpool, Glasgow, Edinburgh",
    "CA": "Ottawa, Toronto, Montreal, Vancouver, Ontario, Quebec, British Columbia, Alberta, Windsor",
    "MX": "Tijuana, Zacatecas, Monterrey, Guadalajara, Baja California, Sonora, Chihuahua, Michoacan, Oaxaca",
    "UA": "Kherson, Cherson, Mykolaiv, Sumy, Chernihiv, Poltava, Luhansk, Zaporizhzhia, Zaporizhia, Zaporizja, "
          "Donetsk, Dnipro",
    "RU": "Kaliningrad, Rostov, Bryansk, Krasnodar, Chechnya, Dagestan, Siberia, Novoshakhtinsk, Belgorod, Kursk",
    "SD": "Blue Nile, Gedaref, Omdurman, Kassala",
    "SN": "Bargny, Saint-Louis, Ziguinchor",
    "MR": "Nouakchott, Nouadhibou",
    "IT": "Lampedusa, Venice, Florence",
    "GR": "Lesbos, Thessaloniki, Corfu",
    "JP": "Hokkaido, Okinawa, Fukuoka, Hiroshima",
    "AU": "Sydney, Melbourne, Brisbane, Queensland, New South Wales",
    "ID": "Kendari, Sulawesi, Kalimantan",
    "PK": "Quetta, Rawalpindi",
}


def gebeurtenis_plaatsen(iso: str) -> list[str]:
    return [n.strip().lower() for n in GEBEURTENIS_PLAATSEN.get(iso, "").split(",") if n.strip()]
