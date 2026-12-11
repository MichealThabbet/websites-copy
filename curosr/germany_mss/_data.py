#!/usr/bin/env python3
"""Build a large German-oriented search dictionary for Christian Oriental MSS."""
from __future__ import annotations

import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent / "dict"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def uniq(seq):
    seen = set()
    out = []
    for x in seq:
        x = (x or "").strip()
        if not x:
            continue
        # collapse internal whitespace
        x = re.sub(r"\s+", " ", x)
        key = x.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(x)
    return out


def variants_token(s: str) -> list[str]:
    """Generate orthographic / transliteration variants for one token/phrase."""
    base = [s]
    # umlaut / ae oe ue ss
    swaps = [
        ("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue"),
        ("ß", "ss"),
        ("c", "k"), ("k", "c"),  # Coptisch/Koptisch style (applied carefully below)
    ]
    # transliteration pairs common in German catalogs
    pairs = [
        ("ph", "f"), ("f", "ph"),
        ("th", "t"),
        ("kh", "ch"), ("ch", "kh"),
        ("sh", "sch"), ("sch", "sh"),
        ("y", "i"), ("i", "y"),
        ("ou", "u"), ("u", "ou"),
        ("aa", "a"), ("ee", "e"),
        ("'", ""), ("ʿ", ""), ("ʾ", ""), ("`", ""),
        ("-", " "), ("-", ""),
        (" ", "-"), (" ", ""),
    ]
    out = set(base)
    for a, b in pairs:
        for cur in list(out):
            if a in cur.casefold():
                # case-preserving simple replace on lower then restore is hard; do lower+title+as-is
                low = cur.replace(a, b).replace(a.upper(), b.upper())
                out.add(low)
                out.add(cur.replace(a, b))
    # German umlaut expansions
    for a, b in [("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue"), ("ß", "ss")]:
        for cur in list(out):
            if a in cur:
                out.add(cur.replace(a, b))
    return uniq(out)


def with_prefixes(names: list[str], prefixes: list[str]) -> list[str]:
    out = []
    for n in names:
        out.append(n)
        for p in prefixes:
            out.append(f"{p} {n}")
            out.append(f"{p}-{n}")
    return uniq(out)


def explode(terms: list[str]) -> list[str]:
    out = []
    for t in terms:
        out.extend(variants_token(t))
    return uniq(out)

# ---------------------------------------------------------------------------
# Core German / scholarly vocabulary
# ---------------------------------------------------------------------------

CORE_DE = [
    # languages / rites
    "Koptisch", "Coptisch", "koptische Handschrift", "koptische Handschriften",
    "Bohairisch", "Bohairic", "bohairisches Koptisch", "Dialekt Bohairisch",
    "Sahidisch", "Sahidic", "sahidisches Koptisch", "Dialekt Sahidisch",
    "Fajjumisch", "Fayyumisch", "Fayyumic", "Achmimisch", "Akhmimisch", "Lykopolitanisch",
    "Syrisch", "Syriac", "syrische Handschrift", "syrische Handschriften",
    "Ostsyriach", "Ostsyriisch", "ostsyrisch", "Nestorianisch", "chaldäisch", "Chaldäisch",
    "Westsyrisch", "westsyrisch", "jakobitisch", "Jakobitisch", "syrisch-orthodox",
    "Garschuni", "Garshuni", "Karschuni", "Karshuni", "arabisch in syrischer Schrift",
    "Christlich-arabisch", "christlich arabisch", "arabisch-christlich", "arabische Christen",
    "Christlich-Orientalisch", "christlicher Orient", "Orientchristentum", "Ostkirche", "Ostkirchen",
    "Äthiopisch", "Ge'ez", "Geez", "äthiopische Handschrift", "Amharisch",
    "Armenisch", "armenische Handschrift", "Georgisch", "griechisch-christlich",
    # manuscript terms
    "Handschrift", "Handschriften", "Manuskript", "Manuskripte", "Codex", "Codices",
    "Palimpsest", "Fragment", "Fragmente", "Pergament", "Papyrus", "Papierhandschrift",
    "Folio", "Blatt", "Bifolia", "Unzial", "Minuskeln", "Kolophon", "Kolophone",
    "Illumination", "Miniatur", "Miniaturen", "Initial", "Rubrik",
    "Digitalisat", "Digitalisierung", "Faksimile", "Mikrofilm", "Mikrofiche",
    "Katalog", "Handschriftenkatalog", "Bestandskatalog", "Sammlung",
    # religion / monastic
    "Christentum", "christlich", "Kirche", "Kirchenvater", "Kirchenväter", "Patristik",
    "Mönchtum", "Mönch", "Mönche", "Nonne", "Kloster", "Klöster", "Klosterbibliothek",
    "Asket", "Asketen", "Askese", "Anachoret", "Anachoreten", "Eremit", "Wüstenväter",
    "Wüstenvater", "Apophthegmata", "Apophthegmata Patrum", "Väterworte", "Sprüche der Väter",
    "Paradies der Väter", "Bustan ar-Ruhban", "Bustan al-Ruhban", "Garten der Mönche",
    "Heiligenvita", "Heiligenleben", "Hagiographie", "Martyrium", "Synaxar", "Synaxarium",
    "Liturgie", "Gottesdienst", "Euchologion", "Horologion", "Menologion", "Lectionarium",
    "Lektionar", "Evangeliar", "Evangelistar", "Psalter", "Psalterium", "Bibelhandschrift",
    "Altes Testament", "Neues Testament", "Evangelium", "Evangelien", "Apostolos",
    "Homilie", "Homilien", "Predigt", "Katechese", "Theologie", "Asketik", "Mystik",
    "Mönchsregel", "Klosterregel", "Ordensregel", "Asketikon", "Philokalia",
    # places Egypt / Levant relevant to German catalogs
    "Ägypten", "egyptisch", "koptisches Ägypten", "Oberägypten", "Unterägypten",
    "Wadi Natrun", "Wādī an-Naṭrūn", "Wadi el-Natrun", "Sketis", "Skythopolis", "Skete",
    "Sketische Wüste", "Nitrische Wüste", "Kellia", "Kellien", "Nitria", "Nitrien",
    "Scetis", "Scitis", "Asket", "Thebais", "Thebäische Wüste",
    "Alexandria", "Alexandrien", "Kairo", "Fustat", "Misr", "Sinai", "Berg Sinai",
    "Jerusalem", "Palästina", "Syrien", "Mesopotamien", "Tur Abdin", "Ṭur ʿAbdin",
    "Mossul", "Mosul", "Edessa", "Nisibis", "Antiochia", "Antiochien",
    # German library / discovery words
    "Orientabteilung", "Orientalische Handschrift", "Orientalische Handschriften",
    "Staatsbibliothek", "Universitätsbibliothek", "Landesbibliothek", "Herzog August",
    "Deutsche Morgenländische Gesellschaft", "DMG", "Verzeichnis der orientalischen Handschriften",
    "VOHD", "KOHD", "FID Orient", "Menadoc", "Qucosa", "DigiZeitschriften",
]

# German catalog connectors / query glue
GLUE = [
    "Handschrift", "Handschriften", "Manuskript", "Codex", "Fragment", "Fragmente",
    "Kloster", "Mönch", "Asket", "Heiliger", "Hl.", "Sankt", "St.", "Anba", "Apa", "Abba",
    "Vita", "Leben", "Homilie", "Kommentar", "Regel", "Liturgie", "Evangeliar", "Psalter",
    "koptisch", "syrisch", "arabisch", "christlich-arabisch", "bohairisch", "sahidisch",
    "Übersetzung", "Version", "Rezension", "Text", "Traktat", "Traktate", "Werk", "Werke",
]

# ---------------------------------------------------------------------------
# Saints / monks — each entry: canonical + alias list (DE/LA/EN/AR-lat)
# ---------------------------------------------------------------------------

SAINTS = {
    # Major monastic founders / Desert Fathers
    "Antonius": ["Antonius der Große", "Antonius Abbas", "Anthony the Great", "Anba Antuniyus",
                 "Anba Antonios", "Apa Antoni", "Antonios", "St. Anthony", "Heiliger Antonius",
                 "Antonius von Ägypten", "Anba Antona"],
    "Makarios": ["Makarios der Ägypter", "Makarios der Große", "Macarius the Great",
                 "Anba Maqar", "Anba Makar", "Apa Makari", "Macarius Aegyptius",
                 "Makarios von Ägypten", "Heiliger Makarios", "Anba Maqqar"],
    "Makarios von Alexandria": ["Makarios der Alexandriner", "Macarius of Alexandria",
                                "Anba Maqar al-Iskandari"],
    "Pachomius": ["Pachomios", "Pachomius der Große", "Anba Bakhum", "Anba Pakhom",
                  "Apa Pakhomi", "Pachôme", "Heiliger Pachomius", "Pachomianisch"],
    "Schenute": ["Schenoute", "Shenoute", "Shenute", "Sinuthius", "Anba Shenuda",
                 "Anba Shenouda", "Shenouda", "Apa Shenoute", "Schenute von Atripe",
                 "Weißes Kloster", "Schenute Archimandrit"],
    "Johannes Kolobos": ["Johannes der Zwerg", "John the Little", "John Colobos",
                         "Anba Yuhannis al-Qasir", "Yuhanna al-Qasir", "Apa John Colobos",
                         "Johannes der Kleine", "John the Short"],
    "Moses der Schwarze": ["Moses der Äthiopier", "Moses Black", "Moses the Black",
                           "Anba Musa al-Aswad", "Apa Moses", "Moses von Sketis",
                           "Heiliger Moses der Schwarze"],
    "Isidor von Pelusium": ["Isidoros", "Isidore of Pelusium", "Anba Isidoros",
                            "Isidor von Sketis", "Apa Isidore"],
    "Isidor der Priester": ["Isidor von Sketis", "Anba Isidurus", "Isidore the Priest"],
    "Arsenios": ["Arsenius", "Arsenius der Große", "Anba Arsenyus", "Apa Arsenius",
                 "Arsenios der Große"],
    "Poimen": ["Poemen", "Abba Poemen", "Anba Bimen", "Apa Poimen", "Poimen der Hirte"],
    "Agathon": ["Abba Agathon", "Anba Aghatun", "Apa Agathon"],
    "Amun": ["Amoun", "Ammonas", "Anba Amun", "Apa Amoun", "Amoun von Nitria"],
    "Bessarion": ["Bessario", "Anba Bisara", "Apa Bessarion"],
    "Daniel von Sketis": ["Daniel of Scetis", "Anba Daniyal", "Apa Daniel"],
    "Johannes von Lykopolis": ["John of Lycopolis", "Anba Yuhanna"],
    "Onuphrios": ["Onuphrius", "Onophrios", "Anba Abib", "Apa Onuphrius", "Heiliger Onuphrios"],
    "Paulus von Theben": ["Paul of Thebes", "Paulus Eremita", "Anba Bula", "Apa Paul"],
    "Hilarion": ["Hilarion der Große", "Anba Hilaryun"],
    "Ephräm der Syrer": ["Ephrämd der Syrer", "Ephrem the Syrian", "Ephraem Syrus",
                         "Mar Afrem", "Mar Ephrem", "Aphrem", "Ephraim der Syrer",
                         "Heiliger Ephräm", "Ephraem der Syrer", "Mar Afram"],
    "Isaak von Ninive": ["Isaak der Syrer", "Isaac of Nineveh", "Isaac the Syrian",
                         "Mar Ishaq", "Mar Isaac", "Isaak Ninivita", "Asketische Homilien",
                         "Heiliger Isaak der Syrer", "Ishaq an-Ninawi"],
    "Jakob von Sarug": ["Jacob of Serugh", "Jakob von Serugh", "Mar Ya'qub", "Mar Jakob",
                        "Jacob of Batnan", "Jakob von Batnan"],
    "Jakob von Edessa": ["Jacob of Edessa", "Mar Ya'qub d-Urhoy"],
    "Philoxenos von Mabbug": ["Philoxenus", "Mar Aksenaya", "Philoxenus of Mabbug"],
    "Severus von Antiochien": ["Severus of Antioch", "Severos", "Mar Sawira"],
    "Barhebraeus": ["Bar Hebraeus", "Gregorius Barhebraeus", "Abu al-Faraj", "Ibn al-Ibri"],
    "Narsai": ["Narses", "Mar Narsai", "Narsai von Nisibis"],
    "Aphrahat": ["Aphraates", "Persischer Weise", "Mar Afrahat"],
    "Theodor von Mopsuestia": ["Theodore of Mopsuestia", "Mar Theodore"],
    "Johannes Chrysostomos": ["Johannes Chrysostomus", "John Chrysostom", "Anba Yuhanna Fam al-Dhahab",
                              "Chrysostomus", "Goldmund"],
    "Basilius der Große": ["Basilius", "Basil the Great", "Anba Basiliyus", "Basileios"],
    "Gregor von Nazianz": ["Gregor Nazianzen", "Anba Ghrighuriyus"],
    "Athanasius": ["Athanasius der Große", "Athanasius von Alexandria", "Anba Athanasiyus",
                   "Athanasios"],
    "Kyrill von Alexandria": ["Cyril of Alexandria", "Anba Kirillus", "Kyrillos"],
    "Dioskoros": ["Dioscorus", "Anba Diyusqurus", "Dioskoros von Alexandria"],
    "Timotheos Ailuros": ["Timothy Aelurus", "Anba Timotheos"],
    "Theodosius von Alexandria": ["Anba Theodhosius"],
    "Benjamin von Alexandria": ["Anba Binyamin", "Benjamin I"],
    "Samuel von Qalamun": ["Samuel of Qalamun", "Anba Samuel", "Anba Samu'il al-Qalamuni"],
    "Bishoi": ["Bishoy", "Pishoi", "Anba Bishoy", "Apa Bishoi", "Heiliger Bishoi"],
    "Johannes Kama": ["John Kame", "Anba Yuhannis Kama", "Anba Yahnis Kama", "John the Black"],
    "Maximus und Domitius": ["Maximus and Domitius", "Maximos und Domadios",
                             "Anba Maximus", "Anba Domadius", "Heilige Römer Maximus Domitius",
                             "Maximus Domadius", "al-Rumiyyin"],
    "Barsuma": ["Barsauma", "Anba Barsuma", "Mar Barsauma"],
    "Simon der Stylit": ["Symeon Stylites", "Mar Sem'an", "Simeon Säulenheiliger"],
    "Mar Maron": ["Maron", "Marun", "Heiliger Maron"],
    "Mar Elian": ["Julianus", "Anba Iliyan"],
    "Georg": ["Georgios", "Mar Girgis", "Mar Gerges", "Heiliger Georg", "St. Georg",
              "Mari Girgis", "Georg der Märtyrer"],
    "Menas": ["Mina", "Mar Mina", "Abu Mina", "Heiliger Menas", "St. Menas", "Apa Mina"],
    "Merkurios": ["Mercurius", "Abu Sayfain", "Anba Merkurius", "Philopater Merkurios"],
    "Theodor Stratelates": ["Theodore Stratilates", "Anba Tadros", "Amir Tadros"],
    "Viktor": ["Victor", "Anba Buqtur", "Apa Victor"],
    "Claudius": ["Anba Iqludius", "Apa Claudius"],
    "Psote": ["Anba Bisada", "Psote von Psoi"],
    "Sidhom Bishai": ["Sidhom", "Anba Sidhom"],
    "Demiana": ["Dimyana", "Heilige Demiana", "Sitt Demiana"],
    "Marina": ["Marina die Mönchin", "Heilige Marina", "Anba Marina"],
    "Maria von Ägypten": ["Mary of Egypt", "Maria Aegyptiaca", "Heilige Maria von Ägypten"],
    "Syncletica": ["Syncletica von Alexandria", "Heilige Synkletika"],
    "Sarah die Einsiedlerin": ["Amma Sarah", "Sarah of the Desert"],
    "Thekla": ["Heilige Thekla", "Thecla"],
    "Katharina von Alexandria": ["Catherine of Alexandria", "Heilige Katharina"],
    "Barbara": ["Heilige Barbara"],
    "Irini": ["Irene", "Heilige Irene"],
    "Verena": ["Heilige Verena"],
    "Apollonia": ["Heilige Apollonia"],
    "Kyriakos": ["Cyriacus", "Anba Qiryaqus"],
    "Julitta": ["Julietta"],
    "Abib und Apollo": ["Apa Apollo", "Anba Abib", "Apollo und Abib"],
    "Phoibammon": ["Anba Bibamun", "Apa Phoibammon"],
    "Pisentius": ["Pisentios", "Anba Bisanti", "Pisentius von Koptos"],
    "Abraham von Farshut": ["Anba Abraam", "Abraham of Farshut"],
    "Zacharias von Sakha": ["Anba Zakarya"],
    "Rufus von Shotep": ["Anba Rufus"],
    "Agathon der Stylit": ["Anba Aghatun"],
    "Matta el-Maskin": ["Matta al-Maskin", "Matthew the Poor", "Anba Matta"],
    "Kyrillos VI": ["Cyril VI", "Anba Kirillus VI", "Papa Kirillos"],
    "Shenouda III": ["Shenouda", "Anba Shenouda III", "Papst Schenuda"],
    "Athanasius von Qus": ["Anba Athanasius"],
    "Isaiah der Asket": ["Isaiah of Scetis", "Isaiah of Gaza", "Anba Ishiya",
                         "Anba Isaiah al-Asqiti", "Abba Isaiah", "Asketikon des Jesaja",
                         "Jesaja von Sketis"],
    "Evagrios Pontikos": ["Evagrius Ponticus", "Evagrius", "Anba Awaghris"],
    "Kassian": ["Johannes Cassianus", "John Cassian", "Cassian"],
    "Palladios": ["Palladius", "Historia Lausiaca", "Lausiac History"],
    "Rufinus": ["Rufinus von Aquileia", "Historia Monachorum"],
    "Hieronymus": ["Jerome", "Vitae Patrum"],
    "Thomas von Marga": ["Thomas of Marga", "Book of Governors"],
    "Dadisho Qatraya": ["Dadisho", "Dadisho of Qatar"],
    "Johannes von Dalyatha": ["John of Dalyatha", "John Saba"],
    "Joseph Hazzaya": ["Joseph the Seer", "Yawsep Hazzaya"],
    "Sahdona": ["Martyrius Sahdona"],
    "Isaak von Antiocheia": ["Isaac of Antioch", "Mar Ishaq"],
    "Balai": ["Mar Balai"],
    "Kyrillonas": ["Cyrillonas"],
    "Rabbula": ["Rabbula von Edessa", "Mar Rabbula"],
    "Addai": ["Mar Addai", "Thaddaeus", "Doctrina Addai"],
    "Mari": ["Mar Mari"],
    "Sergius und Bacchus": ["Sergios Bakchos", "Mar Sarkis"],
    "Kosmas und Damian": ["Cosmas Damian", "Anba Qozman"],
    "Abu Tij": [],
    "Takla Haymanot": ["Takla Haymanot äthiopisch"],
    "Yared": ["Saint Yared"],
    "Frumentius": ["Abba Salama", "Frumentios"],
    "Nine Saints": ["Neun Heilige Äthiopien"],
}

MONASTERIES = {
    "Kloster des Heiligen Makarios": ["Deir Anba Maqar", "Monastery of St Macarius",
                                      "Makarioskloster", "Dayr Anba Maqar", "Wadi Natrun Makarios"],
    "Kloster des Heiligen Bishoi": ["Deir Anba Bishoy", "Bishoi-Kloster", "Dayr Anba Bishoi"],
    "Kloster der Syrer": ["Deir al-Surian", "Syrian Monastery", "Dayr al-Suryan",
                          "Syrisches Kloster Wadi Natrun", "Kloster der Jungfrau"],
    "Kloster des Heiligen Baramus": ["Deir al-Baramus", "Paromeos", "Romaios-Kloster",
                                     "Dayr al-Baramus", "Maximus Domitius Kloster"],
    "Kloster des Heiligen Antonius": ["Deir Anba Antuniyus", "St Anthony Monastery",
                                      "Antoniuskloster Rotes Meer", "Dayr Anba Antonios"],
    "Kloster des Heiligen Paulus": ["Deir Anba Bula", "St Paul the Theban", "Pauluskloster"],
    "Weißes Kloster": ["Deir al-Abyad", "White Monastery", "Sohag", "Atripe", "Schenute-Kloster",
                       "Dayr Anba Shenouda"],
    "Rotes Kloster": ["Deir al-Ahmar", "Red Monastery", "Dayr Anba Bishoi Sohag"],
    "Kloster des Heiligen Samuel": ["Deir Anba Samu'il", "Qalamun", "Samuelkloster"],
    "Kloster des Heiligen Minas": ["Abu Mina", "Menasstadt", "Dayr Mar Mina"],
    "Kloster des Heiligen Georg": ["Deir Mar Girgis", "Georgskloster"],
    "Kloster des Heiligen Merkurios": ["Abu Sayfain Kloster", "Dayr Abu Sayfain"],
    "Kloster der Jungfrau von al-Muharraq": ["Deir al-Muharraq", "Muharraq", "al-Qusiya"],
    "Kloster des Heiligen Pishoi in Sohag": ["Red Monastery Pishoi"],
    "Kloster des Heiligen Johannes Kama": ["Dayr Yuhannis Kama"],
    "Kloster des Heiligen Thomas": ["Dayr Anba Tuma"],
    "Kloster des Erzengels Michael": ["Dayr al-Malak Mikhail"],
    "Kloster des Heiligen Shenouda": ["Dayr Anba Shenouda"],
    "Kellia": ["Kellia-Klöster", "Cells of Kellia"],
    "Nitria": ["Mount Nitria", "Gebel Nitria"],
    "Sketis": ["Scetis", "Wadi Natrun Sketis"],
    "Sinai Katharinenkloster": ["Katharinenkloster", "Saint Catherine Monastery",
                                "Kloster der Heiligen Katharina", "St. Catherine Sinai"],
    "Mar Mattai": ["Kloster Mar Mattai", "Sheikh Matta", "Mosul"],
    "Mar Behnam": ["Kloster Mar Behnam"],
    "Mar Gabriel": ["Mor Gabriel", "Qartmin", "Tur Abdin"],
    "Mor Hananyo": ["Dayro d-Mor Hananyo", "Saffron Monastery", "Deir al-Za'faran"],
    "Mor Augen": ["Mar Awgin", "Awgin-Kloster"],
    "Rabban Hormizd": ["Kloster Rabban Hormizd", "Alqosh"],
    "Mar Elia": ["Kloster Mar Elia"],
    "Qenneshre": ["Qenneshrin", "Kennessrin"],
    "Telkepe": ["Tel Keppe"],
    "Deir es-Surian": ["Syrian Monastery Nitria"],
    "Anba Hadra": ["St Simeon Aswan", "Deir Anba Hadra"],
    "Esna Klöster": ["Deir al-Shuhada Esna"],
    "Nag Hammadi": ["Nag-Hammadi", "Chenoboskion"],
}

BIBLE_BOOKS = [
    "Genesis", "Exodus", "Levitikus", "Numeri", "Deuteronomium",
    "Josua", "Richter", "Ruth", "Samuel", "Könige", "Chronik", "Esra", "Nehemia", "Esther",
    "Hiob", "Psalmen", "Psalm", "Sprüche", "Prediger", "Hoheslied", "Jesaja", "Jeremia",
    "Klagelieder", "Ezechiel", "Daniel", "Hosea", "Joel", "Amos", "Obadja", "Jona", "Micha",
    "Nahum", "Habakuk", "Zephanja", "Haggai", "Sacharja", "Maleachi",
    "Tobit", "Judit", "Weisheit", "Sirach", "Baruch", "Makkabäer",
    "Matthäus", "Markus", "Lukas", "Johannes", "Apostelgeschichte",
    "Römer", "Korinther", "Galater", "Epheser", "Philipper", "Kolosser",
    "Thessalonicher", "Timotheus", "Titus", "Philemon", "Hebräer",
    "Jakobus", "Petrus", "Judas", "Apokalypse", "Offenbarung",
    "Tetraevangelium", "Tetraevangeliar", "Peschitta", "Peshitta", "Harklensis", "Harklean",
    "Septuaginta", "LXX", "Hexapla", "Diatessaron", "Vetus Latina",
]

WORKS = [
    "Apophthegmata Patrum", "Sprüche der Väter", "Väterprüche", "Gerontikon",
    "Historia Lausiaca", "Historia Monachorum", "Vitae Patrum", "Paradies der Väter",
    "Bustan ar-Ruhban", "Bustan al-Ruhban", "Garten der Mönche", "Bustan al-rohban",
    "Asketikon", "Asketische Homilien", "Mönchsregeln", "Regel des Pachomius",
    "Regel des Basilius", "Regel des Schenute", "Canones", "Kanones",
    "Philokalia", "Philokalie", "Stufenleiter", "Scala Paradisi", "Johannes Klimakos",
    "Praktikos", "Kephalaia Gnostika", "Antirrhetikos",
    "Katechesen", "Festbriefe", "Osterfestbrief", "Tomus",
    "Gegen die Arianer", "De incarnatione", "Leben des Antonius", "Vita Antonii",
    "Leben des Pachomius", "Vita Pachomii", "Encomium", "Enkomion",
    "Marienlob", "Theotokia", "Difnar", "Antiphonar", "Psalmodie", "Tasbeha",
    "Agpeya", "Stundengebet", "Euchologion", "Liturgie des Basilius",
    "Liturgie des Gregorius", "Liturgie des Kyrillus", "Anaphora",
    "Synaxarium", "Synaxar", "koptisches Synaxar", "arabisches Synaxar",
    "Kirchengeschichte", "Chronik", "Weltchronik", "Martyrologium",
    "Hexaemeron", "Hexameron", "Kommentar zu den Psalmen", "Evangelienkommentar",
    "Pauluskommentar", "Scholien", "Catena", "Katenen",
    "Liber Graduum", "Buch der Stufen", "Demonstrationen Aphrahat",
    "Memre", "Madrashe", "Sughyatha", "Turgama",
    "Buch der Taube", "Ethikon", "Nomokanon", "Hudoye",
    "Paradies der Väter syrisch", "Buch der Gouverneure", "Book of Governors",
    "Paradies der Mönche", "The Paradise of the Holy Fathers",
    "Lehren der Mönche", "Mönchsunterweisung", "geistliche Reden",
    "Geistliche Homilien", "Asketische Reden", "mystische Traktate",
    "Über das Gebet", "Über die Reinheit des Herzens", "Über die Stille",
    "Kephalaia", "Centurien", "Hundertsprüche",
]

# Extra Arabic/Coptic liturgical & name particles often in German catalogs
PARTICLES = [
    "Anba", "Apa", "Abba", "Amma", "Mar", "Mor", "Mari", "Sitt", "Abu", "Dayr", "Deir",
    "Qiddīs", "Qiddis", "al-Qiddis", "ar-Rahib", "ar-Ruhban", "al-Asqit", "al-Barramus",
    "al-Suriani", "al-Suryan", "Wadi", "Gebel", "Kom", "Tell",
]

# German library names (for later search targeting — include as keywords)
LIBRARIES_DE = [
    "Staatsbibliothek zu Berlin", "SBB", "Preußischer Kulturbesitz",
    "Bayerische Staatsbibliothek", "BSB München", "München Orient",
    "Universitätsbibliothek Leipzig", "UB Leipzig", "Refaiya",
    "Universitätsbibliothek Tübingen", "UB Tübingen", "Mauchamp",
    "Universitätsbibliothek Göttingen", "SUB Göttingen",
    "Universitätsbibliothek Heidelberg", "UB Heidelberg",
    "Universitätsbibliothek Hamburg", "SUB Hamburg",
    "Universitätsbibliothek Köln", "USB Köln",
    "Universitätsbibliothek Bonn", "ULB Bonn", "Goussen", "Sammlung Goussen",
    "Universitätsbibliothek Freiburg",
    "Universitätsbibliothek Frankfurt", "UB Frankfurt", "Johann Christian Senckenberg",
    "Universitätsbibliothek Halle", "ULB Halle", "Bibliotheca Orientalis",
    "Herzog August Bibliothek", "HAB Wolfenbüttel",
    "Staatsbibliothek Bamberg", "Staats- und Universitätsbibliothek Hamburg",
    "Deutsche Nationalbibliothek", "DNB",
    "Orient-Institut Beirut", "Orient-Institut Istanbul",
    "Max Planck", "VOHD", "KOHD", "FID Nahost", "Menadoc",
    "Qalamos", "Qalamos Portal", "Handschriftenportal", "deutsche Handschriftenportale",
]


def expand_saint_block() -> list[str]:
    prefs = [
        "Hl.", "Heiliger", "Heilige", "Sankt", "St.", "Sanctus", "Sancta",
        "Anba", "Apa", "Abba", "Mar", "Mor", "Vater", "Wüstenvater",
        "Leben des", "Vita", "Enkomion auf", "Homilie des", "Homilien des",
        "Regel des", "Werke des", "Asketikon des", "Briefe des", "Traktat des",
        "koptisch", "syrisch", "arabisch", "christlich-arabisch",
        "Handschrift", "Codex",
    ]
    out = []
    for canon, aliases in SAINTS.items():
        names = uniq([canon] + aliases)
        names = explode(names)
        out.extend(names)
        out.extend(with_prefixes(names, prefs))
        # combinatorial short forms
        for n in names[:12]:
            for g in ["Handschrift", "Homilie", "Vita", "Kloster", "Liturgie", "Kommentar"]:
                out.append(f"{n} {g}")
                out.append(f"{g} {n}")
    return uniq(out)


def expand_monastery_block() -> list[str]:
    prefs = ["Kloster", "Dayr", "Deir", "Mönchskloster", "Koptisches Kloster",
             "syrisches Kloster", "Handschriften aus", "Bibliothek", "Bestand"]
    out = []
    for canon, aliases in MONASTERIES.items():
        names = explode(uniq([canon] + aliases))
        out.extend(names)
        out.extend(with_prefixes(names, prefs))
        for n in names[:10]:
            out.append(f"{n} Handschrift")
            out.append(f"{n} Handschriften")
            out.append(f"Handschriften {n}")
            out.append(f"koptisch {n}")
            out.append(f"syrisch {n}")
    return uniq(out)


def expand_bible_block() -> list[str]:
    prefs_lang = [
        "koptisch", "bohairisch", "sahidisch", "syrisch", "peshitta", "arabisch",
        "christlich-arabisch", "garschuni", "äthiopisch", "griechisch",
    ]
    forms = ["", "Handschrift", "Codex", "Fragment", "Lektionar", "Kommentar", "Übersetzung"]
    out = []
    books = explode(BIBLE_BOOKS)
    for b in books:
        out.append(b)
        for lang in prefs_lang:
            out.append(f"{lang} {b}")
            out.append(f"{b} {lang}")
            for f in forms:
                if not f:
                    continue
                out.append(f"{lang} {b} {f}")
                out.append(f"{b} {f} {lang}")
    # gospel phrases
    for g in ["Evangeliar", "Evangelistar", "Tetraevangelium", "Tetraevangeliar", "Psalter"]:
        for lang in prefs_lang:
            out.append(f"{lang} {g}")
            out.append(f"{g} {lang}")
    return uniq(out)


def expand_works_block() -> list[str]:
    out = explode(WORKS)
    for w in list(out):
        for lang in ["koptisch", "syrisch", "arabisch", "christlich-arabisch", "griechisch", "lateinisch"]:
            out.append(f"{w} {lang}")
            out.append(f"{lang} {w}")
        for f in ["Handschrift", "Codex", "Text", "Übersetzung", "Edition"]:
            out.append(f"{w} {f}")
    return uniq(out)


def expand_core() -> list[str]:
    out = explode(CORE_DE + PARTICLES + LIBRARIES_DE)
    # language × object matrix
    langs = [
        "koptisch", "bohairisch", "sahidisch", "syrisch", "ostsyrisch", "westsyrisch",
        "arabisch", "christlich-arabisch", "garschuni", "äthiopisch", "armenisch", "griechisch",
    ]
    objs = [
        "Handschrift", "Handschriften", "Manuskript", "Codex", "Fragment", "Fragmente",
        "Evangeliar", "Psalter", "Lektionar", "Liturgie", "Homilie", "Homilien",
        "Synaxar", "Bibel", "Neues Testament", "Altes Testament", "Asketik",
        "Mönchsregel", "Heiligenvita", "Kloster", "Katalog",
    ]
    for lang in langs:
        for obj in objs:
            out.append(f"{lang} {obj}")
            out.append(f"{obj} {lang}")
            out.append(f"{lang}e {obj}" if not lang.endswith("sch") else f"{lang}e {obj}")
            # German adjective agreement rough forms
            out.append(f"{lang.capitalize()}e {obj}")
            out.append(f"{lang.capitalize()}er {obj}")
            out.append(f"{lang.capitalize()}es {obj}")
    # place × manuscript
    places = [
        "Wadi Natrun", "Sketis", "Nitria", "Kellia", "Sinai", "Sohag", "Atripe",
        "Alexandria", "Kairo", "Tur Abdin", "Mossul", "Edessa", "Ägypten",
    ]
    for p in places:
        for obj in objs[:10]:
            out.append(f"{p} {obj}")
            out.append(f"{obj} {p}")
    return uniq(out)


def expand_combo_boost(existing: list[str], limit_base: int = 8000) -> list[str]:
    """Controlled combinatorial boost toward large lexicon size."""
    out = []
    base = existing[:limit_base]
    suffixes = [
        "Handschrift", "Handschriften", "Digitalisat", "Katalog", "Fragment",
        "Edition", "Übersetzung", "Kommentar", "Homilie", "Vita",
    ]
    prefixes = [
        "koptisch", "syrisch", "arabisch", "christlich-arabisch", "bohairisch", "sahidisch",
        "Hl.", "Anba", "Apa", "Mar", "Kloster",
    ]
    for t in base:
        # skip already very long phrases
        if len(t) > 60 or t.count(" ") > 5:
            continue
        for s in suffixes:
            if s.casefold() in t.casefold():
                continue
            out.append(f"{t} {s}")
        for p in prefixes:
            if t.casefold().startswith(p.casefold()):
                continue
            out.append(f"{p} {t}")
    return uniq(out)


def main():
    """Delegate to curated ~40k builder for reproducible quality output."""
    import runpy
    # The curation logic lives in the one-shot path used by the agent;
    # keep this module as the data+helpers source of truth.
    print("Data module OK. Generate with: python3 curosr/germany_mss/generate_40k.py")
    print(
        {
            "saints": len(SAINTS),
            "monasteries": len(MONASTERIES),
            "bible_books": len(BIBLE_BOOKS),
            "works": len(WORKS),
            "libraries_de": len(LIBRARIES_DE),
            "core_seeds": len(CORE_DE),
        }
    )


if __name__ == "__main__":
    main()
