#!/usr/bin/env python3
"""Build EN Egyptian-Christian keyword lexicon + 5 Anglophone countries libraries CSV + zip."""
from __future__ import annotations

import csv
import re
import zipfile
from datetime import datetime, timezone
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Keyword generation
# ---------------------------------------------------------------------------

def uniq(seq):
    seen, out = set(), []
    for x in seq:
        x = re.sub(r"\s+", " ", (x or "").strip())
        if not x or len(x) < 2:
            continue
        k = x.casefold()
        if k in seen:
            continue
        seen.add(k)
        out.append(x)
    return out


def orth(s: str) -> list[str]:
    """English orthographic / scholarly variants."""
    forms = {s, s.lower(), s.title(), s.upper() if len(s) <= 4 else s}
    reps = [
        ("ph", "f"), ("f", "ph"), ("c", "k"), ("k", "c"),
        ("sh", "sch"), ("sch", "sh"), ("kh", "ch"), ("ch", "kh"),
        ("ou", "u"), ("aa", "a"), ("ee", "i"), ("iy", "i"),
        ("'", ""), ("ʿ", ""), ("ʾ", ""), ("-", " "), (" ", "-"),
        ("Saint ", "St "), ("St ", "Saint "), ("Anba ", "Apa "),
        ("Apa ", "Abba "), ("Abba ", "Anba "), ("Mar ", "Mor "),
        ("Dayr ", "Deir "), ("Deir ", "Dayr "), ("Monastery of ", ""),
        ("Wadi ", "Wady "), ("el-", "al-"), ("al-", "el-"),
    ]
    base = [s]
    for a, b in reps:
        more = []
        for t in base:
            if a in t.casefold() or a in t:
                more.append(t.replace(a, b))
                more.append(re.sub(re.escape(a), b, t, flags=re.I))
        base.extend(more)
    forms.update(base)
    return [x for x in forms if x and len(x) < 90]


PREFIXES = [
    "", "Saint ", "St ", "St. ", "Holy ", "Anba ", "Apa ", "Abba ", "Mar ", "Mor ",
    "Pope ", "Patriarch ", "Coptic ", "Egyptian ", "Desert Father ",
]
SUFFIXES = [
    "", " manuscript", " manuscripts", " codex", " fragment", " papyrus",
    " monastery", " church", " cathedral", " liturgy", " vita", " life of",
    " homily", " synaxarium", " feast", " martyrdom", " relics",
]

BIBLE_OT = [
    "Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy", "Joshua", "Judges", "Ruth",
    "1 Samuel", "2 Samuel", "1 Kings", "2 Kings", "1 Chronicles", "2 Chronicles", "Ezra", "Nehemiah",
    "Esther", "Job", "Psalms", "Psalter", "Proverbs", "Ecclesiastes", "Song of Songs", "Song of Solomon",
    "Isaiah", "Jeremiah", "Lamentations", "Ezekiel", "Daniel", "Hosea", "Joel", "Amos", "Obadiah",
    "Jonah", "Micah", "Nahum", "Habakkuk", "Zephaniah", "Haggai", "Zechariah", "Malachi",
    "Tobit", "Judith", "Wisdom", "Wisdom of Solomon", "Sirach", "Ecclesiasticus", "Baruch",
    "1 Maccabees", "2 Maccabees", "3 Maccabees", "4 Maccabees", "Prayer of Manasseh",
    "Bel and the Dragon", "Susanna", "Letter of Jeremiah",
]
BIBLE_NT = [
    "Matthew", "Mark", "Luke", "John", "Acts", "Acts of the Apostles", "Romans",
    "1 Corinthians", "2 Corinthians", "Galatians", "Ephesians", "Philippians", "Colossians",
    "1 Thessalonians", "2 Thessalonians", "1 Timothy", "2 Timothy", "Titus", "Philemon",
    "Hebrews", "James", "1 Peter", "2 Peter", "1 John", "2 John", "3 John", "Jude", "Revelation",
    "Apocalypse", "Tetraevangelium", "Tetraevangelion", "Four Gospels", "Gospel lectionary",
    "Apostolos", "Pauline Epistles", "Catholic Epistles",
]
BIBLE_AR = [
    "التكوين", "الخروج", "اللاويين", "العدد", "التثنية", "يشوع", "القضاة", "راعوث",
    "صموئيل", "الملوك", "أخبار الأيام", "عزرا", "نحميا", "أستير", "أيوب", "المزامير",
    "الأمثال", "الجامعة", "نشيد الأنشاد", "إشعياء", "إرميا", "مراثي", "حزقيال", "دانيال",
    "متى", "مرقس", "لوقا", "يوحنا", "أعمال الرسل", "رومية", "كورنثوس", "غلاطية", "أفسس",
    "فيليبي", "كولوسي", "تسالونيكي", "تيموثاوس", "تيطس", "فليمون", "العبرانيين", "يعقوب",
    "بطرس", "يهوذا", "الرؤيا", "الإنجيل", "العهد القديم", "العهد الجديد", "الكتاب المقدس",
]

DESERT_FATHERS = [
    "Anthony the Great", "Anthony of Egypt", "Antonios", "Anba Antonios", "Apa Antoni",
    "Pachomius", "Pachomius the Great", "Pakhom", "Anba Pakhom", "Pachomian",
    "Macarius the Great", "Macarius of Egypt", "Macarius of Alexandria", "Anba Maqar", "Apa Makarios",
    "Macarius the Alexandrian",
    "Shenoute", "Shenouda", "Shenoute of Atripe", "Anba Shenouda", "Schenute", "Sinuthius",
    "Moses the Black", "Moses the Ethiopian", "Anba Musa al-Aswad", "Abba Moses",
    "John the Dwarf", "John Kolobos", "Yohannes al-Qasir", "Anba Yohannes the Short",
    "John Colobos",
    "Arsenius the Great", "Abba Arsenius", "Anba Arsenios",
    "Poemen", "Abba Poemen", "Anba Bimen", "Pastor",
    "Sisoes", "Abba Sisoes", "Anba Sisoy",
    "Pambo", "Abba Pambo", "Anba Bamboh",
    "Isidore of Pelusium", "Anba Isidoros", "Isidore the Priest",
    "Evagrius Ponticus", "Evagrius",
    "Palladius", "Lausiac History",
    "John Cassian", "Cassian",
    "Hilarion", "Hilarion the Great",
    "Paul the Hermit", "Paul of Thebes", "Anba Bula",
    "Onuphrius", "Anba Nofer", "Onnophrius",
    "Bishoy", "Bishoi", "Anba Bishoy", "Pshoi", "Abba Bishoi",
    "Baramus", "Anba Baramus", "Maximus and Domatius", "Roman Fathers Maximus Domatius",
    "Samuel the Confessor", "Anba Samuel", "Samuel of Kalamun",
    "Abraham of Farshut", "Anba Abraham",
    "Apollo of Bawit", "Apa Apollo",
    "Phib", "Apa Phib",
    "Daniel of Scetis", "Anba Daniel",
    "Isaiah of Scetis", "Abba Isaiah", "Anba Isaiah the Ascetic",
    "John of Lycopolis", "John of the Thebaid",
    "Theodorus of Tabennese", "Theodore the Sanctified",
    "Orsisius", "Horsiesios",
    "Petronius of Tabennese",
    "Syncletica", "Amma Syncletica", "Sarah of the Desert", "Amma Sarah", "Amma Theodora",
    "Mary of Egypt", "Zosimas",
    "Ephrem the Syrian", "Ephraem Syrus", "Mar Afrem", "Mar Ephrem",
    "Isaac of Nineveh", "Isaac the Syrian", "Mar Isaac", "Isaac of Syria",
    "Jacob of Serugh", "Jacob of Sarug", "Mar Yaqub",
    "Philoxenus of Mabbug", "Severus of Antioch", "Bar Hebraeus", "Gregory Bar Hebraeus",
    "Athanasius of Alexandria", "Athanasius the Apostolic", "Anba Athanasius",
    "Cyril of Alexandria", "Cyril the Pillar of Faith", "Anba Kyrillos",
    "Dioscorus of Alexandria", "Anba Dioscoros",
    "Timothy Aelurus", "Peter Mongus", "Theophilus of Alexandria",
    "Mark the Evangelist", "Saint Mark", "Mar Markos", "Anba Marcos",
    "Demetrius of Alexandria", "Anba Demiana", "Saint Demiana",
    "Men as", "Saint Mina", "Mar Mina", "Abu Mina", "Menas",
    "Saint George", "Mar Girgis", "Georgios",
    "Saint Mercurius", "Abu Sefein", "Philopater Mercurius",
    "Saint Theodore", "Amir Tadros", "Theodore Stratelates", "Theodore the Anatolian",
    "Saint Barbara", "Saint Catherine", "Catherine of Alexandria",
    "Saint Veronica", "Saint Marina", "Marina the Monk",
    "Saint Apanoub", "Anba Abanoub", "Saint Abanoub",
    "Saint Rebecca", "St. Refqa", "Saint Sidhom Bishay",
    "Saint Kyrellos VI", "Pope Kyrillos VI", "Anba Kyrillos VI",
    "Pope Shenouda III", "Anba Shenouda III",
    "Saint Verena", "Saint Maurice", "Theban Legion",
    "Saint Psote", "Saint Claudius", "Anba Claudius",
    "Saint Isaac of Tiphre", "Saint Justus", "Saint Apollo and Epip",
    "Forty-Nine Martyrs of Scetis", "Martyrs of Nabraweh", "Martyrs of Akhmim",
    "Martyrs of Esna", "Diocletianic persecution", "Era of the Martyrs", "Anno Martyrum",
]

MONASTERIES = [
    "Wadi Natrun", "Wadi el-Natrun", "Wadi al-Natrun", "Scetis", "Skete", "Nitria", "Kellia",
    "Monastery of Saint Macarius", "Dayr Anba Maqar", "Deir Abu Magar", "Baramus Monastery",
    "Monastery of the Romans", "Dayr al-Baramus", "Deir el-Baramus",
    "Monastery of Saint Bishoy", "Dayr Anba Bishoy", "Deir Anba Bishoi",
    "Monastery of the Syrians", "Dayr al-Suryan", "Deir el-Surian", "Dayr as-Suryan",
    "White Monastery", "Dayr Anba Shenouda", "Monastery of Shenoute", "Sohag White Monastery",
    "Red Monastery", "Dayr Anba Bishay", "Dayr Anba Bishoi Sohag", "Athribis",
    "Monastery of Saint Anthony", "Dayr Anba Antonios", "Deir Anba Antoni", "Eastern Desert Anthony",
    "Monastery of Saint Paul", "Dayr Anba Bula", "Deir Anba Paula", "Eastern Desert Paul",
    "Monastery of Saint Samuel", "Dayr Anba Samuel", "Kalamun", "Qalamun",
    "Monastery of the Archangel Michael", "Dayr al-Malak", "Naqada",
    "Monastery of Saint Pachomius", "Tabennese", "Pbow", "Phbow", "Faw Qibli",
    "Bawit", "Monastery of Apa Apollo", "Dayr Bawit",
    "Saqqara Monastery", "Jeremiah Monastery", "Dayr Apa Jeremiah",
    "Monastery of Saint Catherine", "Saint Catherine Sinai", "Saint Catherine's Monastery",
    "Mount Sinai", "Jebel Musa",
    "Abu Mina", "Abu Mena", "Menas pilgrimage", "Maryut", "Lake Mareotis",
    "Monastery of Saint Menas", "Dayr Mari Mina",
    "Monastery of the Virgin Mary", "Muharraq Monastery", "Dayr al-Muharraq", "Al-Qusiya",
    "Monastery of Saint George", "Dayr Mar Girgis",
    "Monastery of the Martyrs", "Esna Monastery", "Dayr al-Shuhada",
    "Abydos Monastery", "Monastery of Apa Moses",
    "Asyut monasteries", "Durunka", "Meir", "Al-Minya monasteries",
    "Gabal al-Tayr", "Virgin Mary Gabal al-Tayr",
    "Akhmim", "Sohag", "Qena", "Luxor monasteries", "Armant", "Esna", "Edfu", "Aswan",
    "Fayyum monasteries", "Narmouthis", "Tebtynis", "Deir el-Azab", "Azab Fayyum",
    "Old Cairo monasteries", "Babylon Fortress churches", "Hanging Church", "Al-Muallaqa",
    "Church of Saints Sergius and Bacchus", "Abu Serga", "Saint Barbara Old Cairo",
    "Convent of Saint George", "Dayr Mari Girgis Cairo",
    "Abu Seifein Church", "Saint Mercurius Church",
    "Monastery of Saint Simon", "Mokattam Monastery", "Cave Church Mokattam",
    "Wadi el-Rayan", "Rayan monasteries",
    "Monastery of Anba Abraam", "Fayyum Anba Abraam",
    "Dayr Anba Bakhum", "Pachomius Upper Egypt",
    "Dayr al-Malak Mikhail", "Naqada Michael",
    "Dayr Mari Mina Mariut", "Maryut desert",
]

BOOKS_TEXTS = [
    "Apophthegmata Patrum", "Sayings of the Desert Fathers", "Paradise of the Fathers",
    "Bustan al-Ruhban", "Bustan ar-Ruhban", "Garden of the Monks",
    "Lausiac History", "Historia Lausiaca", "Historia Monachorum",
    "Life of Anthony", "Vita Antonii", "Life of Pachomius", "Life of Shenoute",
    "Asceticon", "Asketikon", "Philokalia", "Book of Hours", "Agpeya", "Horologion",
    "Euchologion", "Liturgy of Saint Basil", "Liturgy of Saint Gregory", "Liturgy of Saint Cyril",
    "Divine Liturgy", "Coptic Liturgy", "Anaphora",
    "Synaxarium", "Synaxar", "Difnar", "Antiphonarium", "Difnar Coptic",
    "Katameros", "Lectionary", "Psalmody", "Tasbeha", "Midnight Praise",
    "Theotokia", "Book of Pascha", "Paschal lectionary",
    "Didascalia", "Apostolic Constitutions", "Canons of the Apostles", "Nicene Canons",
    "Coptic Bible", "Sahidic Bible", "Bohairic Bible", "Fayyumic", "Akhmimic", "Lycopolitan",
    "Gospel of Thomas", "Gospel of Philip", "Apocryphon of John", "Pistis Sophia",
    "Nag Hammadi", "Nag Hammadi Library", "Codex Tchacos", "Gospel of Judas",
    "Shepherd of Hermas", "Didache", "Epistle of Barnabas", "1 Clement", "2 Clement",
    "Martyrdom of Polycarp", "Acts of the Martyrs", "Coptic martyrdoms",
    "Homilies of Shenoute", "Canons of Shenoute", "White Monastery library",
    "Isaac of Nineveh Ascetical Homilies", "Ephrem hymns", "Madrashe",
    "Paradise of Eden", "Book of the Holy Hierotheos",
    "History of the Patriarchs", "Sawirus ibn al-Muqaffa", "Severus of Al-Ashmunein",
    "Chronicle of John of Nikiu", "Coptic Encyclopedia",
]

LANG_TERMS = [
    "Coptic", "Sahidic", "Bohairic", "Fayyumic", "Akhmimic", "Mesokemic", "Lycopolitan",
    "Christian Arabic", "Garshuni", "Karshuni", "Syriac", "Estrangela", "Serto", "East Syriac",
    "Ge'ez", "Ethiopic", "Armenian", "Georgian", "Greek Christian", "Nubian Christian",
    "Old Nubian", "Christian Palestine Aramaic",
]

PLACES_EGYPT = [
    "Alexandria", "Rakoti", "Egypt", "Aegyptus", "Misr", "Cairo", "Old Cairo", "Fustat",
    "Babylon Egypt", "Memphis", "Thebes", "Luxor", "Aswan", "Philae", "Nubia",
    "Delta", "Upper Egypt", "Lower Egypt", "Middle Egypt", "Thebaid", "Eastern Desert",
    "Western Desert", "Mareotis", "Maryut", "Fayyum", "Oxyrhynchus", "Hermopolis",
    "Antinoopolis", "Panopolis", "Akhmim", "Abydos", "Dendera", "Coptos", "Qift",
    "Nag Hammadi", "Chenoboskion", "Dishna", "Qena", "Sohag", "Assiut", "Asyut",
    "Minya", "Beni Suef", "Helwan", "Maadi", "Heliopolis", "Shubra", "Tanta", "Damanhur",
    "Port Said", "Ismailia", "Suez", "Sinai", "South Sinai", "North Sinai",
]

GENERAL_CHRISTIAN = [
    "Christian manuscript", "Christian manuscripts", "Oriental Christian", "Eastern Christian",
    "Coptic manuscript", "Coptic manuscripts", "Syriac manuscript", "Ethiopic manuscript",
    "Armenian manuscript", "Garshuni manuscript", "Christian Arabic manuscript",
    "patristic manuscript", "hagiography", "martyrology", "liturgical manuscript",
    "biblical manuscript", "gospel book", "psalter", "homiliary", "passional",
    "monastery library", "church manuscript", "desert monasticism", "cenobitic", "anchorite",
    "laura", "skete monasticism", "Egyptian Christianity", "Church of Alexandria",
    "Coptic Orthodox", "Coptic Catholic", "Melkite", "Greek Orthodox Alexandria",
    "See of Saint Mark", "Patriarchate of Alexandria", "Era of Martyrs", "Diocletian",
]

EN_LIB_TERMS = [
    "British Library", "Bodleian", "Cambridge University Library", "John Rylands",
    "Mingana Collection", "Cadbury Research Library", "Houghton Library", "Beinecke",
    "Morgan Library", "Princeton Garrett", "Library of Congress", "Folger", "Huntington Library",
    "Newberry Library", "Walters Art Museum", "Freer Gallery", "Dumbarton Oaks",
    "Catholic University ICOR", "Union Theological Seminary", "Yale", "Harvard",
    "University of Chicago", "UCLA", "Columbia Rare Book", "NYPL", "Free Library Philadelphia",
    "University of Pennsylvania", "Duke Rubenstein", "Emory Pitts", "SMU Bridwell",
    "Hill Museum Manuscript Library", "HMML", "vHMML",
    "Library and Archives Canada", "Thomas Fisher Rare Book", "McGill Rare Books",
    "National Library of Australia", "State Library of New South Wales", "University of Melbourne",
    "Alexander Turnbull Library", "National Library of New Zealand",
]


def build_keywords() -> list[str]:
    bag: list[str] = []
    bag.extend(GENERAL_CHRISTIAN)
    bag.extend(LANG_TERMS)
    bag.extend(PLACES_EGYPT)
    bag.extend(BIBLE_OT)
    bag.extend(BIBLE_NT)
    bag.extend(BIBLE_AR)
    bag.extend(BOOKS_TEXTS)
    bag.extend(DESERT_FATHERS)
    bag.extend(MONASTERIES)
    bag.extend(EN_LIB_TERMS)

    # Combinatorial: prefix + name + suffix (bounded)
    cores = DESERT_FATHERS + MONASTERIES[:80] + BIBLE_NT[:20] + [
        "Coptic", "Syriac", "Christian Arabic", "Wadi Natrun", "Scetis", "Shenoute",
        "Anthony", "Macarius", "Pachomius", "Bishoy", "Saint Mark", "Abu Mina",
    ]
    for pref, core, suf in product(PREFIXES[:8], cores, SUFFIXES[:8]):
        bag.append(f"{pref}{core}{suf}".strip())
    for name in DESERT_FATHERS + MONASTERIES:
        bag.extend(orth(name))
    for b in BIBLE_OT + BIBLE_NT:
        for lang in ("Coptic", "Sahidic", "Bohairic", "Syriac", "Christian Arabic", "Ethiopic"):
            bag.append(f"{b} {lang}")
            bag.append(f"{lang} {b}")
        bag.append(f"{b} manuscript")
        bag.append(f"{b} codex")

    # Arabic cores
    bag.extend([
        "قبطي", "سرياني", "مخطوط قبطي", "مخطوط سرياني", "مسيحي عربي", "جرشوني",
        "وادي النطرون", "الأسقيط", "النتريا", "القلالي", "دير السريان", "الأنبا مقار",
        "الأنبا أنطونيوس", "الأنبا بولا", "الأنبا بيشوي", "الأنبا شنودة", "الأنبا موسى الأسود",
        "مارمينا", "مارجرجس", "أبو سيفين", "العذراء المحرق", "دير المحرق", "جبل الطير",
        "بستان الرهبان", "أقوال الآباء", "الأجبية", "القطمارس", "الإبصلمودية", "السنكسار",
        "الدفنار", "قداس باسيليوس", "قداس غريغوريوس", "قداس كيرلس", "تاريخ البطاركة",
        "الشهداء", "عصر الشهداء", "الكنيسة القبطية", "الإسكندرية", "علامة القديس مرقس",
        "نجع حمادي", "الدير الأبيض", "الدير الأحمر", "أبو مينا", "سيناء", "سانت كاترين",
    ])

    # Search operators / catalogue language
    bag.extend([
        "Or.", "Orient.", "MS Coptic", "MS Syriac", "MS Ethiopic", "MS Armenian",
        "Add MS", "Harley MS", "Cotton MS", "Oriental Manuscript", "Christian Orient",
        "Near Eastern manuscript", "Biblical manuscript Greek", "Septuagint manuscript",
        "Vulgate manuscript", "Book of Hours manuscript", "Illuminated gospel",
    ])

    return uniq(bag)


# ---------------------------------------------------------------------------
# Libraries — 5 countries: USA, UK, Canada, Australia, New Zealand
# Ranked by Eastern Christian strength then Western Christian volume
# ---------------------------------------------------------------------------

LIBS: list[dict] = [
    # UK
    dict(rank=0, id="uk-bl", country="United Kingdom", region="England", city="London",
         name_en="British Library", name_ar="المكتبة البريطانية", type="national_library",
         eastern_score=1000, western_est=100000, eastern="yes", western="yes",
         eastern_note="Syriac ~1075 MSS (many from Dayr al-Suryan); Coptic ~1600 MSS (Sahidic/Bohairic, papyri ~1/3); major Christian Orient + Western.",
         western_note="One of the world's largest Western medieval MSS holdings.",
         digital="Digitised Manuscripts / IIIF (partial Christian Orient via HMD)",
         url="https://www.bl.uk/collection-guides/coptic-collections",
         url2="https://www.bl.uk/collection-guides/syriac-collections",
         confidence="confirmed", sources="BL collection guides; Wikipedia BL Syriac/Coptic", keep="yes"),
    dict(rank=0, id="uk-bodleian", country="United Kingdom", region="England", city="Oxford",
         name_en="Bodleian Library, University of Oxford", name_ar="مكتبة بودليان أكسفورد", type="university_library",
         eastern_score=820, western_est=20000, eastern="yes", western="yes",
         eastern_note="Historic Syriac (~205+ already by 1864 catalogues) + Coptic/Christian Arabic/Ethiopic Oriental holdings.",
         western_note="World-class Western MSS (Laud, Digby, Canonici, etc.).",
         digital="Digital Bodleian",
         url="https://www.bodleian.ox.ac.uk/", url2="",
         confidence="confirmed", sources="syri.ac Bodleian notes; Bodleian Oriental collections", keep="yes"),
    dict(rank=0, id="uk-cambridge-ul", country="United Kingdom", region="England", city="Cambridge",
         name_en="Cambridge University Library", name_ar="مكتبة جامعة كامبريدج", type="university_library",
         eastern_score=780, western_est=15000, eastern="yes", western="yes",
         eastern_note="Major Syriac/Christian Oriental among UK university libraries; Taylor-Schechter adjacent Genizah context.",
         western_note="Large Western medieval fonds.",
         digital="Cambridge Digital Library",
         url="https://www.lib.cam.ac.uk/", url2="",
         confidence="confirmed", sources="syri.ac major collections list", keep="yes"),
    dict(rank=0, id="uk-rylands", country="United Kingdom", region="England", city="Manchester",
         name_en="John Rylands Research Institute and Library (University of Manchester)", name_ar="مكتبة جون رايلاندز مانشستر", type="university_library",
         eastern_score=760, western_est=8000, eastern="yes", western="yes",
         eastern_note="Important Syriac (Rendel Harris provenance links) + Coptic/Oriental Christian; Greek NT papyri fame.",
         western_note="Strong Western illuminated MSS.",
         digital="Manchester Digital Collections",
         url="https://www.library.manchester.ac.uk/rylands/", url2="",
         confidence="confirmed", sources="syri.ac; Rylands collections", keep="yes"),
    dict(rank=0, id="uk-mingana", country="United Kingdom", region="England", city="Birmingham",
         name_en="Cadbury Research Library – Mingana Collection (University of Birmingham)", name_ar="مجموعة منجانا — برمنجهام", type="university_special_collection",
         eastern_score=900, western_est=500, eastern="yes", western="partial",
         eastern_note="Mingana: Syriac ~660 Christian + Christian Arabic ~270 among ~930 Christian; total collection ~3000. Free digital subset ~30 Christian on ePapers.",
         western_note="Western not the core strength.",
         digital="ePapers Birmingham (subset); catalogues OCR in curosr/mingana/",
         url="https://www.birmingham.ac.uk/facilities/cadbury/mingana", url2="",
         confidence="confirmed", sources="curosr/mingana catalogs; Cadbury", keep="yes"),
    dict(rank=0, id="uk-soas", country="United Kingdom", region="England", city="London",
         name_en="SOAS Library, University of London", name_ar="مكتبة سواس لندن", type="university_library",
         eastern_score=520, western_est=1000, eastern="yes", western="partial",
         eastern_note="Oriental MSS including Christian Near Eastern languages; teaching/research strength.",
         western_note="",
         digital="SOAS Digital Collections (partial)",
         url="https://www.soas.ac.uk/library/", url2="",
         confidence="strong", sources="SOAS special collections", keep="yes"),
    dict(rank=0, id="uk-nls", country="United Kingdom", region="Scotland", city="Edinburgh",
         name_en="National Library of Scotland", name_ar="مكتبة اسكتلندا الوطنية", type="national_library",
         eastern_score=280, western_est=5000, eastern="partial", western="yes",
         eastern_note="Oriental holdings exist; Eastern Christian subset to verify item-level.",
         western_note="Strong Scottish/Western MSS.",
         digital="NLS Digital",
         url="https://www.nls.uk/", url2="",
         confidence="investigate", sources="NLS special collections; HSP-equivalent catalogues", keep="investigate"),
    dict(rank=0, id="uk-nlw", country="United Kingdom", region="Wales", city="Aberystwyth",
         name_en="National Library of Wales", name_ar="مكتبة ويلز الوطنية", type="national_library",
         eastern_score=200, western_est=4000, eastern="investigate", western="yes",
         eastern_note="Eastern Christian not a primary strength; Western Christian MSS present.",
         western_note="Welsh/Latin medieval MSS.",
         digital="NLW Digidol",
         url="https://www.library.wales/", url2="",
         confidence="investigate", sources="NLW manuscripts", keep="investigate"),
    dict(rank=0, id="uk-tcd", country="United Kingdom", region="Ireland (associated/English-speaking)", city="Dublin",
         name_en="Trinity College Dublin Library (Book of Kells / MSS)", name_ar="مكتبة ترينيتي كوليدج دبلن", type="university_library",
         eastern_score=250, western_est=6000, eastern="partial", western="yes",
         eastern_note="Some Oriental; world-famous Western Christian (Book of Kells, Book of Durrow).",
         western_note="Insular gospel books — top-tier Western Christian.",
         digital="Digital Collections TCD",
         url="https://www.tcd.ie/library/", url2="",
         confidence="confirmed", sources="TCD Library manuscripts", keep="yes"),
    dict(rank=0, id="uk-lambeth", country="United Kingdom", region="England", city="London",
         name_en="Lambeth Palace Library", name_ar="مكتبة قصر لامبث", type="church_library",
         eastern_score=300, western_est=5000, eastern="partial", western="yes",
         eastern_note="Archbishops' library; some Oriental/Greek Christian; Western theological strength.",
         western_note="Major Church of England historical MSS.",
         digital="Lambeth Palace Library Digitized",
         url="https://www.lambethpalacelibrary.org/", url2="",
         confidence="strong", sources="Lambeth Palace Library", keep="yes"),
    dict(rank=0, id="uk-chester-beatty", country="United Kingdom", region="Ireland (associated)", city="Dublin",
         name_en="Chester Beatty Library", name_ar="مكتبة تشيستر بيتي", type="museum_library",
         eastern_score=700, western_est=2000, eastern="yes", western="yes",
         eastern_note="Biblical papyri (CB papyri), Coptic, Syriac, Armenian, Ethiopic Christian MSS among world treasures.",
         western_note="Western biblical and illuminated.",
         digital="Chester Beatty Digital Collections",
         url="https://chesterbeatty.ie/", url2="",
         confidence="confirmed", sources="Chester Beatty collections guides", keep="yes"),
    # USA — national / top Eastern
    dict(rank=0, id="us-harvard-houghton", country="United States", region="Massachusetts", city="Cambridge",
         name_en="Houghton Library, Harvard University (Syriac / Christian Orient)", name_ar="مكتبة هوتون — هارفارد", type="university_library",
         eastern_score=880, western_est=10000, eastern="yes", western="yes",
         eastern_note="Most important Syriac collection in North America (Rendel Harris bulk). Online catalogue Houghton MSS Syriac.",
         western_note="Huge Western rare books/MSS.",
         digital="HOLLIS / Houghton digital",
         url="https://library.harvard.edu/libraries/houghton", url2="https://www.syri.ac/collection/harvard-university-library",
         confidence="confirmed", sources="syri.ac Harvard; Coakley Houghton Syriac catalogue", keep="yes"),
    dict(rank=0, id="us-morgan", country="United States", region="New York", city="New York",
         name_en="Morgan Library & Museum", name_ar="مكتبة ومتحف مورجان", type="museum_library",
         eastern_score=720, western_est=5000, eastern="yes", western="yes",
         eastern_note="Syriac gospel books (e.g. M.783/M.784 6th–7th c.); Coptic/Oriental Christian items; Western illuminated masterpieces.",
         western_note="Top illuminated Western Christian MSS.",
         digital="Corsair / Digitized MSS",
         url="https://www.themorgan.org/", url2="",
         confidence="confirmed", sources="Morgan Corsair; syri.ac", keep="yes"),
    dict(rank=0, id="us-princeton", country="United States", region="New Jersey", city="Princeton",
         name_en="Princeton University Library (Garrett Syriac / Scheide / Islamic MSS)", name_ar="مكتبة جامعة برينستون", type="university_library",
         eastern_score=700, western_est=8000, eastern="yes", western="yes",
         eastern_note="Garrett Syriac (incl. 5th-c. Theodore of Mopsuestia on Psalms); Christian Oriental + Scheide biblical.",
         western_note="Scheide Collection Western biblical.",
         digital="Princeton Digital Library of Islamic Manuscripts / Syriac digitisations",
         url="https://library.princeton.edu/", url2="https://libguides.princeton.edu/syriac/manuscripts",
         confidence="confirmed", sources="Princeton Syriac guide; syri.ac", keep="yes"),
    dict(rank=0, id="us-yale-beinecke", country="United States", region="Connecticut", city="New Haven",
         name_en="Beinecke Rare Book & Manuscript Library, Yale", name_ar="مكتبة بينيكي — ييل", type="university_library",
         eastern_score=650, western_est=10000, eastern="yes", western="yes",
         eastern_note="Ethiopic (EMIP links) + Oriental/Christian MSS; Western strength enormous.",
         western_note="Major Western literary/religious MSS.",
         digital="Beinecke Digital Collections",
         url="https://beinecke.library.yale.edu/", url2="",
         confidence="confirmed", sources="HMML EMIP Beinecke; Beinecke catalogues", keep="yes"),
    dict(rank=0, id="us-cua-icor", country="United States", region="District of Columbia", city="Washington",
         name_en="Catholic University of America – Semitics/ICOR Library", name_ar="الجامعة الكاثوليكية ICOR — واشنطن", type="university_library",
         eastern_score=680, western_est=3000, eastern="yes", western="yes",
         eastern_note="Semitics/ICOR: Syriac, Coptic, Christian Near Eastern research library + MSS (EMIP).",
         western_note="Catholic theological MSS.",
         digital="partial / EMIP",
         url="https://libraries.catholic.edu/", url2="",
         confidence="confirmed", sources="HMML EMIP CUA; CUA Libraries", keep="yes"),
    dict(rank=0, id="us-loc", country="United States", region="District of Columbia", city="Washington",
         name_en="Library of Congress (African & Middle Eastern / Rare Books)", name_ar="مكتبة الكونجرس", type="national_library",
         eastern_score=740, western_est=50000, eastern="yes", western="yes",
         eastern_note="Large Near Eastern / African / Hebraic + Christian Oriental presence; Rare Book biblical/Western Christian.",
         western_note="National-scale Western MSS/rare books.",
         digital="LOC Digitized Manuscripts",
         url="https://www.loc.gov/rr/amed/", url2="https://www.loc.gov/rr/rarebook/",
         confidence="confirmed", sources="LOC AMED / Rare Book divisions", keep="yes"),
    dict(rank=0, id="us-freer-sackler", country="United States", region="District of Columbia", city="Washington",
         name_en="National Museum of Asian Art (Freer/Sackler) – biblical & Near Eastern MSS", name_ar="متحف فريير/ساكلر", type="museum",
         eastern_score=600, western_est=500, eastern="yes", western="partial",
         eastern_note="Freer biblical manuscripts (incl. Coptic/Greek Christian treasures historically associated).",
         western_note="",
         digital="Smithsonian Open Access (partial)",
         url="https://asia.si.edu/", url2="",
         confidence="strong", sources="Freer biblical MSS literature", keep="yes"),
    dict(rank=0, id="us-dumbarton", country="United States", region="District of Columbia", city="Washington",
         name_en="Dumbarton Oaks Research Library", name_ar="دمبارتون أوكس", type="research_library",
         eastern_score=580, western_est=2000, eastern="yes", western="yes",
         eastern_note="Byzantine/Eastern Christian research; MSS and rare books for Orthodox East.",
         western_note="Byzantine Western interface.",
         digital="Dumbarton Oaks online",
         url="https://www.doaks.org/", url2="",
         confidence="confirmed", sources="Dumbarton Oaks", keep="yes"),
    dict(rank=0, id="us-columbia", country="United States", region="New York", city="New York",
         name_en="Columbia University Rare Book & Manuscript Library / Burke Library (UTS)", name_ar="كولومبيا / بيرك UTS", type="university_library",
         eastern_score=620, western_est=8000, eastern="yes", western="yes",
         eastern_note="MSS of the Muslim World partners include Coptic/Syriac examples; Burke theological Eastern Christian.",
         western_note="Strong Western theological.",
         digital="Columbia Digital / Internet Archive partners",
         url="https://library.columbia.edu/libraries/rbml.html", url2="",
         confidence="confirmed", sources="Penn/Columbia MMW; HMML Burke", keep="yes"),
    dict(rank=0, id="us-upenn", country="United States", region="Pennsylvania", city="Philadelphia",
         name_en="University of Pennsylvania Libraries / Free Library of Philadelphia (MMW)", name_ar="جامعة بنسلفانيا / المكتبة الحرة", type="university_city_library",
         eastern_score=610, western_est=5000, eastern="yes", western="yes",
         eastern_note="Manuscripts of the Muslim World: Arabic/Persian + Coptic, Syriac examples.",
         western_note="Western rare books.",
         digital="OPenn / MMW",
         url="https://www.library.upenn.edu/", url2="https://guides.library.upenn.edu/c.php?g=846539&p=6052173",
         confidence="confirmed", sources="Penn MMW guide", keep="yes"),
    dict(rank=0, id="us-chicago", country="United States", region="Illinois", city="Chicago",
         name_en="University of Chicago Library / Oriental Institute", name_ar="جامعة شيكاغو / المعهد الشرقي", type="university_museum_library",
         eastern_score=640, western_est=6000, eastern="yes", western="yes",
         eastern_note="Oriental Institute + Regenstein Near Eastern MSS; Christian Oriental research depth.",
         western_note="Strong Western MSS.",
         digital="Goodspeed / Digital collections",
         url="https://www.lib.uchicago.edu/", url2="https://oi.uchicago.edu/",
         confidence="confirmed", sources="UChicago special collections", keep="yes"),
    dict(rank=0, id="us-hmml", country="United States", region="Minnesota", city="Collegeville",
         name_en="Hill Museum & Manuscript Library (HMML / vHMML)", name_ar="مكتبة هيل للمخطوطات", type="digitization_archive",
         eastern_score=850, western_est=20000, eastern="yes", western="yes",
         eastern_note="World hub digitising Eastern Christian repositories (not all owned locally); EMIP Ethiopic; microfilm/digital surrogates.",
         western_note="Western monastic microfilms too.",
         digital="vHMML Reading Room",
         url="https://hmml.org/", url2="https://www.vhmml.org/",
         confidence="confirmed", sources="HMML Eastern Christian repository list", keep="yes"),
    dict(rank=0, id="us-duke", country="United States", region="North Carolina", city="Durham",
         name_en="David M. Rubenstein Rare Book & Manuscript Library, Duke", name_ar="روبنشتاين — ديوك", type="university_library",
         eastern_score=480, western_est=5000, eastern="yes", western="yes",
         eastern_note="HMML COLL partner; biblical/papyri/Christian rare materials.",
         western_note="Western rare books.",
         digital="Duke Digital Collections",
         url="https://library.duke.edu/rubenstein", url2="",
         confidence="confirmed", sources="HMML list", keep="yes"),
    dict(rank=0, id="us-nypl", country="United States", region="New York", city="New York",
         name_en="New York Public Library – Manuscripts & Archives / Oriental", name_ar="مكتبة نيويورك العامة", type="public_research_library",
         eastern_score=500, western_est=8000, eastern="yes", western="yes",
         eastern_note="EMIP Ethiopic + Oriental; Spencer Collection Western illuminated.",
         western_note="Spencer / Rare Books Western Christian art.",
         digital="NYPL Digital Collections",
         url="https://www.nypl.org/", url2="",
         confidence="confirmed", sources="HMML EMIP NYPL", keep="yes"),
    dict(rank=0, id="us-walters", country="United States", region="Maryland", city="Baltimore",
         name_en="Walters Art Museum", name_ar="متحف والترز", type="museum",
         eastern_score=560, western_est=3000, eastern="yes", western="yes",
         eastern_note="Armenian, Ethiopic, Islamic + Christian Oriental illuminated MSS; open digital MS program.",
         western_note="Famous Western illuminated MSS (W. series).",
         digital="The Digital Walters",
         url="https://thedigitalwalters.org/", url2="https://www.thewalters.org/",
         confidence="confirmed", sources="Digital Walters", keep="yes"),
    dict(rank=0, id="us-huntington", country="United States", region="California", city="San Marino",
         name_en="Huntington Library", name_ar="مكتبة هنتنغتون", type="research_library",
         eastern_score=400, western_est=10000, eastern="partial", western="yes",
         eastern_note="Some Near Eastern; primarily Western British/American historic MSS.",
         western_note="Top Western MSS (Ellesmere Chaucer etc.) + religious.",
         digital="Huntington Digital Library",
         url="https://www.huntington.org/library", url2="",
         confidence="strong", sources="Huntington Library", keep="yes"),
    dict(rank=0, id="us-getty", country="United States", region="California", city="Los Angeles",
         name_en="Getty Museum / Getty Research Institute", name_ar="جيتي", type="museum_research",
         eastern_score=350, western_est=4000, eastern="partial", western="yes",
         eastern_note="Illuminated MSS incl. Eastern Christian occasional; Western strength.",
         western_note="Major illuminated Christian MSS.",
         digital="Getty Open Content",
         url="https://www.getty.edu/", url2="",
         confidence="strong", sources="Getty manuscripts", keep="yes"),
    dict(rank=0, id="us-ucla", country="United States", region="California", city="Los Angeles",
         name_en="UCLA Library Special Collections", name_ar="مكتبة UCLA", type="university_library",
         eastern_score=420, western_est=5000, eastern="partial", western="yes",
         eastern_note="Near Eastern / Armenian diaspora strengths; Christian Oriental investigate item-level.",
         western_note="Western special collections.",
         digital="UCLA Digital Library",
         url="https://www.library.ucla.edu/special-collections", url2="",
         confidence="investigate", sources="UCLA SCRC", keep="investigate"),
    dict(rank=0, id="us-michigan", country="United States", region="Michigan", city="Ann Arbor",
         name_en="University of Michigan Library (Papyrology / Special Collections)", name_ar="جامعة ميشيغان", type="university_library",
         eastern_score=660, western_est=5000, eastern="yes", western="yes",
         eastern_note="World-class papyri incl. Coptic Christian; Islamic MSS studies hub.",
         western_note="Western rare books.",
         digital="APIS / Digital collections",
         url="https://www.lib.umich.edu/", url2="",
         confidence="confirmed", sources="UMich papyrology; Islamic MSS guide", keep="yes"),
    dict(rank=0, id="us-berkeley", country="United States", region="California", city="Berkeley",
         name_en="UC Berkeley Bancroft / C.V. Starr East Asian / Near Eastern", name_ar="جامعة كاليفورنيا بيركلي", type="university_library",
         eastern_score=450, western_est=4000, eastern="partial", western="yes",
         eastern_note="Near Eastern materials; Christian Oriental subset verify.",
         western_note="Bancroft Western MSS.",
         digital="Calisphere / Digital collections",
         url="https://www.lib.berkeley.edu/", url2="",
         confidence="investigate", sources="Berkeley special collections", keep="investigate"),
    dict(rank=0, id="us-texas-austin", country="United States", region="Texas", city="Austin",
         name_en="Harry Ransom Center, University of Texas at Austin", name_ar="مركز رانسم — تكساس", type="university_library",
         eastern_score=380, western_est=6000, eastern="partial", western="yes",
         eastern_note="Some biblical/Oriental; Western literary/religious.",
         western_note="Large Western MSS/rare books.",
         digital="HRC Digital Collections",
         url="https://www.hrc.utexas.edu/", url2="",
         confidence="investigate", sources="HRC", keep="investigate"),
    dict(rank=0, id="us-bridwell", country="United States", region="Texas", city="Dallas",
         name_en="Bridwell Library, SMU", name_ar="بريدويل — ساوثرن ميثوديست", type="seminary_library",
         eastern_score=360, western_est=3000, eastern="partial", western="yes",
         eastern_note="Bible/special collections; Eastern Christian items possible.",
         western_note="Strong Protestant/Western Christian rare books.",
         digital="Bridwell digital",
         url="https://www.smu.edu/bridwell", url2="",
         confidence="investigate", sources="Bridwell special collections", keep="investigate"),
    dict(rank=0, id="us-emory", country="United States", region="Georgia", city="Atlanta",
         name_en="Pitts Theology Library, Emory University", name_ar="بيتس لاهوت — إيموري", type="seminary_library",
         eastern_score=400, western_est=4000, eastern="partial", western="yes",
         eastern_note="Theology special collections; Reformation + some Oriental Christian.",
         western_note="Western theological MSS/rare.",
         digital="Emory Digital Collections",
         url="https://pitts.emory.edu/", url2="",
         confidence="strong", sources="Pitts Theology", keep="yes"),
    dict(rank=0, id="us-haverford", country="United States", region="Pennsylvania", city="Haverford",
         name_en="Haverford College Quaker & Special Collections", name_ar="هافرفورد", type="college_library",
         eastern_score=340, western_est=1500, eastern="yes", western="yes",
         eastern_note="EMIP Ethiopic MSS listed by HMML.",
         western_note="Quaker/Western.",
         digital="TriCollege digital",
         url="https://www.haverford.edu/library/special-collections", url2="",
         confidence="confirmed", sources="HMML EMIP Haverford", keep="yes"),
    dict(rank=0, id="us-oregon", country="United States", region="Oregon", city="Eugene",
         name_en="University of Oregon Special Collections (EMIP Ethiopic hub region)", name_ar="جامعة أوريغون", type="university_library",
         eastern_score=430, western_est=2000, eastern="yes", western="partial",
         eastern_note="EMIP Ethiopic manuscript densification in Oregon private+institutional network.",
         western_note="",
         digital="UO digital / EMIP",
         url="https://library.uoregon.edu/special-collections", url2="",
         confidence="confirmed", sources="HMML EMIP Oregon cluster", keep="yes"),
    dict(rank=0, id="us-acu", country="United States", region="Texas", city="Abilene",
         name_en="Abilene Christian University Special Collections", name_ar="جامعة أبيلين المسيحية", type="university_library",
         eastern_score=320, western_est=1500, eastern="yes", western="yes",
         eastern_note="EMIP Ethiopic MSS.",
         western_note="Restoration Movement Christian rare books.",
         digital="ACU digital",
         url="https://blogs.acu.edu/specialcollections/", url2="",
         confidence="confirmed", sources="HMML EMIP ACU", keep="yes"),
    dict(rank=0, id="us-luther-sem", country="United States", region="Minnesota", city="Saint Paul",
         name_en="Luther Seminary Library", name_ar="معهد لوثر — سانت بول", type="seminary_library",
         eastern_score=300, western_est=2000, eastern="partial", western="yes",
         eastern_note="HMML LSEM partner.",
         western_note="Lutheran/Western theological.",
         digital="partial",
         url="https://www.luthersem.edu/library/", url2="",
         confidence="strong", sources="HMML", keep="yes"),
    dict(rank=0, id="us-newberry", country="United States", region="Illinois", city="Chicago",
         name_en="Newberry Library", name_ar="مكتبة نيوبري", type="research_library",
         eastern_score=330, western_est=5000, eastern="partial", western="yes",
         eastern_note="Some Oriental; Renaissance/Western Christian strength.",
         western_note="Major independent research library Western MSS.",
         digital="Newberry Digital Collections",
         url="https://www.newberry.org/", url2="",
         confidence="strong", sources="Newberry", keep="yes"),
    dict(rank=0, id="us-folger", country="United States", region="District of Columbia", city="Washington",
         name_en="Folger Shakespeare Library", name_ar="مكتبة فولجر", type="research_library",
         eastern_score=150, western_est=8000, eastern="no", western="yes",
         eastern_note="Not Eastern Christian focus.",
         western_note="Early modern Christian print/MSS context; Shakespeare-era religion.",
         digital="Folger Digital",
         url="https://www.folger.edu/", url2="",
         confidence="confirmed", sources="Folger", keep="yes"),
    dict(rank=0, id="us-virginia", country="United States", region="Virginia", city="Charlottesville",
         name_en="Albert and Shirley Small Special Collections, UVA", name_ar="جامعة فيرجينيا", type="university_library",
         eastern_score=310, western_est=3000, eastern="partial", western="yes",
         eastern_note="HMML SEP UVA partner.",
         western_note="Western/American religious.",
         digital="UVA digital",
         url="https://small.library.virginia.edu/", url2="",
         confidence="confirmed", sources="HMML", keep="yes"),
    dict(rank=0, id="us-howard-div", country="United States", region="District of Columbia", city="Washington",
         name_en="Howard University Divinity Library", name_ar="هوارد لاهوت", type="seminary_library",
         eastern_score=280, western_est=1000, eastern="yes", western="yes",
         eastern_note="EMIP Ethiopic MSS.",
         western_note="African American / Christian theology.",
         digital="partial",
         url="https://library.howard.edu/", url2="",
         confidence="confirmed", sources="HMML EMIP Howard", keep="yes"),
    dict(rank=0, id="us-brandeis", country="United States", region="Massachusetts", city="Waltham",
         name_en="Brandeis University Special Collections", name_ar="براندايس", type="university_library",
         eastern_score=290, western_est=1500, eastern="yes", western="partial",
         eastern_note="EMIP Ethiopic.",
         western_note="",
         digital="partial",
         url="https://www.brandeis.edu/library/archives/", url2="",
         confidence="confirmed", sources="HMML EMIP Brandeis", keep="yes"),
    dict(rank=0, id="us-garrett-evanston", country="United States", region="Illinois", city="Evanston",
         name_en="Garrett-Evangelical Theological Seminary", name_ar="جاريت الإنجيلية", type="seminary_library",
         eastern_score=305, western_est=2000, eastern="yes", western="yes",
         eastern_note="EMIP / SEP EVAN.",
         western_note="Methodist/Western theological.",
         digital="partial",
         url="https://www.garrett.edu/library", url2="",
         confidence="confirmed", sources="HMML", keep="yes"),
    dict(rank=0, id="us-stbonaventure", country="United States", region="New York", city="Saint Bonaventure",
         name_en="Friedsam Memorial Library, St. Bonaventure University", name_ar="سانت بونافنتشر", type="university_library",
         eastern_score=270, western_est=2000, eastern="partial", western="yes",
         eastern_note="HMML COLL/SEP SBU Franciscan.",
         western_note="Franciscan Western Christian.",
         digital="partial",
         url="https://www.sbu.edu/academics/library", url2="",
         confidence="confirmed", sources="HMML", keep="yes"),
    dict(rank=0, id="us-dunham-bible", country="United States", region="Texas", city="Houston",
         name_en="Dunham Bible Museum (Houston Christian University)", name_ar="متحف الكتاب المقدس دنهام", type="museum",
         eastern_score=260, western_est=1500, eastern="partial", western="yes",
         eastern_note="EMIP; Bible museum Christian MSS/print.",
         western_note="Bible history Western.",
         digital="partial",
         url="https://hc.edu/dunham-bible-museum/", url2="",
         confidence="confirmed", sources="HMML EMIP", keep="yes"),
    # Canada
    dict(rank=0, id="ca-fisher", country="Canada", region="Ontario", city="Toronto",
         name_en="Thomas Fisher Rare Book Library, University of Toronto", name_ar="توماس فيشر — تورونتو", type="university_library",
         eastern_score=520, western_est=8000, eastern="partial", western="yes",
         eastern_note="Major Canadian rare books; Oriental/Christian subset verify; strong biblical/Western.",
         western_note="Canada's leading rare book library.",
         digital="Fisher digital exhibits",
         url="https://fisher.library.utoronto.ca/", url2="",
         confidence="strong", sources="Fisher Library", keep="yes"),
    dict(rank=0, id="ca-mcgill", country="Canada", region="Quebec", city="Montreal",
         name_en="McGill University Rare Books & Special Collections", name_ar="ماجيل", type="university_library",
         eastern_score=480, western_est=4000, eastern="partial", western="yes",
         eastern_note="Osler/Islamic studies adjacent; Christian Oriental investigate.",
         western_note="Western rare books.",
         digital="McGill digital",
         url="https://www.mcgill.ca/library/branches/rarebooks", url2="",
         confidence="investigate", sources="McGill RBSC", keep="investigate"),
    dict(rank=0, id="ca-lac", country="Canada", region="Ontario", city="Ottawa",
         name_en="Library and Archives Canada", name_ar="مكتبة وأرشيف كندا", type="national_library",
         eastern_score=300, western_est=10000, eastern="investigate", western="yes",
         eastern_note="National archives; Eastern Christian not primary.",
         western_note="Canadian Christian institutional archives.",
         digital="LAC Collection Search",
         url="https://library-archives.canada.ca/", url2="",
         confidence="investigate", sources="LAC", keep="investigate"),
    dict(rank=0, id="ca-twu", country="Canada", region="British Columbia", city="Langley",
         name_en="Trinity Western University Archives & Special Collections", name_ar="ترينيتي ويسترن", type="university_library",
         eastern_score=450, western_est=1000, eastern="yes", western="yes",
         eastern_note="Listed HMML EMIP Eastern Christian repository (Canada).",
         western_note="Evangelical Christian collections.",
         digital="partial / EMIP",
         url="https://www.twu.ca/academics/library", url2="",
         confidence="confirmed", sources="HMML Eastern Christian repositories", keep="yes"),
    dict(rank=0, id="ca-coptic-museum", country="Canada", region="Ontario", city="Toronto",
         name_en="Coptic Museum of Canada", name_ar="المتحف القبطي بكندا", type="museum",
         eastern_score=500, western_est=100, eastern="yes", western="no",
         eastern_note="Coptic art + manuscripts and old books; Cecile Barsoum Reference Library.",
         western_note="",
         digital="limited",
         url="https://www.copticmuseum.ca/", url2="",
         confidence="confirmed", sources="Coptic Museum of Canada About", keep="yes"),
    dict(rank=0, id="ca-ubc", country="Canada", region="British Columbia", city="Vancouver",
         name_en="UBC Library Rare Books & Special Collections", name_ar="جامعة كولومبيا البريطانية", type="university_library",
         eastern_score=320, western_est=3000, eastern="investigate", western="yes",
         eastern_note="RBSC; Oriental Christian verify.",
         western_note="Western/Canadian.",
         digital="UBC Open Collections",
         url="https://rbsc.library.ubc.ca/", url2="",
         confidence="investigate", sources="UBC RBSC", keep="investigate"),
    # Australia
    dict(rank=0, id="au-nla", country="Australia", region="ACT", city="Canberra",
         name_en="National Library of Australia", name_ar="مكتبة أستراليا الوطنية", type="national_library",
         eastern_score=350, western_est=8000, eastern="partial", western="yes",
         eastern_note="Oriental/Asian; Christian Oriental subset verify.",
         western_note="National Western/Australian MSS.",
         digital="Trove / NLA digital",
         url="https://www.nla.gov.au/", url2="",
         confidence="investigate", sources="NLA", keep="investigate"),
    dict(rank=0, id="au-slnsw", country="Australia", region="New South Wales", city="Sydney",
         name_en="State Library of New South Wales", name_ar="مكتبة ولاية نيو ساوث ويلز", type="state_library",
         eastern_score=400, western_est=6000, eastern="yes", western="yes",
         eastern_note="Historic card catalogue entries for Syriac manuscripts.",
         western_note="Strong Australian/Western.",
         digital="Digital collections SLNSW",
         url="https://www.sl.nsw.gov.au/", url2="https://scanned-card-catalogue.sl.nsw.gov.au/card/syriac-manuscripts/",
         confidence="confirmed", sources="SLNSW Syriac card catalogue", keep="yes"),
    dict(rank=0, id="au-melbourne", country="Australia", region="Victoria", city="Melbourne",
         name_en="University of Melbourne Special Collections – Middle Eastern MSS", name_ar="جامعة ملبورن", type="university_library",
         eastern_score=470, western_est=3000, eastern="yes", western="yes",
         eastern_note="183 Middle Eastern MSS incl. Syriac Christian Gospel commentary + Maronite Christian Arabic prayerbook.",
         western_note="Western special collections.",
         digital="Digitised selection",
         url="https://library.unimelb.edu.au/", url2="https://guides.library.upenn.edu/c.php?g=846539&p=6052173",
         confidence="confirmed", sources="Melbourne Middle Eastern MSS description via Penn guide", keep="yes"),
    dict(rank=0, id="au-slv", country="Australia", region="Victoria", city="Melbourne",
         name_en="State Library Victoria", name_ar="مكتبة ولاية فيكتوريا", type="state_library",
         eastern_score=300, western_est=5000, eastern="investigate", western="yes",
         eastern_note="Oriental verify.",
         western_note="State Western/Australian.",
         digital="SLV digital",
         url="https://www.slv.vic.gov.au/", url2="",
         confidence="investigate", sources="SLV", keep="investigate"),
    dict(rank=0, id="au-sydney-fisher", country="Australia", region="New South Wales", city="Sydney",
         name_en="University of Sydney Fisher Library Rare Books", name_ar="فيشر — جامعة سيدني", type="university_library",
         eastern_score=340, western_est=4000, eastern="investigate", western="yes",
         eastern_note="Rare books; Oriental Christian verify.",
         western_note="Western rare books.",
         digital="Digital collections",
         url="https://www.library.sydney.edu.au/", url2="",
         confidence="investigate", sources="Sydney Rare Books", keep="investigate"),
    dict(rank=0, id="au-nisibis", country="Australia", region="New South Wales", city="Greenfield Park",
         name_en="Nisibis Assyrian Theological College Library", name_ar="مكتبة نصيبين الآشورية", type="seminary_library",
         eastern_score=380, western_est=200, eastern="yes", western="no",
         eastern_note="Specialist Syriac library in formation; rare Syriac MSS planned/growing.",
         western_note="",
         digital="Libib catalogue",
         url="https://aucd.edu.au/nisibis-library-2/", url2="",
         confidence="strong", sources="AUCD Nisibis Library page", keep="yes"),
    # New Zealand
    dict(rank=0, id="nz-turnbull", country="New Zealand", region="Wellington", city="Wellington",
         name_en="Alexander Turnbull Library (National Library of New Zealand)", name_ar="مكتبة ألكسندر تورنبل", type="national_research_library",
         eastern_score=280, western_est=5000, eastern="investigate", western="yes",
         eastern_note="National research library; Eastern Christian not primary — verify Oriental shelves.",
         western_note="NZ/Western Christian mission & church archives strong.",
         digital="NLNZ digital",
         url="https://natlib.govt.nz/collections/a-z/alexander-turnbull-library", url2="",
         confidence="investigate", sources="NLNZ Turnbull", keep="investigate"),
    dict(rank=0, id="nz-auckland", country="New Zealand", region="Auckland", city="Auckland",
         name_en="University of Auckland Special Collections", name_ar="جامعة أوكلاند", type="university_library",
         eastern_score=250, western_est=2500, eastern="investigate", western="yes",
         eastern_note="Special collections; Oriental Christian verify.",
         western_note="Western/NZ.",
         digital="Figshare / digital",
         url="https://www.library.auckland.ac.nz/", url2="",
         confidence="investigate", sources="Auckland Special Collections", keep="investigate"),
    dict(rank=0, id="nz-otago", country="New Zealand", region="Otago", city="Dunedin",
         name_en="University of Otago Special Collections", name_ar="جامعة أوتاجو", type="university_library",
         eastern_score=240, western_est=2000, eastern="investigate", western="yes",
         eastern_note="Verify Oriental.",
         western_note="Medical/Western rare incl. religious.",
         digital="OUR Archive",
         url="https://www.otago.ac.nz/library/", url2="",
         confidence="investigate", sources="Otago Library", keep="investigate"),
    # Portals
    dict(rank=0, id="portal-syriac", country="International (EN research)", region="web", city="n/a",
         name_en="syri.ac – Syriac manuscript catalogues hub", name_ar="بوابة syri.ac", type="portal",
         eastern_score=950, western_est=0, eastern="yes", western="no",
         eastern_note="Essential bibliography of Syriac catalogues worldwide incl. EN-speaking libraries.",
         western_note="",
         digital="https://syri.ac/manuscripts",
         url="https://syri.ac/manuscripts", url2="",
         confidence="confirmed", sources="syri.ac", keep="yes"),
    dict(rank=0, id="portal-hmml", country="United States", region="Minnesota", city="Collegeville",
         name_en="vHMML / HMML Reading Room (portal)", name_ar="بوابة vHMML", type="portal",
         eastern_score=940, western_est=0, eastern="yes", western="yes",
         eastern_note="Discovery layer for Eastern Christian digitizations globally.",
         western_note="",
         digital="https://www.vhmml.org/",
         url="https://www.vhmml.org/", url2="https://hmml.org/",
         confidence="confirmed", sources="HMML", keep="yes"),
]

FIELDS = [
    "rank", "id", "country", "region", "city", "name_en", "name_ar", "type",
    "eastern_score", "western_est", "eastern", "western", "eastern_note", "western_note",
    "digital", "url", "url2", "confidence", "sources", "keep",
]


def write_keywords(path: Path) -> int:
    terms = build_keywords()
    with path.open("w", encoding="utf-8") as f:
        f.write("# EN_EGYPTIAN_CHRISTIAN_SEARCH_KEYWORDS.txt\n")
        f.write(f"# Built: {datetime.now(timezone.utc).isoformat()}\n")
        f.write("# Scope: Egyptian Christianity from evangelization & monastic origins → modern;\n")
        f.write("# Desert Fathers, Egyptian monasteries/locations, Bible (OT/NT/deutero), liturgies,\n")
        f.write("# martyrs/saints/churches, languages (Coptic dialects, Syriac, Garshuni, Christian Arabic…),\n")
        f.write("# plus EN catalogue phrases. Orthographic variants included.\n")
        f.write("# Priority in use: Eastern Egyptian/Christian Orient first, then general Christian.\n\n")
        for t in terms:
            f.write(t + "\n")
    return len(terms)


def write_libraries(path: Path) -> int:
    rows = sorted(LIBS, key=lambda r: (-int(r["eastern_score"]), -int(r["western_est"]), r["name_en"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    return len(rows)


def write_readme(n_lib: int, n_kw: int) -> Path:
    p = OUT / "README_AR.md"
    p.write_text(
        f"""# حزمة 5 دول إنجليزية + قاموس المسيحية المصرية

تاريخ (UTC): {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}

## الملفان
1. `EN5_CHRISTIAN_MSS_LIBRARIES_RANKED.csv` — **{n_lib}** جهة في: الولايات المتحدة · المملكة المتحدة (+أيرلندا المرتبطة) · كندا · أستراليا · نيوزيلندا
2. `EN_EGYPTIAN_CHRISTIAN_SEARCH_KEYWORDS.txt` — **{n_kw}** كلمة/عبارة بحث

## الترتيب
`eastern_score` تنازليًا (شرق مسيحي / قبطي-سرياني-أثيوبي…) ثم `western_est`.

## أعلى مخازن (مؤكد)
- UK: British Library (قبطي~1600، سرياني~1075) · Mingana Birmingham · Bodleian · Cambridge · Rylands · Chester Beatty
- US: Harvard Houghton (أقوى سرياني في أمريكا الشمالية) · HMML · LOC · Morgan · Princeton Garrett · Michigan papyri · Walters · CUA ICOR
- CA: Coptic Museum of Canada · Trinity Western (EMIP) · Fisher Toronto
- AU: Melbourne Middle Eastern MSS (سرياني مسيحي موثّق) · SLNSW Syriac cards · Nisibis Library
- NZ: Turnbull / Auckland / Otago — غربی أقوى؛ الشرق يحتاج تحقق بندًا بندًا (`investigate` لم يُحذف)

## ملاحظة
صفوف `investigate` مقصودة = كنوز مسيحية غربية/محتملة Orient بدون عدّ شرقي نهائي بعد.
""",
        encoding="utf-8",
    )
    return p


def main() -> None:
    kw_path = OUT / "EN_EGYPTIAN_CHRISTIAN_SEARCH_KEYWORDS.txt"
    lib_path = OUT / "EN5_CHRISTIAN_MSS_LIBRARIES_RANKED.csv"
    n_kw = write_keywords(kw_path)
    n_lib = write_libraries(lib_path)
    readme = write_readme(n_lib, n_kw)
    zpath = ROOT / "EN5_CHRISTIAN_MSS_PACKAGE.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in (kw_path, lib_path, readme):
            z.write(p, arcname=p.name)
    # convenience copy
    (Path("/workspace/curosr") / zpath.name).write_bytes(zpath.read_bytes())
    print(f"keywords={n_kw}")
    print(f"libraries={n_lib}")
    print(f"zip={zpath}")


if __name__ == "__main__":
    main()
