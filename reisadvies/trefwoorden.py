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
    ],
    "Consulair": ["consulate", "foreign nationals", "foreigners", "stranded"],
    "Infrastructuur en voorzieningen": [
        "blackout", "power outage", "power cut", "internet shutdown", "cyberattack", "gps jamming", "looting",
        "fuel shortage",
    ],
}

# Koppen met deze woorden tellen niet mee: dieren, sport, showbizz, opinie en overlijdensberichten.
NIET_RELEVANT_WOORDEN = [
    "bear", "bears", "cub", "cubs", "dog", "dogs", "cat", "cats", "animal", "animals", "wildlife", "zoo",
    "park director", "football", "soccer", "cricket", "rugby", "basketball", "tennis", "golf", "f1",
    "formula 1", "grand prix", "match", "league", "fans", "goal", "olympic", "olympics", "actor", "actress",
    "singer", "celebrity", "film", "movie", "music", "concert", "album", "award", "oscar", "dies at",
    "died aged", "obituary", "recipe", "fashion", "opinion", "editorial", "coach", "podcast", "recap",
    "years of", "stock", "stocks", "shares", "earnings", "profit", "road deaths",
    # 03-12-2026 (opdracht eigenaar): sport, economie, rechtszaken en achtergrond
    "world cup", "fifa", "round of 16", "u-17", "tournament", "century", "consolation",
    "nickel", "stake", "markets", "levy", "pact", "carbon", "tailings", "crypto",
    "sentenced", "jailed", "extradited", "extradites", "extradition", "scandal", "fugitives",
    "mourn", "decades", "who is", "songs of", "toxic waste",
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
    "IR": "Iranian, Tehran, Isfahan, Shiraz",
    "JO": "Jordanian, Amman, Aqaba, Petra",
    "KW": "Kuwaiti, Kuwait City",
    "LB": "Lebanese, Beirut, Hezbollah, Tyre, Sidon, Bekaa",
    "OM": "Omani, Muscat, Salalah",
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
    # Amerika
    "MX": "Mexican, Mexico City, Cancun, Tulum, Playa del Carmen, Acapulco, Sinaloa, Chiapas, Guerrero, Jalisco",
    "US": "American, Washington, New York, Los Angeles, Florida, California",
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


# --- Uitsluitingen op zinsdelen en terugblikken (03-12-2026) -------------------------------------------------
NIET_RELEVANT_ZINNEN: dict[str, str] = {
    r"\bstrike[sd]?\b.{0,40}\b(deal|pact|agreement)\b": "zakelijke deal ('strike … deal')",
    r"\bgeorgia (tech|state)\b": "Amerikaanse sport/universiteit ('Georgia Tech/State')",
}
_ZINNEN = [(re.compile(p, re.IGNORECASE), uitleg) for p, uitleg in NIET_RELEVANT_ZINNEN.items()]
TERUGBLIK = re.compile(r"\b(anniversary|years after|years on|years since|years ago)\b", re.IGNORECASE)
_JAARTAL_OUD = re.compile(r"(?<!since )(?<!than )\b(19[5-9]\d|20\d\d)\b", re.IGNORECASE)

# Harde veiligheidswoorden: een kop met zo'n woord blijft staan, ook als er een uitgesloten woord in staat.
# Naast de lijst van de eigenaar ook alle woorden uit 'Rampen en weer' en 'Gezondheid', en toeristen en
# buitenlanders (consulair): liever een bericht te veel dan belangrijk nieuws missen.
HARDE_WOORDEN = [
    "missile", "missiles", "drone", "drones", "explosion", "explosions", "bomb", "bombs", "bombing", "gunmen",
    "gunman", "coup", "curfew", "state of emergency", "riot", "riots", "unrest", "kidnapping", "kidnapped",
    "airspace", "sabotage", "embassy", "border closed", "closes border", "closes its border", "closes the border",
    "consulate", "tourist", "tourists", "foreigner", "foreigners", "foreign nationals", "dutch",
    *CATEGORIEEN["Rampen en weer"], *CATEGORIEEN["Gezondheid"],
]
_AANTAL = r"(?:\d[\d,.]*|dozens|scores|hundreds|thousands|two|three|four|five|six|seven|eight|nine|ten)"
_DODEN = re.compile(
    rf"\b{_AANTAL}\b(?:\s+\w+){{0,3}}\s+(?:killed|dead|die|died|deaths)\b"
    rf"|\b(?:kill|kills|killing|killed|death toll\s+\w+)\s+(?:at\s+least\s+|more\s+than\s+|over\s+)?{_AANTAL}\b",
    re.IGNORECASE,
)


HARD = _patroon(HARDE_WOORDEN)


def is_hard(kop: str) -> bool:
    return bool(HARD.search(kop) or _DODEN.search(kop))


def reden_uitgesloten(kop: str, jaar: int) -> str:
    """Waarom een kop niet meetelt ('' = hij telt mee). Een hard veiligheidswoord gaat voor, behalve bij een
    terugblik op een eerder jaar ('the 2024 Vanuatu earthquake'): dat is geen actueel nieuws. 'since 2014' en
    'than 2014' (een vergelijking) tellen niet als terugblik."""
    oud = [m.group(1) for m in _JAARTAL_OUD.finditer(kop) if int(m.group(1)) < jaar]
    if oud:
        return f"terugblik ({oud[0]})"
    if is_hard(kop):
        return ""
    if m := NIET_RELEVANT.search(kop):
        return f"uitgesloten woord '{m.group(0).lower()}'"
    for p, uitleg in _ZINNEN:
        if m := p.search(kop):
            return f"uitgesloten zinsdeel '{m.group(0)}' ({uitleg})"
    if m := TERUGBLIK.search(kop):
        return f"terugblik ('{m.group(0).lower()}')"
    return ""


# --- Namen die voor een land iets anders betekenen -----------------------------------------------------------
# 'Congo' zonder toevoeging is in het nieuws vrijwel altijd DR Congo: voor Congo-Brazzaville (CG) telt alleen
# Brazzaville, Pointe-Noire of 'Republic of (the) Congo' zonder 'Democratic' ervoor.
TE_BREED: dict[str, set[str]] = {"CG": {"congo"}}
# Zinsdelen die voor een land niet meetellen (op de genormaliseerde kop): ze worden weggelaten vóór de landnaam
# gezocht wordt. 'Anglo American' is een mijnbedrijf, geen Amerikaans nieuws.
NIET_VOOR_LAND: dict[str, str] = {
    "US": r"\b(anglo|latin|south|central|north|african|somali|asian|native|arab|mexican|chinese|indian|korean"
          r"|japanese|cuban|haitian) american\b",
    "GE": r"\bgeorgia (tech|state|bulldogs)\b",
    "SD": r"\bsouth sudan(ese)?\b",
    "NE": r"\bniger (delta|state)\b",
    "IN": r"\bindian ocean\b",
    "CG": r"\bdemocratic republic of (the )?congo\b",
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
