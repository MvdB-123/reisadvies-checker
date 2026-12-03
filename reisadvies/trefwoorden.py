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
        "riot", "riots", "unrest", "uprising", "crackdown", "clampdown", "tear gas", "unrest", "general strike",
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
        "disaster", "state of disaster", "evacuation", "evacuate", "evacuated",
    ],
    "Gezondheid": [
        "outbreak", "epidemic", "pandemic", "cholera", "ebola", "mpox", "dengue", "malaria", "measles",
        "marburg", "bird flu", "avian influenza", "plague", "yellow fever", "zika",
    ],
    "Reizen, grenzen en vervoer": [
        "airport", "airports", "airspace", "flights cancelled", "flights suspended", "border", "borders",
        "border closed", "border crossing", "closed", "shut down", "blockade", "lockdown", "travel ban",
        "travel warning", "travel advisory", "tourists", "tourist",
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
    "career-high", "ncaa", "nba", "nfl", "mlb", "nhl", "tops", "wins title", "world cup", "u-17", "u-19", "u-21",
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


# --- Namen die voor een land te dubbelzinnig zijn ---------------------------------------------------------
# 'Congo' in een kop gaat vrijwel altijd over DR Congo (CD): Congo-Brazzaville (CG) telt alleen mee bij een
# eigen naam. Georgia is ook een Amerikaanse staat: koppen over Georgia Tech, Atlanta e.d. tellen niet voor GE.
TE_BREED: dict[str, set[str]] = {"CG": {"congo"}}
UITSLUITEN: dict[str, re.Pattern] = {
    "GE": re.compile(
        r"\bgeorgia\s+(tech|state|southern|bulldogs|yellow\s+jackets|senate|republican|democrat\w*|gov\w*)\b"
        r"|\batlanta\b|\bsavannah\b|\bu\.?s\.?\s+state\s+of\s+georgia\b|\bgeorgia,\s+u\.?s",
        re.IGNORECASE,
    ),
}
