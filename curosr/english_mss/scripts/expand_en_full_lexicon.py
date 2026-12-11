#!/usr/bin/env python3
"""Massive EN/AR/LA/Coptic-translit Christian search lexicon — no artificial cap.

Imports German seed canons (saints/monasteries/bible/works) and explodes every name
into multi-script / multi-orthography / multi-pronunciation forms, then merges with
English Christianity vocabulary and rebuilds the EN5 package zip.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
OUT.mkdir(parents=True, exist_ok=True)
DE_DIR = Path(__file__).resolve().parents[2] / "germany_mss"


def load_de():
    sys.path.insert(0, str(DE_DIR))
    import build_de_search_dict as b  # noqa
    return b


def uniq(seq):
    seen, out = set(), []
    for x in seq:
        x = re.sub(r"\s+", " ", (x or "").strip())
        if not x or len(x) < 2 or len(x) > 100:
            continue
        # drop glued garbage (no space and too many mixed scripts glued)
        if "  " in x:
            continue
        k = x.casefold()
        if k in seen:
            continue
        seen.add(k)
        out.append(x)
    return out


PAIRS = [
    ("ph", "f"), ("f", "ph"), ("th", "t"), ("kh", "ch"), ("ch", "kh"),
    ("sh", "sch"), ("sch", "sh"), ("sh", "š"), ("š", "sh"),
    ("c", "k"), ("k", "c"), ("y", "i"), ("i", "y"), ("j", "y"), ("y", "j"),
    ("ou", "u"), ("u", "ou"), ("oo", "u"), ("ee", "i"), ("aa", "a"),
    ("gh", "g"), ("q", "k"), ("w", "u"), ("v", "w"), ("w", "v"),
    ("'", ""), ("ʿ", ""), ("ʾ", ""), ("`", ""), ("-", " "), ("-", ""),
    (" ", "-"), (" ", ""), ("é", "e"), ("è", "e"), ("á", "a"), ("í", "i"),
    ("Saint ", "St "), ("St ", "Saint "), ("St. ", "Saint "),
    ("Anba ", "Apa "), ("Apa ", "Abba "), ("Abba ", "Anba "),
    ("Mar ", "Mor "), ("Mor ", "Mar "), ("Dayr ", "Deir "), ("Deir ", "Dayr "),
    ("Wadi ", "Wady "), ("el-", "al-"), ("al-", "el-"),
    ("Macarius", "Makarios"), ("Makarios", "Macarius"), ("Makarios", "Maqar"),
    ("Anthony", "Antonios"), ("Antonios", "Anthony"), ("Antonius", "Anthony"),
    ("Shenoute", "Shenouda"), ("Shenouda", "Schenute"), ("Schenute", "Sinuthius"),
    ("Pachomius", "Pakhom"), ("Bishoy", "Bishoi"), ("Bishoi", "Pshoi"),
    ("Ephrem", "Ephraem"), ("Ephraem", "Aphrem"), ("Syriac", "Syrian"),
    ("Coptic", "Koptic"), ("Koptic", "Coptic"), ("Garshuni", "Karshuni"),
    ("Garshuni", "Garschuni"), ("Natrun", "Natron"), ("Scetis", "Skete"),
    ("Scetis", "Sketis"), ("Bohairic", "Bohairisch"), ("Sahidic", "Sahidisch"),
]


def variants(s: str, depth: int = 2) -> list[str]:
    out = {s, s.lower(), s.title()}
    for _ in range(depth):
        more = set()
        for cur in out:
            for a, b in PAIRS:
                if a in cur:
                    more.add(cur.replace(a, b))
                cl = cur.casefold()
                if a.casefold() in cl:
                    # crude casefold replace
                    idx = cl.find(a.casefold())
                    if idx >= 0:
                        more.add(cur[:idx] + b + cur[idx + len(a) :])
        out |= more
        if len(out) > 80:
            break
    return uniq(out)


PREFIXES = [
    "", "Saint", "St", "St.", "Holy", "Blessed", "Anba", "Apa", "Abba", "Mar", "Mor",
    "Pope", "Patriarch", "Coptic", "Egyptian", "Desert Father", "Amma", "Apa",
    "Life of", "Vita", "Homilies of", "Works of", "Rule of", "Feast of",
    "Church of", "Monastery of", "Convent of", "Cathedral of", "Martyrdom of",
]
SUFFIXES = [
    "", "manuscript", "manuscripts", "codex", "fragment", "papyrus", "parchment",
    "monastery", "church", "cathedral", "liturgy", "vita", "homily", "synaxarium",
    "feast", "relics", "icon", "gospel", "psalter", "lectionary", "commentary",
    "Sahidic", "Bohairic", "Syriac", "Garshuni", "Christian Arabic", "Ethiopic",
    "Armenian", "Greek", "Latin",
]
LANGS = [
    "Coptic", "Sahidic", "Bohairic", "Fayyumic", "Akhmimic", "Lycopolitan",
    "Syriac", "Garshuni", "Karshuni", "Christian Arabic", "Arabic Christian",
    "Ethiopic", "Ge'ez", "Geez", "Amharic", "Armenian", "Georgian", "Greek",
    "Latin", "Old Nubian", "Christian Palestinian Aramaic",
]
FORMS = ["", "manuscript", "codex", "fragment", "commentary", "lectionary", "homily", "vita"]

AR_EXTRA = """
قبطي سرياني جرشوني كرشوني مسيحي عربي مخطوط مخطوطة مخطوطات إنجيل مزمور قداس سنكسار
أجبية قطمارس إبصلمودية دفنار بستان الرهبان أقوال الآباء الفردوس الآباء
الأنبا أنطونيوس أنطونيوس الكبير مقار الكبير مقار السكندري بيشوي بيشوي
شنودة الأنبا شنودة باخوميوس موسى الأسود يحنس القصير أرسانيوس إشعياء الأسقيطي
وادي النطرون الأسقيط النتريا القلالي دير السريان دير الأنبا مقار دير البراموس
دير الأنبا بيشوي الدير الأبيض الدير الأحمر دير المحرق أبو مينا سانت كاترين
سيناء الإسكندرية مصر الكنيسة القبطية عصر الشهداء مارجرجس مارمينا أبو سيفين
العذراء مريم البابا كيرلس البابا شنودة تاريخ البطاركة نجع حمادي جبل الطير
""".split()

EN_CHRISTIAN_CORE = """
Christian Christianity church cathedral monastery convent abbey hermitage laura skete
cenobitic anchorite eremite monasticism Desert Fathers Desert Mothers Apophthegmata
patristics hagiography martyrology synaxarium synaxar liturgy euchologion horologion
agpeya psalmody theotokia anaphora Divine Liturgy Gospel Evangelion Tetraevangelium
Psalter Lectionary Katameros Difnar Antiphonary Missal Breviary Book of Hours
Vulgate Septuagint Peshitta Harklean Philoxenian Coptic Bible Sahidic Bible Bohairic Bible
Nag Hammadi Gnostic Christian Orthodox Catholic Protestant Anglican Episcopal Methodist
Baptist Presbyterian Lutheran Reformed Byzantine Melkite Maronite Chaldean Assyrian
Syriac Orthodox Coptic Orthodox Ethiopian Orthodox Eritrean Orthodox Armenian Apostolic
Church of Alexandria See of Saint Mark Patriarchate Era of the Martyrs Anno Martyrum
Diocletian persecution Theban Legion Nicene Chalcedonian non-Chalcedonian Miaphysite
monophysite Arian Nestorian Council of Nicaea Council of Ephesus Council of Chalcedon
""".split()


def explode_name(name: str) -> list[str]:
    bag = []
    for v in variants(name):
        bag.append(v)
        for p in PREFIXES:
            if not p:
                continue
            bag.append(f"{p} {v}")
        for s in SUFFIXES:
            if not s:
                continue
            bag.append(f"{v} {s}")
        for p, s in product(PREFIXES[1:10], SUFFIXES[1:8]):
            bag.append(f"{p} {v} {s}")
    return bag


def build_lexicon(b) -> list[str]:
    bag: list[str] = []
    bag.extend(EN_CHRISTIAN_CORE)
    bag.extend(AR_EXTRA)
    bag.extend(LANGS)

    # Saints from DE canon + aliases
    for canon, aliases in b.SAINTS.items():
        names = uniq([canon] + list(aliases))
        for n in names:
            bag.extend(explode_name(n))
    # Monasteries
    for canon, aliases in b.MONASTERIES.items():
        names = uniq([canon] + list(aliases))
        for n in names:
            bag.extend(explode_name(n))
            for v in variants(n):
                bag += [f"Dayr {v}", f"Deir {v}", f"Monastery {v}", f"Kloster {v}"]

    # Bible
    for book in b.BIBLE_BOOKS:
        for bv in variants(book):
            bag.append(bv)
            for lang in LANGS:
                for f in FORMS:
                    if f:
                        bag.append(f"{lang} {bv} {f}")
                        bag.append(f"{bv} {lang} {f}")
                    else:
                        bag.append(f"{lang} {bv}")
                        bag.append(f"{bv} {lang}")

    # Works
    for w in b.WORKS:
        for wv in variants(w):
            bag.append(wv)
            for lang in LANGS[:12]:
                bag += [f"{wv} {lang}", f"{lang} {wv}"]
            for f in ["manuscript", "text", "edition", "translation", "commentary"]:
                bag.append(f"{wv} {f}")

    # Extra English Egyptian Christianity blocks
    extra_saints = [
        "Anthony the Great", "Macarius the Great", "Macarius of Alexandria", "Pachomius",
        "Shenoute of Atripe", "Moses the Black", "John the Dwarf", "John Kolobos",
        "Bishoy", "Arsenius the Great", "Poemen", "Syncletica", "Mary of Egypt",
        "Paul of Thebes", "Onuphrius", "Hilarion", "Isidore of Pelusium", "Evagrius Ponticus",
        "Athanasius of Alexandria", "Cyril of Alexandria", "Dioscorus", "Mark the Evangelist",
        "Menas", "Saint Mina", "Saint George", "Mercurius", "Abu Sefein", "Demiana",
        "Abanoub", "Catherine of Alexandria", "Verena", "Maurice", "Samuel of Kalamun",
        "Abraham of Farshut", "Apollo of Bawit", "Isaiah of Scetis", "Daniel of Scetis",
        "Ephrem the Syrian", "Isaac of Nineveh", "Jacob of Serugh", "Bar Hebraeus",
        "Severus of Antioch", "Philoxenus of Mabbug", "Pope Kyrillos VI", "Pope Shenouda III",
        "Sidhom Bishay", "Justus", "Claudius", "Theodore Stratelates", "Theodore the Anatolian",
        "Rebecca", "Marina the Monk", "Barbara", "Veronica", "Psote", "Apollo and Epip",
    ]
    extra_mons = [
        "Wadi Natrun", "Scetis", "Nitria", "Kellia", "Dayr Anba Maqar", "Dayr al-Suryan",
        "Dayr Anba Bishoy", "Dayr al-Baramus", "White Monastery", "Red Monastery",
        "Saint Anthony Monastery", "Saint Paul Monastery", "Dayr al-Muharraq", "Abu Mina",
        "Saint Catherine Sinai", "Bawit", "Saqqara Jeremiah", "Mokattam", "Gabal al-Tayr",
        "Esna Martyrs", "Fayyum", "Tebtynis", "Oxyrhynchus", "Nag Hammadi", "Tabennese", "Pbow",
    ]
    for n in extra_saints + extra_mons:
        bag.extend(explode_name(n))

    # Western Christian expansion (user asked all Christianity)
    western = [
        "Augustine", "Jerome", "Ambrose", "Gregory the Great", "Benedict of Nursia",
        "Bernard of Clairvaux", "Thomas Aquinas", "Francis of Assisi", "Dominic",
        "Anselm", "Bede", "Boniface", "Patrick", "Columba", "Brigid", "Cuthbert",
        "Book of Kells", "Lindisfarne Gospels", "Vulgate", "Venerable Bede",
        "medieval manuscript", "illuminated manuscript", "gospel book", "book of hours",
        "missal", "breviary", "gradual", "antiphoner", "passional", "legendary",
        "patristic manuscript", "scholastic manuscript", "Carolingian", "Ottonian",
        "Romanesque", "Gothic manuscript", "Insular gospel", "Anglo-Saxon manuscript",
    ]
    for n in western:
        bag.extend(explode_name(n))

    # Catalogue English
    bag += [
        "Oriental manuscript", "Christian Orient", "Near Eastern manuscript",
        "Or. MS", "Add MS", "MS Coptic", "MS Syriac", "MS Ethiopic", "MS Armenian",
        "Garrett Syriac", "Mingana Syriac", "Mingana Christian Arabic", "Houghton Syriac",
        "British Library Coptic", "British Library Syriac", "Bodleian Oriental",
    ]

    return uniq(bag)


# --- library expansion: all 50 US states + more EN countries ---
US_STATE_LIBS = [
    # (state, city, name, eastern_score, western_est, note, url, confidence)
    ("Alabama", "Tuscaloosa", "University of Alabama Special Collections", 120, 1500, "State flagship rare books/Christian print", "https://www.lib.ua.edu/", "investigate"),
    ("Alaska", "Fairbanks", "University of Alaska Fairbanks Rare Books", 80, 400, "Regional; Christian mission archives possible", "https://library.uaf.edu/", "investigate"),
    ("Arizona", "Tucson", "University of Arizona Special Collections", 140, 2000, "Rare books; religious collections", "https://speccoll.library.arizona.edu/", "investigate"),
    ("Arkansas", "Fayetteville", "University of Arkansas Special Collections", 110, 1200, "Regional Christian", "https://libraries.uark.edu/", "investigate"),
    ("California", "San Marino", "Huntington Library", 400, 10000, "Top Western MSS", "https://www.huntington.org/library", "confirmed"),
    ("California", "Los Angeles", "Getty Museum Manuscripts", 350, 4000, "Illuminated Christian", "https://www.getty.edu/", "confirmed"),
    ("California", "Los Angeles", "UCLA Library Special Collections", 420, 5000, "Near Eastern/Armenian", "https://www.library.ucla.edu/special-collections", "investigate"),
    ("California", "Berkeley", "UC Berkeley Bancroft Library", 450, 4000, "Near Eastern materials", "https://www.lib.berkeley.edu/", "investigate"),
    ("California", "Stanford", "Stanford University Special Collections", 360, 5000, "Rare books/religious", "https://library.stanford.edu/spc", "investigate"),
    ("Colorado", "Boulder", "University of Colorado Rare Books", 130, 1500, "Regional", "https://www.colorado.edu/libraries/", "investigate"),
    ("Connecticut", "New Haven", "Beinecke Rare Book & Manuscript Library, Yale", 650, 10000, "Ethiopic EMIP + Western", "https://beinecke.library.yale.edu/", "confirmed"),
    ("Connecticut", "Hartford", "Watkinson Library, Trinity College", 200, 2000, "Historic religious rare books", "https://www.trincoll.edu/watkinson/", "investigate"),
    ("Delaware", "Newark", "University of Delaware Special Collections", 150, 1500, "Regional Christian rare", "https://library.udel.edu/special/", "investigate"),
    ("District of Columbia", "Washington", "Library of Congress", 740, 50000, "AMED + Rare Book", "https://www.loc.gov/", "confirmed"),
    ("District of Columbia", "Washington", "Catholic University Semitics/ICOR", 680, 3000, "Syriac/Coptic research MSS", "https://libraries.catholic.edu/", "confirmed"),
    ("District of Columbia", "Washington", "Dumbarton Oaks", 580, 2000, "Byzantine/Eastern Christian", "https://www.doaks.org/", "confirmed"),
    ("District of Columbia", "Washington", "Folger Shakespeare Library", 150, 8000, "Early modern Christian print", "https://www.folger.edu/", "confirmed"),
    ("Florida", "Gainesville", "University of Florida Special Collections", 160, 2500, "Regional", "https://cms.uflib.ufl.edu/spec", "investigate"),
    ("Florida", "Coral Gables", "University of Miami Special Collections", 150, 2000, "Regional", "https://www.library.miami.edu/", "investigate"),
    ("Georgia", "Atlanta", "Pitts Theology Library, Emory", 400, 4000, "Theology special collections", "https://pitts.emory.edu/", "confirmed"),
    ("Georgia", "Atlanta", "Pitts / Candler rare Bibles cluster", 280, 2000, "Biblical rare books", "https://pitts.emory.edu/", "strong"),
    ("Hawaii", "Honolulu", "University of Hawaii Special Collections", 90, 800, "Mission Christianity Pacific", "https://manoa.hawaii.edu/library/", "investigate"),
    ("Idaho", "Moscow", "University of Idaho Special Collections", 90, 800, "Regional", "https://www.lib.uidaho.edu/", "investigate"),
    ("Illinois", "Chicago", "University of Chicago / Oriental Institute", 640, 6000, "Near Eastern + Western", "https://www.lib.uchicago.edu/", "confirmed"),
    ("Illinois", "Chicago", "Newberry Library", 330, 5000, "Western Christian rare", "https://www.newberry.org/", "confirmed"),
    ("Illinois", "Evanston", "Garrett-Evangelical Theological Seminary", 305, 2000, "EMIP", "https://www.garrett.edu/library", "confirmed"),
    ("Indiana", "Notre Dame", "Hesburgh Libraries Special Collections", 380, 5000, "Catholic MSS/rare", "https://library.nd.edu/", "strong"),
    ("Indiana", "Bloomington", "Lilly Library, Indiana University", 340, 4000, "Rare books incl. religious", "https://libraries.indiana.edu/lilly-library", "strong"),
    ("Iowa", "Iowa City", "University of Iowa Special Collections", 140, 2000, "Regional", "https://www.lib.uiowa.edu/sc/", "investigate"),
    ("Kansas", "Lawrence", "University of Kansas Spencer Research Library", 160, 2500, "Rare books", "https://spencer.lib.ku.edu/", "investigate"),
    ("Kentucky", "Louisville", "Southern Baptist Theological Seminary Archives", 220, 3000, "Baptist/Christian rare", "https://www.sbts.edu/library/", "investigate"),
    ("Kentucky", "Lexington", "University of Kentucky Special Collections", 130, 1500, "Regional", "https://libraries.uky.edu/", "investigate"),
    ("Louisiana", "New Orleans", "Tulane University Special Collections", 180, 2500, "Regional religious", "https://library.tulane.edu/", "investigate"),
    ("Louisiana", "Baton Rouge", "LSU Special Collections", 140, 2000, "Regional", "https://www.lib.lsu.edu/", "investigate"),
    ("Maine", "Brunswick", "Bowdoin College Special Collections", 150, 1500, "Historic New England Christian", "https://library.bowdoin.edu/", "investigate"),
    ("Maryland", "Baltimore", "Walters Art Museum", 560, 3000, "Armenian/Ethiopic/Western illuminated", "https://thedigitalwalters.org/", "confirmed"),
    ("Maryland", "Baltimore", "Johns Hopkins Sheridan Libraries", 300, 3000, "Rare books", "https://www.library.jhu.edu/", "investigate"),
    ("Massachusetts", "Cambridge", "Houghton Library, Harvard", 880, 10000, "Top NA Syriac", "https://library.harvard.edu/libraries/houghton", "confirmed"),
    ("Massachusetts", "Boston", "Boston Public Library Rare Books", 280, 5000, "Western Christian rare", "https://www.bpl.org/", "strong"),
    ("Massachusetts", "Waltham", "Brandeis Special Collections", 290, 1500, "EMIP Ethiopic", "https://www.brandeis.edu/library/archives/", "confirmed"),
    ("Massachusetts", "Worcester", "American Antiquarian Society", 200, 8000, "Early American Christian print", "https://www.americanantiquarian.org/", "strong"),
    ("Michigan", "Ann Arbor", "University of Michigan (Papyrology)", 660, 5000, "Coptic papyri world-class", "https://www.lib.umich.edu/", "confirmed"),
    ("Michigan", "Detroit", "Detroit Public Library Special Collections", 120, 1500, "Regional", "https://detroitpubliclibrary.org/", "investigate"),
    ("Minnesota", "Collegeville", "Hill Museum & Manuscript Library", 850, 20000, "Eastern Christian digitization hub", "https://hmml.org/", "confirmed"),
    ("Minnesota", "Saint Paul", "Luther Seminary", 300, 2000, "HMML partner", "https://www.luthersem.edu/library/", "confirmed"),
    ("Minnesota", "Minneapolis", "University of Minnesota Special Collections", 200, 3000, "Regional", "https://www.lib.umn.edu/", "investigate"),
    ("Mississippi", "Oxford", "University of Mississippi Special Collections", 110, 1200, "Regional", "https://www.olemiss.edu/libraries/", "investigate"),
    ("Missouri", "Saint Louis", "Saint Louis University Pius XII Memorial Library / Vatican Film Library", 520, 4000, "Vatican Film Library surrogates; Catholic MSS research", "https://www.slu.edu/library/", "confirmed"),
    ("Missouri", "Columbia", "University of Missouri Special Collections", 130, 1500, "Regional", "https://library.missouri.edu/", "investigate"),
    ("Montana", "Missoula", "University of Montana Special Collections", 80, 600, "Regional", "https://www.lib.umt.edu/", "investigate"),
    ("Nebraska", "Lincoln", "University of Nebraska Special Collections", 120, 1200, "Regional", "https://libraries.unl.edu/", "investigate"),
    ("Nevada", "Reno", "University of Nevada Special Collections", 90, 800, "Regional", "https://library.unr.edu/", "investigate"),
    ("New Hampshire", "Hanover", "Dartmouth Rauner Special Collections", 200, 2500, "Rare books/religious", "https://www.dartmouth.edu/library/rauner/", "strong"),
    ("New Jersey", "Princeton", "Princeton University Library (Garrett Syriac)", 700, 8000, "Garrett Syriac + Scheide", "https://library.princeton.edu/", "confirmed"),
    ("New Jersey", "New Brunswick", "Rutgers Special Collections", 180, 2000, "Regional", "https://www.libraries.rutgers.edu/", "investigate"),
    ("New Mexico", "Albuquerque", "University of New Mexico Special Collections", 140, 1500, "Regional/mission", "https://library.unm.edu/", "investigate"),
    ("New York", "New York", "Morgan Library & Museum", 720, 5000, "Syriac gospels + Western", "https://www.themorgan.org/", "confirmed"),
    ("New York", "New York", "Columbia RBML / Burke Library UTS", 620, 8000, "Coptic/Syriac in MMW; theology", "https://library.columbia.edu/", "confirmed"),
    ("New York", "New York", "New York Public Library", 500, 8000, "EMIP + Spencer", "https://www.nypl.org/", "confirmed"),
    ("New York", "Saint Bonaventure", "Friedsam Memorial Library", 270, 2000, "Franciscan/HMML", "https://www.sbu.edu/", "confirmed"),
    ("New York", "Ithaca", "Cornell University Rare Books", 320, 4000, "Rare books", "https://rare.library.cornell.edu/", "strong"),
    ("North Carolina", "Durham", "Duke Rubenstein Library", 480, 5000, "HMML COLL", "https://library.duke.edu/rubenstein", "confirmed"),
    ("North Carolina", "Chapel Hill", "UNC Wilson Special Collections", 250, 3500, "Southern Christian", "https://library.unc.edu/", "investigate"),
    ("North Dakota", "Grand Forks", "University of North Dakota Special Collections", 80, 600, "Regional", "https://library.und.edu/", "investigate"),
    ("Ohio", "Columbus", "Ohio State Rare Books", 200, 3000, "Regional", "https://library.osu.edu/", "investigate"),
    ("Ohio", "Cincinnati", "Hebrew Union College / UC libraries cluster", 260, 2500, "Near Eastern/religious", "https://huc.edu/", "investigate"),
    ("Ohio", "Cleveland", "Case Western / Cleveland Public rare books", 180, 2500, "Regional", "https://case.edu/library/", "investigate"),
    ("Oklahoma", "Norman", "University of Oklahoma Special Collections", 140, 1500, "Regional", "https://libraries.ou.edu/", "investigate"),
    ("Oregon", "Eugene", "University of Oregon Special Collections", 430, 2000, "EMIP Ethiopic hub", "https://library.uoregon.edu/special-collections", "confirmed"),
    ("Oregon", "Newberg", "George Fox University Library", 250, 1000, "EMIP", "https://www.georgefox.edu/library/", "confirmed"),
    ("Oregon", "Portland", "Warner Pacific University Library", 230, 800, "EMIP", "https://www.warnerpacific.edu/", "confirmed"),
    ("Pennsylvania", "Philadelphia", "University of Pennsylvania / Free Library (MMW)", 610, 5000, "Coptic/Syriac in MMW", "https://www.library.upenn.edu/", "confirmed"),
    ("Pennsylvania", "Haverford", "Haverford College Special Collections", 340, 1500, "EMIP", "https://www.haverford.edu/library/special-collections", "confirmed"),
    ("Pennsylvania", "Pittsburgh", "James L. Kelso Bible Lands Museum", 280, 500, "EMIP MS / biblical lands", "", "confirmed"),
    ("Pennsylvania", "Philadelphia", "Library Company of Philadelphia", 220, 3000, "Early American Christian", "https://librarycompany.org/", "strong"),
    ("Rhode Island", "Providence", "Brown University John Hay Library", 240, 3000, "Rare books", "https://library.brown.edu/", "strong"),
    ("South Carolina", "Columbia", "University of South Carolina Rare Books", 150, 2000, "Regional", "https://sc.edu/libraries/", "investigate"),
    ("South Dakota", "Vermillion", "University of South Dakota Special Collections", 80, 500, "Regional", "https://www.usd.edu/library", "investigate"),
    ("Tennessee", "Nashville", "Vanderbilt Divinity Library / Special Collections", 300, 3500, "Theology; Syriac studies links", "https://www.library.vanderbilt.edu/", "strong"),
    ("Tennessee", "Sewanee", "University of the South Archives", 180, 1500, "Episcopal", "https://www.sewanee.edu/", "investigate"),
    ("Texas", "Austin", "Harry Ransom Center", 380, 6000, "Rare books", "https://www.hrc.utexas.edu/", "investigate"),
    ("Texas", "Dallas", "Bridwell Library, SMU", 360, 3000, "Bible special collections", "https://www.smu.edu/bridwell", "investigate"),
    ("Texas", "Abilene", "Abilene Christian University Special Collections", 320, 1500, "EMIP", "https://blogs.acu.edu/specialcollections/", "confirmed"),
    ("Texas", "Houston", "Dunham Bible Museum", 260, 1500, "EMIP", "https://hc.edu/dunham-bible-museum/", "confirmed"),
    ("Utah", "Provo", "BYU Harold B. Lee Library Special Collections", 360, 4000, "Religious MSS; Syriac digitization collaborations historically", "https://lib.byu.edu/", "strong"),
    ("Vermont", "Burlington", "University of Vermont Special Collections", 120, 1200, "Regional", "https://www.uvm.edu/library", "investigate"),
    ("Virginia", "Charlottesville", "UVA Small Special Collections", 310, 3000, "HMML SEP", "https://small.library.virginia.edu/", "confirmed"),
    ("Virginia", "Williamsburg", "William & Mary Special Collections", 180, 2000, "Colonial Christian", "https://libraries.wm.edu/", "investigate"),
    ("Virginia", "Richmond", "Virginia Museum of Fine Arts / Library cluster", 160, 1500, "Art/religious", "https://vmfa.museum/", "investigate"),
    ("Washington", "Seattle", "University of Washington Special Collections", 220, 3000, "Regional", "https://www.lib.washington.edu/", "investigate"),
    ("West Virginia", "Morgantown", "West Virginia University Special Collections", 100, 1000, "Regional", "https://library.wvu.edu/", "investigate"),
    ("Wisconsin", "Madison", "University of Wisconsin Special Collections", 200, 3000, "Regional", "https://www.library.wisc.edu/", "investigate"),
    ("Wisconsin", "Milwaukee", "Marquette University Special Collections", 240, 2500, "Catholic", "https://www.marquette.edu/library/", "investigate"),
    ("Wyoming", "Laramie", "University of Wyoming Special Collections", 80, 500, "Regional", "https://www.uwyo.edu/libraries/", "investigate"),
]


def merge_libraries() -> list[dict]:
    """Load existing EN5 CSV and merge expanded US-state coverage."""
    existing_path = OUT / "EN5_CHRISTIAN_MSS_LIBRARIES_RANKED.csv"
    rows = []
    if existing_path.exists():
        with existing_path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

    seen = {(r.get("name_en", "").casefold(), r.get("city", "").casefold()) for r in rows}
    for state, city, name, es, we, note, url, conf in US_STATE_LIBS:
        key = (name.casefold(), city.casefold())
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "rank": 0,
            "id": f"us-{re.sub(r'[^a-z0-9]+', '-', name.casefold())[:40]}",
            "country": "United States",
            "region": state,
            "city": city,
            "name_en": name,
            "name_ar": name,
            "type": "university_or_research_library",
            "eastern_score": str(es),
            "western_est": str(we),
            "eastern": "yes" if es >= 300 else ("partial" if es >= 150 else "investigate"),
            "western": "yes",
            "eastern_note": note,
            "western_note": "Christian / rare-book holdings — expand item-level in state sweep",
            "digital": "varies",
            "url": url,
            "url2": "",
            "confidence": conf,
            "sources": "state coverage expansion + prior EN5 research",
            "keep": "yes" if conf in ("confirmed", "strong") else "investigate",
        })

    # UK extras
    uk_extra = [
        ("United Kingdom", "England", "London", "British Museum (historic MSS now largely BL)", 400, 1000, "Historic Coptic/Syriac path to BL", "https://www.britishmuseum.org/", "strong"),
        ("United Kingdom", "England", "London", "Wellcome Collection", 200, 2000, "Medical/religious MSS", "https://wellcomecollection.org/", "investigate"),
        ("United Kingdom", "England", "Cambridge", "Parker Library, Corpus Christi College", 280, 5000, "Anglo-Saxon/Western Christian gospels", "https://parker.stanford.edu/", "confirmed"),
        ("United Kingdom", "England", "Oxford", "Christ Church Library Oxford", 220, 3000, "College Western MSS", "https://www.chch.ox.ac.uk/library-and-archives", "investigate"),
        ("United Kingdom", "Scotland", "Glasgow", "University of Glasgow Archives & Special Collections", 240, 3000, "Western/religious", "https://www.gla.ac.uk/myglasgow/archives/", "investigate"),
        ("United Kingdom", "Scotland", "St Andrews", "University of St Andrews Special Collections", 230, 2500, "Western Christian", "https://www.st-andrews.ac.uk/library/", "investigate"),
        ("United Kingdom", "Wales", "Cardiff", "Cardiff University Special Collections", 180, 1500, "Regional", "https://www.cardiff.ac.uk/libraries", "investigate"),
        ("United Kingdom", "Northern Ireland", "Belfast", "Queen's University Belfast Special Collections", 200, 2000, "Regional Christian", "https://www.qub.ac.uk/directorates/InformationServices/TheLibrary/", "investigate"),
        ("United Kingdom", "England", "Durham", "Durham University Library / Cathedral collections context", 260, 4000, "Northern English Christian MSS ecosystem", "https://www.durham.ac.uk/library/", "strong"),
        ("United Kingdom", "England", "Hereford", "Hereford Cathedral Chained Library", 180, 800, "Medieval Christian", "https://www.herefordcathedral.org/", "strong"),
        ("Canada", "Ontario", "Toronto", "University of Toronto Robarts / Kelly Library cluster", 280, 4000, "Theology/religious studies", "https://onesearch.library.utoronto.ca/", "investigate"),
        ("Canada", "Quebec", "Quebec City", "Université Laval / Bibliothèque", 200, 2500, "Catholic French-EN Canada", "https://www.bibl.ulaval.ca/", "investigate"),
        ("Canada", "Alberta", "Edmonton", "University of Alberta Bruce Peel Special Collections", 180, 2000, "Regional", "https://www.library.ualberta.ca/", "investigate"),
        ("Canada", "Nova Scotia", "Halifax", "Dalhousie University Special Collections", 150, 1500, "Regional", "https://libraries.dal.ca/", "investigate"),
        ("Australia", "South Australia", "Adelaide", "State Library of South Australia", 180, 2500, "State library", "https://www.slsa.sa.gov.au/", "investigate"),
        ("Australia", "Queensland", "Brisbane", "State Library of Queensland", 170, 2500, "State library", "https://www.slq.qld.gov.au/", "investigate"),
        ("Australia", "Western Australia", "Perth", "State Library of Western Australia", 160, 2000, "State library", "https://www.slwa.wa.gov.au/", "investigate"),
        ("Australia", "Tasmania", "Hobart", "State Library of Tasmania / UTAS", 140, 1500, "Regional", "https://www.libraries.tas.gov.au/", "investigate"),
        ("Australia", "ACT", "Canberra", "Australian National University Rare Books", 200, 2000, "Research library", "https://anulib.anu.edu.au/", "investigate"),
        ("New Zealand", "Canterbury", "Christchurch", "University of Canterbury Macmillan Brown Library", 160, 1500, "Regional", "https://www.canterbury.ac.nz/library/", "investigate"),
        ("New Zealand", "Waikato", "Hamilton", "University of Waikato Library Special Collections", 140, 1000, "Regional", "https://www.waikato.ac.nz/library/", "investigate"),
    ]
    for country, region, city, name, es, we, note, url, conf in uk_extra:
        key = (name.casefold(), city.casefold())
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "rank": 0,
            "id": f"x-{re.sub(r'[^a-z0-9]+', '-', name.casefold())[:40]}",
            "country": country,
            "region": region,
            "city": city,
            "name_en": name,
            "name_ar": name,
            "type": "library",
            "eastern_score": str(es),
            "western_est": str(we),
            "eastern": "yes" if es >= 300 else ("partial" if es >= 180 else "investigate"),
            "western": "yes",
            "eastern_note": note,
            "western_note": "",
            "digital": "varies",
            "url": url,
            "url2": "",
            "confidence": conf,
            "sources": "expanded Anglophone coverage pass",
            "keep": "yes" if conf in ("confirmed", "strong") else "investigate",
        })

    # re-rank
    def score(r):
        try:
            return (-int(r.get("eastern_score") or 0), -int(r.get("western_est") or 0), r.get("name_en") or "")
        except Exception:
            return (0, 0, r.get("name_en") or "")

    rows = sorted(rows, key=score)
    for i, r in enumerate(rows, 1):
        r["rank"] = str(i)
    return rows


def main():
    b = load_de()
    print("building lexicon…", flush=True)
    terms = build_lexicon(b)
    # second pass: short high-value stems × forms to push recall
    stems = [t for t in terms if t.count(" ") <= 1 and 3 <= len(t) <= 40][:8000]
    extra = []
    for t in stems:
        for s in ("manuscript", "codex", "fragment", "church", "monastery", "liturgy", "saint"):
            extra.append(f"{t} {s}")
        for p in ("Coptic", "Syriac", "Saint", "Anba", "Holy"):
            extra.append(f"{p} {t}")
    terms = uniq(terms + extra)
    print(f"keywords={len(terms)}", flush=True)

    kw_path = OUT / "EN_EGYPTIAN_CHRISTIAN_SEARCH_KEYWORDS.txt"
    with kw_path.open("w", encoding="utf-8") as f:
        f.write("# EN FULL Christian + Egyptian Christianity search lexicon\n")
        f.write(f"# Built: {datetime.now(timezone.utc).isoformat()}\n")
        f.write("# No artificial cap. Multi-orthography / multi-pronunciation explosion.\n")
        f.write("# Seeds: DE canon saints/monasteries/bible/works + EN/AR expansions.\n")
        f.write(f"# unique_terms={len(terms)}\n\n")
        f.write("\n".join(terms) + "\n")

    print("merging libraries…", flush=True)
    rows = merge_libraries()
    fields = list(rows[0].keys()) if rows else []
    lib_path = OUT / "EN5_CHRISTIAN_MSS_LIBRARIES_RANKED.csv"
    with lib_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"libraries={len(rows)}", flush=True)

    meta = {
        "built_utc": datetime.now(timezone.utc).isoformat(),
        "keywords": len(terms),
        "libraries": len(rows),
        "countries": sorted({r["country"] for r in rows}),
        "us_rows": sum(1 for r in rows if r["country"] == "United States"),
        "note": "Numbers provisional until item-level sweeps; orthographic explosion applied.",
    }
    (OUT / "EN5_EXPAND_META.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "README_AR.md").write_text(
        f"""# حزمة موسّعة — قاموس مسيحي شامل + مكتبات 5 دول إنجليزية

- كلمات البحث: **{len(terms)}** (تفجير نطق/كتابة متعدد بدون سقف اصطناعي)
- المكتبات: **{len(rows)}** (تغطية ولايات أمريكا + توسيع UK/CA/AU/NZ)
- مبني: {meta['built_utc']}

الصفوف `investigate` = موجودة عمدًا لحين الكنس البند-بند.
""",
        encoding="utf-8",
    )

    zpath = ROOT / "EN5_CHRISTIAN_MSS_PACKAGE.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for p in (kw_path, lib_path, OUT / "README_AR.md", OUT / "EN5_EXPAND_META.json"):
            z.write(p, arcname=p.name)
    Path("/workspace/curosr/EN5_CHRISTIAN_MSS_PACKAGE.zip").write_bytes(zpath.read_bytes())
    print(json.dumps(meta, ensure_ascii=False), flush=True)
    print(f"zip={zpath}", flush=True)


if __name__ == "__main__":
    main()
