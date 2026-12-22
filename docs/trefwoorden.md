# Trefwoorden en landnamen voor het nieuws in Signalen

Bron: `reisadvies/trefwoorden.py` (deze pagina is daaruit gemaakt met `scripts/trefwoorden_doc.py`).
Een kop telt mee als hij een naam van het land bevat én een trefwoord, en niet is uitgesloten. De
bronnen zijn Engelstalig, dus de woorden ook. Weggefilterde koppen staan met de reden in
`uitgefilterd.json` op de site (voor steekproeven).

## Trefwoorden per categorie

**Gewapend geweld en oorlog:** war, fighting, clash, clashes, offensive, invasion, incursion, airstrike, air strike, strike, strikes, struck, shelling, bombardment, barrage, artillery, gunfire, firefight, troops, militia, militias, rebels, insurgents, insurgency, ceasefire, truce, escalation, frontline, front line

**Raketten, drones en explosieven:** missile, missiles, ballistic, rocket, rockets, drone, drones, intercept, intercepted, interceptor, air defence, air defense, bomb, bombs, bombing, car bomb, explosion, explosions, explosive, blast, blasts, grenade, grenades, landmine, landmines, mine, ied, detonated, unexploded, shot down, shoots down, downed

**Terrorisme en aanslagen:** terror, terrorist, terrorism, attack, attacks, attacked, attacker, suicide bomber, gunman, gunmen, shooting, mass shooting, stabbing, jihadist, isis, islamic state, al-qaeda, al-shabaab, boko haram, hostage, hostages, plot

**Onrust en politiek:** coup, state of emergency, emergency, martial law, curfew, protest, protests, protesters, riot, riots, unrest, uprising, crackdown, clampdown, tear gas, general strike, election violence, assassination, assassinated, arrested, detained

**Criminaliteit en ontvoering:** kidnap, kidnapped, kidnapping, abducted, abduction, cartel, gang, gangs, murder, killed, killing, dead, deaths, casualties, wounded, injured, piracy, pirates

**Rampen en weer:** earthquake, quake, aftershock, tsunami, volcano, volcanic, eruption, erupts, ash cloud, flood, floods, flooding, flash flood, landslide, mudslide, cyclone, hurricane, typhoon, tropical storm, storm, wildfire, wildfires, bushfire, forest fire, heatwave, drought, disaster, state of disaster, evacuation, evacuate, evacuated, evacuates, blizzard, avalanche, monsoon, sandstorm, dam collapse

**Gezondheid:** outbreak, epidemic, pandemic, cholera, ebola, mpox, dengue, malaria, measles, marburg, bird flu, avian influenza, plague, yellow fever, zika, chikungunya, polio, nipah, lassa, typhoid, meningitis, quarantine

**Reizen, grenzen en vervoer:** airport, airports, airspace, flights cancelled, flights suspended, border, borders, border closed, border crossing, closed, shut down, blockade, lockdown, travel ban, travel warning, travel advisory, tourists, tourist, flights grounded, air traffic control, rail strike, ferry, plane crash, plane crashes, jet crash, jet crashes, helicopter crash, helicopter crashes, aircraft crash, air crash, crash-lands, crash landing, emergency landing

**Consulair:** consulate, foreign nationals, foreigners, stranded

**Infrastructuur en voorzieningen:** blackout, power outage, power cut, internet shutdown, cyberattack, gps jamming, looting, fuel shortage, hackers, hacked, hacking, cyber attack, cyber-attack, data breach

## Uitgesloten (ruis), in lagen

Een kop gaat langs de lagen hieronder, van boven naar beneden; de eerste die past beslist.

1. **Terugblik op een eerder jaar** valt altijd weg: een jaartal van vóór het huidige jaar in de kop
   (niet na 'since' of 'than'). Ook met een hard woord ('the 2024 Vanuatu earthquake').
2. **Altijd weg**, ook met een hard woord:

   - `\bmoderni[sz](e|es|ed|ing)\b`: modernisering
   - `\brunway upgrade\b`: verbouwing van een start- of landingsbaan
   - `\blaunch(es|ed)?\b.{0,50}\bprogra(m|mme)\b`: nieuw programma ('launches … programme')
   - `\bwhere to watch\b`: uitgaanstip ('where to watch')
   - `\bdrone shows?\b`: lichtshow met drones
   - `^\W*(opinion|commentary|comment|editorial|op-ed|column|analysis|perspective|viewpoint)\s*[|:•–—-]`: opinie of commentaar (label van het medium)
   - `[|–—-]\s*(opinion|commentary|editorial|op-ed|analysis)\s*$`: opinie of commentaar (label van het medium)
   - `[:;|]\s+(is|are|can|could|will|would|should|does|do|did|has|have|what|why|how|who|a|an|the)\b[^:;|]*\?\W*$`: beschouwing (vraag na de dubbele punt)
   - `^\W*the (bizarre|strange|secret|untold|forgotten|incredible|surprising|curious|remarkable)\b`: achtergrondverhaal
   - `\|\s*latest news\s*(&|and)\s*updates\W*$`: overzichtspagina van het medium
   - `\b(toward|towards|heading for|headed for|recipe for)\s+(a\s+)?disaster\b`: beeldspraak ('toward disaster')

3. **Harde kernwoorden** (zie onder) of een aantal doden ('at least 100 dead', 'kill 14'): de kop blijft.
4. **Sterk uitgesloten** (sport), ook met een hard woord uit laag 5: football, soccer, cricket, rugby, basketball, tennis, golf, f1, formula 1, grand prix, match, league, olympic, olympics, world cup, fifa, round of 16, u-17, tournament, century, consolation, wicket, wickets, innings, stokes, starc, teammate, teammates, judo, grand slam, boxer, boxers, boxing match, boxing history, tyson fury, anthony joshua, socceroos, matildas, wallabies, all blacks, springboks, real madrid, champions league, la liga, bundesliga, serie a, nba, nfl, mlb, nhl, ufc, wimbledon, atp, wta, athletics, steeplechase, sprinter, goalkeeper, midfielder, medallist, medalist, mbappé, mbappe, messi, ronaldo, socceroo
   - Ook weg: 'one of the country's worst' (terugblik) en een schorsing in sport ('banned 6 games', '3-match ban'; niet 'games' los, want 'war games' is een militaire oefening) of een opstelling ('team for Fiji clash').
   - Bewust níet: 'training' (training camp), 'captain' (scheepskapitein), 'ashes' (reduced to ashes).
5. **Overige harde woorden** (zie onder): de kop blijft.
6. **Uitgesloten woorden:** bear, bears, cub, cubs, dog, dogs, cat, cats, animal, animals, wildlife, zoo, park director, fans, goal, actor, actress, singer, celebrity, film, movie, music, concert, album, award, oscar, dies at, died aged, obituary, recipe, fashion, opinion, editorial, coach, podcast, recap, years of, stock, stocks, shares, earnings, profit, road deaths, fireworks, parades, defence industry, defense industry, nickel, stake, markets, levy, pact, carbon, tailings, crypto, sentenced, jailed, extradited, extradites, extradition, scandal, fugitives, mourn, decades, who is, songs of, toxic waste, art, unesco recognition, heritage list, heritage status, credit card, credit cards, rate cap, interest rate, interest rates
7. **Uitgesloten zinsdelen:**

   - `\bnational identity\b`: beschouwing ('national identity')
   - `\b(king|queen|prince|princess|pope|crown prince)\b.{0,30}\b(meets|visits|tours|receives)\b`: bezoek van een vorst ('king meets')
   - `\breach(es|ed)?\s+(a\s+|an\s+)?(deal|agreement)\b`: overeenkomst ('reaches deal')
   - `\bstrike[sd]?\b.{0,40}\b(deal|pact|agreement)\b`: zakelijke deal ('strike … deal')
   - `\bgeorgia (tech|state)\b`: Amerikaanse sport/universiteit ('Georgia Tech/State')
   - `\b(envoy|envoys|ambassador|ambassadors)\b.{0,40}\b(discuss|discusses|discussed|meet|meets|met)\b`: gesprek van een diplomaat ('envoy … discusses')
   - `\btrade war\b`: handelsoorlog
   - `\bloses \d[\d,.]* (troops|soldiers|personnel)\b`: dagelijkse verliescijfers ('loses 2,367 troops')
   - `\bturf war\b.{0,60}\b(senate|leadership|primary|party)\b|\b(senate|leadership)\b.{0,60}\bturf war\b`: politieke machtsstrijd ('turf war … Senate leadership')
   - `\b(lecturer|professor|teacher)\b.{0,60}\bdrug lab\b`: drugszaak ('lecturer … drug lab')
   - `\bbusiest\b.{0,30}\bairports?\b`: record ('busiest airport')
   - `\bretains?\b.{0,40}\btitle\b`: record ('retains … title')
   - `\(\d+\)|\bpart \d+\b|\bseries\b`: serie of feuilleton ('(3)', 'part 2')
   - `\b(strip|strips|stripped|rename|renames|renamed|renaming)\b.{0,40}\bname\b`: naamswijziging
   - `\bname (is |was )?(stripped|removed|dropped)\b|\brenam(e|es|ed|ing)\b.{0,40}\bairports?\b`: naamswijziging
   - `\b(ambassador|ambassadors|envoy|envoys)\b.{0,40}\b(responds|respond|reacts|says|said|condemns)\b`: reactie van een diplomaat ('ambassador … responds')
   - `\bOSCE meets\b`: vergadering ('OSCE meets')
   - `\b(military|army|forces|ministry|navy|defen[cs]e)\b.{0,20}\breleases? (footage|video)\b`: beelden van het leger ('military releases footage')
   - `\b(documented|captured|seen) in (AP |AFP |Reuters )?photos\b`: fotoserie ('documented in AP photos')
   - `\bregional ECO group\b`: economisch overleg ('regional ECO group')
   - Nieuwsbriefkop: 3 of meer korte, door komma's gescheiden onderwerpen, waarvan het eerste geen
     trefwoord of hard woord heeft ('Nvidia contradiction, Epstein vote, gun rights and Hezbollah protests').

8. **Staking buiten het vervoer:** `\b(staff|nurses|doctors|workers|teachers|employees|unions?|junior doctors)\b.{0,40}\bstrike\b`, tenzij de kop ook iets over vervoer
   zegt (`\b(airports?|rail|railways?|trains?|flights?|ferry|ferries|airlines?|metro|bus|buses)\b`).
9. **Parlementsnieuws:** `\b(mps|parliament|parliamentary|lawmakers)\b`, tenzij er een woord uit 'Onrust en politiek'
   in staat.
10. **Terugblik:** anniversary, years after, years on, years since, years ago.

## Harde veiligheidswoorden

Kernwoorden (laag 3, de lijst van de eigenaar): missile, missiles, drone, drones, explosion, explosions, bomb, bombs, bombing, gunmen, gunman, coup, curfew, state of emergency, riot, riots, unrest, kidnapping, kidnapped, earthquake, tsunami, eruption, hurricane, cyclone, flash flood, landslide, evacuation, ebola, cholera, outbreak, airspace, sabotage, embassy, border closed, closes border, closes its border, closes the border

Overige harde woorden (laag 5: 'Rampen en weer', 'Gezondheid', scheepsrampen, consulair): quake, aftershock, volcano, volcanic, erupts, ash cloud, flood, floods, flooding, mudslide, typhoon, tropical storm, storm, wildfire, wildfires, bushfire, forest fire, heatwave, drought, disaster, state of disaster, evacuate, evacuated, evacuates, blizzard, avalanche, monsoon, sandstorm, dam collapse, epidemic, pandemic, mpox, dengue, malaria, measles, marburg, bird flu, avian influenza, plague, yellow fever, zika, chikungunya, polio, nipah, lassa, typhoid, meningitis, quarantine, capsize, capsizes, capsized, shipwreck, sank, sinks, consulate, tourist, tourists, foreigner, foreigners, foreign nationals, dutch

## Namen die voor een land iets anders betekenen

- Congo-Brazzaville: 'Congo' zonder toevoeging telt niet (dat is vrijwel altijd DR Congo); wel
  Brazzaville, Pointe-Noire en 'Republic of (the) Congo' zonder 'Democratic' ervoor.
- Verenigde Staten: `\b(anglo|latin|south|central|north|african|somali|asian|native|arab|mexican|chinese|indian|korean|japanese|cuban|haitian) american\b|\bwashington (wetland|wwt)\b|\bwashington,? (tyne and wear|sunderland)\b|\bchile\W{0,2}s san francisco\b` telt niet mee.
- Georgië: `\bgeorgia (tech|state|bulldogs)\b` telt niet mee.
- Japan: `\bnhk world japan( news)?\b` telt niet mee.
- Bolivia: `\b(hwy|highway|rd|road)\W+bolivia\b` telt niet mee.
- Soedan: `\bsouth sudan(ese)?\b` telt niet mee.
- Niger: `\bniger (delta|state)\b` telt niet mee.
- India: `\bindian ocean\b` telt niet mee.
- Mexico: `\bnew mexico\b` telt niet mee.
- Turkije: `\b(dead turkey|turkey (bounce|dinner|dinners|day|trot|pardon|pardons|pardoned|sandwich)|(serves?|served|serving|carves?|carved|roast|roasted|thanksgiving|wild|frozen) (up )?turkey|turkeys)\b` telt niet mee.
- Maldiven: `(?<!\bin )(?<!\bto )(?<!\bfrom )(?<!\bat )(?<!\bcapital )(?<!\bgreater )\bmale\b(?! (city|area|region|atoll|hulhumale|police|court|airport|harbour|harbor)\b)` telt niet mee.
- Guinee: `\bguinea (pigs?|fowls?|worms?)\b` telt niet mee.
- Saint Lucia: `\b(st|saint) lucia\b(?=.*\b(south africa|south african|kwazulu|zululand|isimangaliso)\b)|(?<=south africa).*\b(st|saint) lucia\b` telt niet mee.

## Extra namen per land

Naast de officiële naam: andere schrijfwijzen, bijvoeglijke vorm, hoofdstad, steden en gebieden.

| Land | Extra namen |
|---|---|
| Afghanistan | Afghan, Kabul, Kandahar, Taliban |
| Algerije | Algerian, Algiers |
| Armenië | Armenian, Yerevan |
| Aruba | Aruban, Oranjestad |
| Azerbeidzjan | Azerbaijani, Baku, Nagorno-Karabakh |
| Bahrein | Bahraini, Manama |
| Bangladesh | Bangladeshi, Dhaka |
| Belarus | Belarusian, Minsk |
| Brazilië | Brazilian, Rio de Janeiro, Sao Paulo, Brasilia |
| Cambodja | Cambodian, Phnom Penh, Siem Reap |
| Caribisch Nederland | Bonaire, Sint Eustatius, Statia, Saba, Kralendijk |
| China | Chinese, Beijing, Shanghai, Hong Kong |
| Colombia | Colombian, Bogota, Medellin, Cartagena |
| Congo-Brazzaville | Brazzaville, Pointe-Noire |
| Congo-Kinshasa | Congolese, DRC, DR Congo, Kinshasa, Goma, North Kivu, South Kivu, Ituri |
| Cuba | Cuban, Havana |
| Curaçao | Curacao, Willemstad |
| Dominicaanse Republiek | Dominican, Santo Domingo, Punta Cana |
| Duitsland | German, Berlin, Munich |
| Ecuador | Ecuadorian, Quito, Guayaquil |
| Egypte | Egyptian, Cairo, Sinai, Sharm el-Sheikh, Hurghada, Luxor, Alexandria |
| Ethiopië | Ethiopian, Addis Ababa, Tigray, Amhara, Oromia |
| Filipijnen | Philippine, Filipino, Manila, Mindanao, Cebu |
| Frankrijk | French, Paris, Marseille, Corsica |
| Georgië | Georgian, Tbilisi, Abkhazia, South Ossetia |
| Griekenland | Greek, Athens, Crete, Rhodes |
| Haïti | Haitian, Port-au-Prince |
| India | Indian, New Delhi, Delhi, Mumbai, Kashmir, Manipur, Goa |
| Indonesië | Indonesian, Jakarta, Bali, Lombok, Papua, Java, Sumatra |
| Irak | Iraqi, Baghdad, Erbil, Basra, Mosul, Kurdistan, Kirkuk |
| Iran | Iranian, Tehran, Isfahan, Shiraz, Strait of Hormuz |
| Israël | Israeli, Tel Aviv, Jerusalem, Haifa, Eilat, Golan |
| Italië | Italian, Rome, Milan, Naples, Sicily |
| Jamaica | Jamaican, Kingston, Montego Bay |
| Japan | Japanese, Tokyo, Osaka, Kyoto |
| Jemen | Yemeni, Houthi, Houthis, Sanaa, Aden, Red Sea |
| Jordanië | Jordanian, Amman, Aqaba, Petra |
| Kenia | Kenyan, Nairobi, Mombasa |
| Koeweit | Kuwaiti, Kuwait City |
| Libanon | Lebanese, Beirut, Hezbollah, Tyre, Sidon, Bekaa |
| Libië | Libyan, Tripoli, Benghazi |
| Maldiven | Maldivian, Male |
| Maleisië | Malaysian, Kuala Lumpur, Sabah, Penang |
| Mali | Malian, Bamako |
| Marokko | Moroccan, Rabat, Casablanca, Marrakech, Marrakesh, Fez, Tangier, Agadir |
| Mexico | Mexican, Mexico City, Cancun, Tulum, Playa del Carmen, Acapulco, Sinaloa, Chiapas, Guerrero, Jalisco |
| Mozambique | Mozambican, Maputo, Cabo Delgado |
| Myanmar (Birma) | Myanmar, Burmese, Yangon, Naypyidaw, Rakhine, Shan |
| Nepal | Nepalese, Nepali, Kathmandu, Pokhara |
| Nigeria | Nigerian, Lagos, Abuja, Borno |
| Noord-Korea | North Korean, Pyongyang |
| Oeganda | Ugandan, Kampala |
| Oekraïne | Ukrainian, Kyiv, Kiev, Kharkiv, Odesa, Odessa, Zaporizhzhia, Dnipro, Lviv, Donetsk, Crimea |
| Oman | Omani, Muscat, Salalah, Strait of Hormuz, Musandam |
| Pakistan | Pakistani, Islamabad, Karachi, Lahore, Peshawar, Balochistan, Khyber Pakhtunkhwa |
| Palestijnse gebieden | Palestinian, Palestinians, Gaza, West Bank, Ramallah, Jenin, Nablus, Hamas |
| Peru | Peruvian, Lima, Cusco |
| Qatar | Qatari, Doha |
| Rusland | Russian, Moscow, St Petersburg, Belgorod, Kursk |
| Saoedi-Arabië | Saudi, Riyadh, Jeddah, Mecca, Medina |
| Senegal | Senegalese, Dakar |
| Sint-Maarten | Sint Maarten, St Maarten, Philipsburg |
| Soedan | Sudanese, Khartoum, Darfur, Port Sudan, El Fasher, Kordofan |
| Somalië | Somali, Mogadishu, Somaliland, Puntland |
| Spanje | Spanish, Madrid, Barcelona, Canary Islands, Tenerife, Mallorca |
| Sri Lanka | Sri Lankan, Colombo |
| Suriname | Surinamese, Paramaribo |
| Syrië | Syrian, Damascus, Aleppo, Idlib, Homs, Latakia |
| Taiwan | Taiwanese, Taipei |
| Tanzania | Tanzanian, Zanzibar, Dar es Salaam, Arusha, Kilimanjaro |
| Thailand | Thai, Bangkok, Phuket, Chiang Mai, Pattaya, Krabi, Koh Samui |
| Tunesië | Tunisian, Tunis, Djerba, Sousse |
| Turkije | Turkish, Turkiye, Türkiye, Istanbul, Ankara, Antalya, Izmir, Hatay, Gaziantep |
| Venezuela | Venezuelan, Caracas |
| Verenigd Koninkrijk | British, London, Northern Ireland |
| Verenigde Arabische Emiraten | UAE, Emirati, Emirates, Dubai, Abu Dhabi, Sharjah |
| Verenigde Staten | American, Washington, New York, Los Angeles, Florida, California, U.S. |
| Vietnam | Vietnamese, Hanoi, Ho Chi Minh City, Saigon, Da Nang |
| Zuid-Afrika | South African, Johannesburg, Cape Town, Durban, Pretoria |
| Zuid-Korea | South Korean, Seoul, Busan |
| Zuid-Soedan | South Sudanese, Juba |

## Steden en gebieden voor het gebeurtenisland

Staat een bericht bij meer landen, dan komt het volledig bij het land waar het gebeurt. Een stad of
gebied telt als dat land. Weging: 'in/near/across/off <naam>' (4) > naam na een aanvalswoord ('strike
on Kyiv', 3) > naam (2) > bijvoeglijke vorm ('Russian', 1). Bij gelijke weging wint het eerste land in de
kop. Een naam telt niet: vlak vóór embassy, ambassador, envoy of nationals ('German embassy'); na
'ambassador to' of 'envoy to'; na 'from' ('gunfire from Myanmar'); vlak vóór 'border' ('Cambodia border
fence'), behalve 'border city/town/region' ('Mexico border city'). 'US' en 'UK' in hoofdletters zijn de
landen. Een groep (Houthi, Hezbollah, Hamas, Taliban) en een bezitsvorm ('Syria's') wegen als een
bijvoeglijke vorm (1); een bijvoeglijke vorm vóór 'military exercise', 'exercise' of 'drills' weegt 3
('in Saudi military exercise').

| Land | Steden en gebieden |
|---|---|
| Australië | Sydney, Melbourne, Brisbane, Queensland, New South Wales |
| Canada | Ottawa, Toronto, Montreal, Vancouver, Ontario, Quebec, British Columbia, Alberta, Windsor |
| Griekenland | Lesbos, Thessaloniki, Corfu |
| Indonesië | Kendari, Sulawesi, Kalimantan |
| Italië | Lampedusa, Venice, Florence |
| Japan | Hokkaido, Okinawa, Fukuoka, Hiroshima |
| Mauritanië | Nouakchott, Nouadhibou |
| Mexico | Tijuana, Zacatecas, Monterrey, Guadalajara, Baja California, Sonora, Chihuahua, Michoacan, Oaxaca |
| Oekraïne | Kherson, Cherson, Mykolaiv, Sumy, Chernihiv, Poltava, Luhansk, Zaporizhzhia, Zaporizhia, Zaporizja, Donetsk, Dnipro |
| Pakistan | Quetta, Rawalpindi |
| Rusland | Kaliningrad, Rostov, Bryansk, Krasnodar, Chechnya, Dagestan, Siberia, Novoshakhtinsk, Belgorod, Kursk |
| Senegal | Bargny, Saint-Louis, Ziguinchor |
| Soedan | Blue Nile, Gedaref, Omdurman, Kassala |
| Verenigd Koninkrijk | UK, England, Scotland, Wales, Manchester, Birmingham, Liverpool, Glasgow, Edinburgh |
| Verenigde Staten | Alabama, Alaska, Arizona, Arkansas, Colorado, Connecticut, Delaware, Hawaii, Idaho, Illinois, Indiana, Iowa, Kansas, Kentucky, Louisiana, Maryland, Massachusetts, Michigan, Minnesota, Mississippi, Missouri, Montana, Nebraska, Nevada, New Hampshire, New Jersey, New Mexico, North Carolina, North Dakota, Ohio, Oklahoma, Oregon, Pennsylvania, Rhode Island, South Carolina, South Dakota, Tennessee, Texas, Utah, Vermont, Virginia, West Virginia, Wisconsin, Wyoming, Chicago, Houston, Miami, San Francisco, San Diego, Seattle, Boston, Atlanta, Minneapolis, Las Vegas |
