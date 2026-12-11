#!/usr/bin/env python3
"""Build Germany-wide ranked Christian MSS institutions + verified search keywords."""
from __future__ import annotations

import csv
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
OUT.mkdir(parents=True, exist_ok=True)

# Ranking key: eastern_rank_score DESC, then western_mss_est DESC, then name.
# Scores are relative (not absolute counts). Confirmed Eastern holdings drive rank.
# confidence: confirmed | strong | probable | investigate | research_hub | portal
ROWS: list[dict] = [
    # --- TIER S: undisputed national tops (Eastern Christian) ---
    dict(
        rank=1,
        id="de-sbb-berlin",
        name_de="Staatsbibliothek zu Berlin – Preußischer Kulturbesitz (Orientabteilung)",
        name_ar="مكتبة الدولة برلين — قسم الشرق",
        city="Berlin",
        state="Berlin",
        type="state_library",
        eastern_rank_score=1000,
        western_mss_est=100000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="very_high",
        eastern_note="~1200 christlich-orientalische Bände offiziell (SBB 2022+): Syrisch ~390, Koptisch 111 (+2 altnubisch), Armenisch 134, plus Äthiopisch/Geʿez, christl.-arabisch, Georgisch. Digitalisierung laufend in Qalamos + Digitale Sammlungen.",
        western_note="Einer der größten abendländischen Handschriftenfonds Deutschlands (HSP-Partner).",
        holdings_summary="Orient ~42000 Hss gesamt; davon ~1200 christl.-orientalisch bestätigt.",
        digital="Qalamos + Digitale Sammlungen SBB (IIIF)",
        url="https://staatsbibliothek-berlin.de/de/projekte/digitalisierung-christlich-orientalischer-handschriften",
        url2="https://staatsbibliothek-berlin.de/die-staatsbibliothek/abteilungen/orient/bestaende/handschriften/syrische-handschriften",
        qalamos="yes",
        confidence="confirmed",
        verified_sources="SBB Orientseite Koptisch/Syrisch; Digitalisierung christl.-orient. Hss Projektseite",
        keep="yes",
    ),
    dict(
        rank=2,
        id="de-bsb-muenchen",
        name_de="Bayerische Staatsbibliothek München (BSB) / MDZ",
        name_ar="مكتبة ولاية بافاريا ميونيخ / مركز الرقمنة MDZ",
        city="München",
        state="Bayern",
        type="state_library",
        eastern_rank_score=920,
        western_mss_est=80000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="very_high",
        eastern_note="Cod.copt. ~24 Hs + Pap.copt.; Cod.syr. ~33; Cod.armen. ~30; Cod.aethiop. ~183; Cod.arab. >3100 (christl.-arab. Anteil prüfen); Mandäisch. Orient gesamt ~5300–6750 je Zählung.",
        western_note="Clm u.a. — größter lateinischer Fonds Bayerns; MDZ Massendigitalisierung.",
        holdings_summary="Nationaler Spitzenfonds Orient + Abendland; MDZ Digitalisate.",
        digital="MDZ / BSB DISCOVER! / IIIF api.digitale-sammlungen.de",
        url="https://www.bsb-muenchen.de/sammlungen/orient/ueber-die-sammlung/",
        url2="https://www.digitale-sammlungen.de/",
        qalamos="yes",
        confidence="confirmed",
        verified_sources="BSB Orient About-the-collection; BY_LIBRARIES CSV; sweep_bsb_strong.py hits",
        keep="yes",
    ),
    dict(
        rank=3,
        id="de-ub-tuebingen",
        name_de="Universitätsbibliothek Tübingen",
        name_ar="مكتبة جامعة توبنجن",
        city="Tübingen",
        state="Baden-Württemberg",
        type="university_library",
        eastern_rank_score=780,
        western_mss_est=8000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="very_high",
        eastern_note="~1900 orientalische Hss: Ma XIII Armenisch ~109; Ma IX Äthiopisch ~32; Ma V Aramäisch ~13; Ma VI Arabisch ~383 (christl.-arab. prüfen).",
        western_note="Große europäische Handschriftenbestände + OpenDigi.",
        holdings_summary="Einer der stärksten christl.-orientalischen Uni-Fonds (bes. Armenisch).",
        digital="OpenDigi / Qalamos de_21",
        url="https://uni-tuebingen.de/einrichtungen/universitaetsbibliothek/ueber-uns/bibliotheksbestand/altbestand/",
        url2="",
        qalamos="de_21",
        confidence="confirmed",
        verified_sources="UB Tübingen Altbestand; Qalamos de_21; BW CSV",
        keep="yes",
    ),
    dict(
        rank=4,
        id="de-st-bonifaz-andechs",
        name_de="Stiftsbibliothek Abtei St. Bonifaz München / Kloster Andechs (Sammlung Rehm)",
        name_ar="مكتبة دير القديس بونيفاس / أندكس — مجموعة ريم",
        city="München / Andechs",
        state="Bayern",
        type="monastery_library",
        eastern_rank_score=760,
        western_mss_est=500,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="partial",
        eastern_strength="very_high",
        eastern_note="137 Orient-Objekte: 33 bestätigt christlich-orientalisch (arab. christl., syr./Garšūnī, kopt., äthiop.) — Kauf Kairo 1770–1776 (Arsenius Rehm).",
        western_note="Benediktinerkontext; Orient-Kern ist christl./islamisch gemischt.",
        holdings_summary="Klein aber extrem konzentriert auf Christlichen Orient.",
        digital="KU Eichstätt Digitalisat-Projekt; Qalamos de_m31 Metadaten",
        url="https://www.qalamos.org/content/collection-wrapper.xed?project=de_m31",
        url2="https://www.ku.de/thf/forschung/forschungseinrichtungen/forschungsstelle-christlicher-orient/",
        qalamos="de_m31",
        confidence="confirmed",
        verified_sources="Qalamos St. Bonifaz; KU Eichstätt Andechs-Projekt",
        keep="yes",
    ),
    dict(
        rank=5,
        id="de-sub-hamburg",
        name_de="Staats- und Universitätsbibliothek Hamburg Carl von Ossietzky",
        name_ar="مكتبة الدولة والجامعة هامبورج",
        city="Hamburg",
        state="Hamburg",
        type="state_university_library",
        eastern_rank_score=720,
        western_mss_est=12000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="high",
        eastern_note="~530 Orient-Hss (Cod. orient.) inkl. kopt., syr., äthiop. (Brockelmann 1908). Plus koptische Fragmente Dayr Abū Maqār / Dayr Abū Pšoi (VOHD 43, Six 2017) + arab. Fragmente der Kopten.",
        western_note="Große abendländische Handschriften + Codices in scrinio.",
        holdings_summary="Mittelgroßer Orientfonds mit dokumentierten koptischen Klosterfragmenten.",
        digital="digitalisate.sub.uni-hamburg.de; Qalamos de_18",
        url="https://www.qalamos.org/content/collection-wrapper.xed?project=de_18",
        url2="https://blog.sub.uni-hamburg.de/?p=33562",
        qalamos="de_18",
        confidence="confirmed",
        verified_sources="Qalamos Hamburg; Brockelmann Katalog; VOHD 43 Six",
        keep="yes",
    ),
    dict(
        rank=6,
        id="de-sub-goettingen",
        name_de="Niedersächsische Staats- und Universitätsbibliothek Göttingen (SUB)",
        name_ar="مكتبة ولاية وساكسونيا السفلى وجامعة جوتينجن",
        city="Göttingen",
        state="Niedersachsen",
        type="state_university_library",
        eastern_rank_score=700,
        western_mss_est=15000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="high",
        eastern_note="Cod. Ms. kopt. 11 Codices (+Lagarde/Pietschmann Fragmente, Apophthegmata bohairisch 9./10. Jh.; Tebtynis-Fragmente Cod. Ms. or. var. 40). Äthiopisch 26 Hss. Syrisch vorhanden (z.B. Cod. Ms. syr. 10). Arab. Synaxare.",
        western_note="Historisches Gebäude; große abendländische Bestände; GDZ Digitalisierung.",
        holdings_summary="Starker christl.-orientalischer Schwerpunkt trotz mittlerer Absolutzahlen.",
        digital="GDZ / Qalamos (Teil); Meyer-Katalog 1894",
        url="https://sub.sammlungen.uni-goettingen.de/koptische-handschriften/",
        url2="https://sub.sammlungen.uni-goettingen.de/athiopische-handschriften/",
        qalamos="partial",
        confidence="confirmed",
        verified_sources="SUB Göttingen Sammlungskataloge Koptisch/Äthiopisch; GDZ Orientalia",
        keep="yes",
    ),
    dict(
        rank=7,
        id="de-ub-leipzig",
        name_de="Universitätsbibliothek Leipzig",
        name_ar="مكتبة جامعة لايبزيغ",
        city="Leipzig",
        state="Sachsen",
        type="university_library",
        eastern_rank_score=680,
        western_mss_est=10000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="high",
        eastern_note="~3200–3500 Orient-Hss. Vollers 1906 Katalog hat expliziten Abschnitt II Christliche Literatur (arab./pers., syr., kopt., äthiop./amhar., georg./armen.). Heute ~30 Hss in syr./kopt./äthiop./amhar./georg. + christl.-arab. im islamischen Korpus prüfen.",
        western_note="HSP-Partner; große abendländische Erschließung.",
        holdings_summary="Historisch katalogisierter christl.-orientalischer Block + riesiger islamischer Fonds.",
        digital="Qalamos; HSP; Refaiya Digital",
        url="https://www.ub.uni-leipzig.de/forschungsbibliothek/digitale-sammlungen/orientalische-handschriften",
        url2="https://de.wikipedia.org/wiki/Orientalische_Handschriften_der_Universitätsbibliothek_Leipzig",
        qalamos="yes",
        confidence="confirmed",
        verified_sources="Vollers 1906 TOC; UB Leipzig Orient-Seite; Wikipedia Orient-Hss Leipzig",
        keep="yes",
    ),
    dict(
        rank=8,
        id="de-koeln-orient",
        name_de="Universität zu Köln – Orientalisches Seminar / Max-von-Oppenheim-Stiftung",
        name_ar="جامعة كولونيا — المعهد الشرقي / مؤسسة أوبنهايم",
        city="Köln",
        state="Nordrhein-Westfalen",
        type="institute_library",
        eastern_rank_score=650,
        western_mss_est=0,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="no",
        eastern_strength="high",
        eastern_note="581 Hss gesamt (Oppenheim + Falaturi): Arabisch/Persisch/Osmanisch + Syrisch, Koptisch, Äthiopisch. Christliche Literatur explizit im Sammlungsspektrum; kopt. Palimpsest/Fragmente dokumentiert.",
        western_note="Kein abendländischer Kernfonds am Seminar.",
        holdings_summary="Institutssammlung mit dokumentierten christl.-orientalischen Sprachen.",
        digital="nicht digitalisiert (Qalamos Metadaten)",
        url="https://www.qalamos.org/content/collection-wrapper.xed?project=de_38_414",
        url2="https://max-von-oppenheim.foundation/sammlungen/handschriften/",
        qalamos="de_38_414",
        confidence="confirmed",
        verified_sources="Qalamos Köln Orient; Oppenheim Stiftung Handschriften",
        keep="yes",
    ),
    dict(
        rank=9,
        id="de-ub-freiburg",
        name_de="Universitätsbibliothek Freiburg",
        name_ar="مكتبة جامعة فرايبورغ",
        city="Freiburg im Breisgau",
        state="Baden-Württemberg",
        type="university_library",
        eastern_rank_score=620,
        western_mss_est=5000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="high",
        eastern_note="Bossert: arab./pers./türk. + 32 diverse inkl. koptisch bestätigt. OMAR ~2500 mauretanische Mikrofilme.",
        western_note="Historische Bestände digital; BW sweep OAI Hits.",
        holdings_summary="Koptisch bestätigt; starker Sweep-Nachweis in BW_CHRISTIAN_*.",
        digital="OMAR; Qalamos de_25; OAI",
        url="https://www.ub.uni-freiburg.de/suchen-leihen/freiburger-historische-bestaende-digital/orientalische-handschriften/",
        url2="",
        qalamos="de_25",
        confidence="confirmed",
        verified_sources="UB Freiburg Orient; BW CSV; BW_CHRISTIAN_SUMMARY",
        keep="yes",
    ),
    dict(
        rank=10,
        id="de-wlb-stuttgart",
        name_de="Württembergische Landesbibliothek Stuttgart (WLB)",
        name_ar="مكتبة فورتمبيرغ الإقليمية شتوتغارت",
        city="Stuttgart",
        state="Baden-Württemberg",
        type="state_library",
        eastern_rank_score=580,
        western_mss_est=3000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="medium_high",
        eastern_note="~250 orientalische Hss; kleine äthiop./armen. Bestände (christl. Orient prüfen).",
        western_note="~3000 mittelalterliche Hss; Codices biblici/theol. — westlicher Spitzenfonds BW.",
        holdings_summary="~15000 Hss gesamt; Orient mittel, Abendland sehr stark.",
        digital="Digitale Sammlungen WLB; Qalamos de_24; HSP",
        url="https://www.wlb-stuttgart.de/sammlungen/handschriften-und-nachlaesse",
        url2="",
        qalamos="de_24",
        confidence="confirmed",
        verified_sources="WLB Handschriften; BW CSV",
        keep="yes",
    ),
    dict(
        rank=11,
        id="de-ub-heidelberg",
        name_de="Universitätsbibliothek Heidelberg – Codices Heidelbergenses Orientales",
        name_ar="مكتبة جامعة هايدلبرغ — المخطوطات الشرقية",
        city="Heidelberg",
        state="Baden-Württemberg",
        type="university_library",
        eastern_rank_score=560,
        western_mss_est=4000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="medium_high",
        eastern_note="526 Cod. Heid. Orient.: Arabisch, Osmanisch, Persisch, Hebräisch, Samaritanisch, Syrisch, Äthiopisch, Koptisch u.a.",
        western_note="Palatina / lateinische Bestände; illustrierte Hss.",
        holdings_summary="Sprachenmix inkl. christl.-orientalisch; Qalamos seit 2022.",
        digital="teilweise / on demand; Qalamos",
        url="https://www.ub.uni-heidelberg.de/de/service/nutzung/historische-sammlungen/sammlungen/codicesorientales",
        url2="",
        qalamos="yes",
        confidence="confirmed",
        verified_sources="UB Heidelberg Codices Orientales EN/DE Seiten",
        keep="yes",
    ),
    dict(
        rank=12,
        id="de-fb-gotha",
        name_de="Forschungsbibliothek Gotha (Universität Erfurt)",
        name_ar="مكتبة أبحاث جوتا",
        city="Gotha",
        state="Thüringen",
        type="research_library",
        eastern_rank_score=540,
        western_mss_est=3000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="medium_high",
        eastern_note="~3500 Orient-Hss (3. größte DE). Arabisch >2900 inkl. christlich-theologische Schriften. Plus Syrisch, Armenisch, Äthiopisch (~8+), Samaritanisch u.a. (Pertsch Anhänge).",
        western_note="Herzogliche abendländische Handschriften separat.",
        holdings_summary="Riesiger Orientfonds; christl. Anteil gemischt/selektiv aber belegt.",
        digital="Digitale Historische Bibliothek; Qalamos",
        url="https://www.uni-erfurt.de/forschungsbibliothek-gotha/sammlungen/orientalia",
        url2="https://www.uni-erfurt.de/forschungsbibliothek-gotha/sammlungen/orientalia/weitere-orientalische-handschriften",
        qalamos="yes",
        confidence="confirmed",
        verified_sources="FB Gotha Orientalia Seiten; Pertsch Kataloge",
        keep="yes",
    ),
    dict(
        rank=13,
        id="de-ub-erlangen",
        name_de="Universitätsbibliothek Erlangen-Nürnberg",
        name_ar="مكتبة جامعة إرلانجن-نورنبرج",
        city="Erlangen",
        state="Bayern",
        type="university_library",
        eastern_rank_score=500,
        western_mss_est=2400,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="medium_high",
        eastern_note="72 Orient-Hss: Arabisch, Osmanisch, Äthiopisch, Armenisch, Syrisch, Persisch…",
        western_note="~2400 Handschriften insgesamt.",
        holdings_summary="Kompakter Orientfonds mit christl.-orientalischen Sprachen.",
        digital="teilweise; Qalamos de_29",
        url="https://www.ub.fau.de/",
        url2="https://mymssportal.dl.uni-leipzig.de/content/collection-wrapper.xed?project=de_29",
        qalamos="de_29",
        confidence="confirmed",
        verified_sources="BY CSV; Qalamos de_29",
        keep="yes",
    ),
    dict(
        rank=14,
        id="de-slub-dresden",
        name_de="Sächsische Landesbibliothek – Staats- und Universitätsbibliothek Dresden (SLUB)",
        name_ar="مكتبة ساكسونيا SLUB درسدن",
        city="Dresden",
        state="Sachsen",
        type="state_university_library",
        eastern_rank_score=420,
        western_mss_est=700,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="~1000 Orient-Hss; davon äthiopisch 4 + koptisch 1 explizit; islamisch 448. Christl. Orient klein aber dokumentiert.",
        western_note="~700 mittelalterliche abendländische Hss.",
        holdings_summary="Orient groß (meist islamisch/tibetisch); christl.-orient. Einzelstücke.",
        digital="Digitale Sammlungen SLUB; Qalamos de_14",
        url="https://www.slub-dresden.de/entdecken/handschriften/orientalische-handschriften",
        url2="https://www.qalamos.org/content/collection-wrapper.xed?project=de_14",
        qalamos="de_14",
        confidence="confirmed",
        verified_sources="SLUB Orientalische Handschriften Seite",
        keep="yes",
    ),
    dict(
        rank=15,
        id="de-hab-wolfenbuettel",
        name_de="Herzog August Bibliothek Wolfenbüttel (HAB)",
        name_ar="مكتبة الدوق أغسطس فولفنبوتل",
        city="Wolfenbüttel",
        state="Niedersachsen",
        type="research_library",
        eastern_rank_score=400,
        western_mss_est=12000,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="Ebert 1831: 142 Orient-Nummern inkl. 3 syrisch. Berühmt: syrisches Tetraevangelium Cod. Guelf. 3.1.300 Aug. 2° (634 n.Chr.). Plus arab. Lutherkatechismus 1717.",
        western_note="~12000 Hss / ~2800 mittelalterlich; griechisch >100 (3. Platz DE); HSP-Partner.",
        holdings_summary="Weltklasse Abendland + einzelne Spitzenstücke christl. Orient.",
        digital="HAB Handschriftendatenbank / diglib.hab.de",
        url="https://www.hab.de/handschriften/",
        url2="https://diglib.hab.de/?db=mss&id=3-1-300-aug-2f&list=ms",
        qalamos="partial",
        confidence="confirmed",
        verified_sources="HAB Handschriftenseite; diglib Syriac Evangeliar",
        keep="yes",
    ),
    dict(
        rank=16,
        id="de-hlb-fulda",
        name_de="Hochschul- und Landesbibliothek Fulda",
        name_ar="مكتبة الولاية والجامعة فولدا",
        city="Fulda",
        state="Hessen",
        type="state_library",
        eastern_rank_score=380,
        western_mss_est=850,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="24 Orient-Hss: Hebräisch Mehrheit + Arabisch, Koptisch, Armenisch, Osmanisch. Voll digitalisiert (FulDig). Historischer Bezug Sammlung Rehm/Frauenberg.",
        western_note="~850 mittelalterliche/frühneuzeitliche Hss; theologische Provenienzen.",
        holdings_summary="Kleiner Orient mit kopt./armen.; starker christl.-westlicher Fonds.",
        digital="FulDig vollständig für Orient",
        url="https://www.qalamos.org/content/collection-wrapper.xed?project=de_66",
        url2="",
        qalamos="de_66",
        confidence="confirmed",
        verified_sources="Qalamos Fulda",
        keep="yes",
    ),
    dict(
        rank=17,
        id="de-oki-wuerzburg",
        name_de="Ostkirchliches Institut Würzburg (OKI)",
        name_ar="معهد كنائس الشرق — فورتسبورغ",
        city="Würzburg",
        state="Bayern",
        type="special_institute_library",
        eastern_rank_score=360,
        western_mss_est=0,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="no",
        eastern_strength="high_research",
        eastern_note="Spezialbibliothek Christlicher Osten >30000 Bände + 250 Periodika. Primär Druckwerke/Forschung; Handschriftenfonds begrenzt aber bibliographischer Schlüsselknoten.",
        western_note="",
        holdings_summary="Forschungsknoten Christlicher Orient (nicht MSS-Depot erster Ordnung).",
        digital="über BVB / Gateway Bayern",
        url="https://www.ku.de/thf/theologie-des-christlichen-ostens/eastern-christian-studies-online-campus/library/bibliotheksbestand-im-bibliotheksverbund-bayern",
        url2="",
        qalamos="no",
        confidence="confirmed",
        verified_sources="KU OKI Bibliotheksseite",
        keep="yes",
    ),
    dict(
        rank=18,
        id="de-ku-eichstaett-fco",
        name_de="Forschungsstelle Christlicher Orient – KU Eichstätt-Ingolstadt",
        name_ar="مركز بحوث الشرق المسيحي — أيخشتات",
        city="Eichstätt",
        state="Bayern",
        type="research_centre",
        eastern_rank_score=350,
        western_mss_est=0,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="no",
        eastern_strength="high_research",
        eastern_note="Katalogisierung/Digitalisierung Andechs/St.Bonifaz christl.-orient. Hss; SYRUM u.a. Projekte. Kein großer eigener Fonds.",
        western_note="",
        holdings_summary="Erschließungs- und Digitalisierungszentrum.",
        digital="Projekt-Digitalisate Andechs",
        url="https://www.ku.de/thf/forschung/forschungseinrichtungen/forschungsstelle-christlicher-orient/",
        url2="",
        qalamos="partner",
        confidence="confirmed",
        verified_sources="KU Forschungsstelle",
        keep="yes",
    ),
    # --- Tier A: confirmed / strong western Christian + smaller eastern ---
    dict(
        rank=19,
        id="de-blb-karlsruhe",
        name_de="Badische Landesbibliothek Karlsruhe (BLB)",
        name_ar="مكتبة بادن كارلسروه",
        city="Karlsruhe",
        state="Baden-Württemberg",
        type="state_library",
        eastern_rank_score=220,
        western_mss_est=4000,
        christian_general="yes",
        eastern_christian="low",
        western_christian="yes",
        eastern_strength="low",
        eastern_note="~34–36 Orient-Nummern (meist islamisch/Beute); christl. Orient schwach.",
        western_note="Großer abendländischer Handschriftenfonds; OAI sweep in BW.",
        holdings_summary="West stark; Orient klein.",
        digital="Digitalisierung 2022/23; Qalamos",
        url="https://www.blb-karlsruhe.de/blblog/artikel/sammlung-orientalischer-handschriften",
        url2="",
        qalamos="yes",
        confidence="confirmed",
        verified_sources="BLB Blog Orient; BW sweep",
        keep="yes",
    ),
    dict(
        rank=20,
        id="de-ub-wuerzburg",
        name_de="Universitätsbibliothek Würzburg",
        name_ar="مكتبة جامعة فورتسبورغ",
        city="Würzburg",
        state="Bayern",
        type="university_library",
        eastern_rank_score=260,
        western_mss_est=3000,
        christian_general="yes",
        eastern_christian="partial",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="Oriens Christianus Index: kopt. Papyrus/Hs (M.p.th.fol.69, Pap.3) belegt.",
        western_note="Starke theologische/mittelalterliche Bestände; Nähe OKI.",
        holdings_summary="Einzelstücke christl. Orient + westlicher Uni-Fonds.",
        digital="teilweise",
        url="https://www.bibliothek.uni-wuerzburg.de/",
        url2="http://www.oriens-christianus.de/handschriften.html",
        qalamos="partial",
        confidence="confirmed",
        verified_sources="Oriens Christianus Handschriften-Index; BY CSV",
        keep="yes",
    ),
    dict(
        rank=21,
        id="de-sustb-augsburg",
        name_de="Staats- und Stadtbibliothek Augsburg",
        name_ar="مكتبة ولاية ومدينة آوغسبورغ",
        city="Augsburg",
        state="Bayern",
        type="state_city_library",
        eastern_rank_score=180,
        western_mss_est=4000,
        christian_general="yes",
        eastern_christian="low",
        western_christian="yes",
        eastern_strength="low",
        eastern_note="Cod Or 1–8 (u.a. persisch) — Orient begrenzt.",
        western_note="~1000 mittelalterliche Hss aus Klöstern (Ulrich und Afra u.a.).",
        holdings_summary="West christlich stark; Orient klein.",
        digital="Kataloge + Cimelien",
        url="https://www.sustb-augsburg.de/sammlungen/handschriften/",
        url2="",
        qalamos="partial",
        confidence="confirmed",
        verified_sources="SuStB Augsburg Handschriften",
        keep="yes",
    ),
    dict(
        rank=22,
        id="de-sb-regensburg",
        name_de="Staatliche Bibliothek Regensburg",
        name_ar="المكتبة الحكومية ريغنسبورغ",
        city="Regensburg",
        state="Bayern",
        type="state_library",
        eastern_rank_score=80,
        western_mss_est=1000,
        christian_general="yes",
        eastern_christian="no",
        western_christian="yes",
        eastern_strength="none",
        eastern_note="Kein großer Orientfonds bestätigt.",
        western_note=">1000 Hss/Autographen; liturgisch-christlich (Graduale, Antiphonale).",
        holdings_summary="Westlich-liturgisch stark.",
        digital="Listen/PDF",
        url="https://www.staatliche-bibliothek-regensburg.de/",
        url2="",
        qalamos="no",
        confidence="confirmed",
        verified_sources="SB Regensburg Handschriftenlisten",
        keep="yes",
    ),
    dict(
        rank=23,
        id="de-ub-regensburg",
        name_de="Universitätsbibliothek Regensburg",
        name_ar="مكتبة جامعة ريغنسبورغ",
        city="Regensburg",
        state="Bayern",
        type="university_library",
        eastern_rank_score=240,
        western_mss_est=1500,
        christian_general="yes",
        eastern_christian="partial",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="Sammelschwerpunkt Byzanz / Ost- und Südosteuropa; slawisch-kirchliche Drucke; Leibniz-IOS Anbindung.",
        western_note="Akademischer christlicher Fonds.",
        holdings_summary="Ostchristlich-byzantinischer Forschungsschwerpunkt.",
        digital="OPAC / Gateway Bayern",
        url="https://www.uni-regensburg.de/bibliothek/",
        url2="",
        qalamos="no",
        confidence="strong",
        verified_sources="KU BVB Christlicher Osten; BY CSV",
        keep="yes",
    ),
    dict(
        rank=24,
        id="de-ub-bamberg",
        name_de="Universitätsbibliothek Bamberg / Staatsbibliothek Bamberg (Netz)",
        name_ar="مكتبة جامعة/ولاية بامبرج",
        city="Bamberg",
        state="Bayern",
        type="university_state_library",
        eastern_rank_score=200,
        western_mss_est=5000,
        christian_general="yes",
        eastern_christian="partial",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="Historische Orientalistik/Rezeption Christlicher Orient; detaillierter Orient-Hs-Bestand zu prüfen.",
        western_note="Bedeutende theologische/liturgische Codices (Bamberg historisch).",
        holdings_summary="Westlich bedeutend; Orient prüfen.",
        digital="teilweise",
        url="https://www.uni-bamberg.de/ub/",
        url2="",
        qalamos="partial",
        confidence="strong",
        verified_sources="KU BVB; HSP Bamberg",
        keep="yes",
    ),
    dict(
        rank=25,
        id="de-dioezesan-rottenburg",
        name_de="Diözesanbibliothek Rottenburg",
        name_ar="مكتبة الأبرشية روتنبرج",
        city="Rottenburg am Neckar",
        state="Baden-Württemberg",
        type="diocesan_library",
        eastern_rank_score=40,
        western_mss_est=200,
        christian_general="yes",
        eastern_christian="no",
        western_christian="yes",
        eastern_strength="none",
        eastern_note="Kein kopt./syr. Nachweis.",
        western_note="Mittelalterliche lateinische Hss (Predigten, Vitae Patrum dt. Hs.11…).",
        holdings_summary="Kirchlich-westlich.",
        digital="Katalog + PDF-Liste",
        url="https://bibliothek.drs.de/bestand.html",
        url2="",
        qalamos="no",
        confidence="confirmed",
        verified_sources="DRS Bestand Handschriften.pdf",
        keep="yes",
    ),
    dict(
        rank=26,
        id="de-ub-marburg",
        name_de="Universitätsbibliothek Marburg",
        name_ar="مكتبة جامعة ماربورج",
        city="Marburg",
        state="Hessen",
        type="university_library",
        eastern_rank_score=210,
        western_mss_est=2000,
        christian_general="yes",
        eastern_christian="partial",
        western_christian="yes",
        eastern_strength="low_medium",
        eastern_note="44 Orient-Hss/Fragmente; mehrheitlich arab.; inkl. syrische Hs 20. Jh.",
        western_note="Historische Bestände Uni Marburg.",
        holdings_summary="Kleiner Orient inkl. Syrisch.",
        digital="in progress; Qalamos de_4",
        url="https://www.qalamos.org/content/collection-wrapper.xed?project=de_4",
        url2="https://www.uni-marburg.de/de/ub/forschen/historische-bestaende-1/historische-bestaende/handschriften-und-nachlaesse",
        qalamos="de_4",
        confidence="confirmed",
        verified_sources="Qalamos Marburg",
        keep="yes",
    ),
    dict(
        rank=27,
        id="de-usb-koeln-fragmente",
        name_de="Universitäts- und Stadtbibliothek Köln – Fragmente-Portal",
        name_ar="مكتبة جامعة ومدينة كولونيا — بوابة الشذرات",
        city="Köln",
        state="Nordrhein-Westfalen",
        type="university_city_library",
        eastern_rank_score=190,
        western_mss_est=600,
        christian_general="yes",
        eastern_christian="partial",
        western_christian="yes",
        eastern_strength="low_medium",
        eastern_note="Lose Fragmente inkl. koptische Gruppe (Inventar S.70); Mehrheit lateinisch-liturgisch/theologisch.",
        western_note="~600 lose Fragmente; Klosterlandschaft Köln.",
        holdings_summary="Westlich-liturgische Fragmente + kopt. Einzelgruppe.",
        digital="Fragmente-Portal digitalisiert",
        url="https://ub.uni-koeln.de/sammlungen-und-schwerpunkte/koelner-fragmente-portal",
        url2="",
        qalamos="no",
        confidence="confirmed",
        verified_sources="USB Köln Fragmente-Portal Inventar",
        keep="yes",
    ),
    dict(
        rank=28,
        id="de-smak-muenchen",
        name_de="Staatliches Museum Ägyptischer Kunst München (SMAK)",
        name_ar="متحف الفن المصري ميونيخ",
        city="München",
        state="Bayern",
        type="museum",
        eastern_rank_score=230,
        western_mss_est=0,
        christian_general="partial",
        eastern_christian="partial",
        western_christian="no",
        eastern_strength="medium",
        eastern_note="Ägyptisch/koptische Objekte; Handschriftenfonds separat prüfen (mehr Artefakt als Bibliothek).",
        western_note="",
        holdings_summary="Museum — koptisch-christliche Objekte möglich.",
        digital="teilweise Ausstellung",
        url="https://smaek.de/",
        url2="",
        qalamos="no",
        confidence="investigate",
        verified_sources="SMAK Website; BY CSV",
        keep="investigate",
    ),
    dict(
        rank=29,
        id="de-ulb-halle",
        name_de="Universitäts- und Landesbibliothek Sachsen-Anhalt Halle",
        name_ar="مكتبة جامعة وولاية هاله",
        city="Halle (Saale)",
        state="Sachsen-Anhalt",
        type="university_state_library",
        eastern_rank_score=280,
        western_mss_est=5000,
        christian_general="yes",
        eastern_christian="probable",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="Historische Orientalistik Halle-Wittenberg; Orient-Hss in HSP/Qalamos prüfen (Bibliotheca Orientalis Tradition).",
        western_note="Große theologische/reformationsgeschichtliche Bestände.",
        holdings_summary="West christlich stark; Orient wahrscheinlich.",
        digital="HSP / Digitale Sammlungen",
        url="https://bibliothek.uni-halle.de/",
        url2="",
        qalamos="probable",
        confidence="strong",
        verified_sources="HSP Liste Halle; historische Orientalistik",
        keep="yes",
    ),
    dict(
        rank=30,
        id="de-ulb-jena",
        name_de="Thüringer Universitäts- und Landesbibliothek Jena (ThULB)",
        name_ar="مكتبة تورينجن الجامعية يينا",
        city="Jena",
        state="Thüringen",
        type="university_state_library",
        eastern_rank_score=270,
        western_mss_est=4000,
        christian_general="yes",
        eastern_christian="probable",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="KOHD-Arbeitsstelle Arabische Handschriften Jena; Katalogisierungspartner. Eigene Orient-Hss + westliche theologische Fonds.",
        western_note="Universitäre Handschriften; HSP.",
        holdings_summary="KOHD-Knoten; christl.-arab. Nachweis über Katalogarbeit.",
        digital="HSP / Digitale Bibliothek ThULB",
        url="https://www.thulb.uni-jena.de/",
        url2="",
        qalamos="partner",
        confidence="strong",
        verified_sources="HSP Jena; KOHD Jena Arbeitsstelle Erwähnungen",
        keep="yes",
    ),
    dict(
        rank=31,
        id="de-ulb-duesseldorf",
        name_de="Universitäts- und Landesbibliothek Düsseldorf",
        name_ar="مكتبة جامعة وولاية دوسلدورف",
        city="Düsseldorf",
        state="Nordrhein-Westfalen",
        type="university_state_library",
        eastern_rank_score=160,
        western_mss_est=3000,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP-Bestand; Orient-Anteil separat prüfen.",
        western_note="Mittelalterliche Handschriften nachgewiesen im HSP.",
        holdings_summary="Westlich im HSP; Orient offen.",
        digital="HSP",
        url="https://www.ulb.hhu.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Düsseldorf",
        keep="investigate",
    ),
    dict(
        rank=32,
        id="de-ulb-bonn",
        name_de="Universitäts- und Landesbibliothek Bonn",
        name_ar="مكتبة جامعة وولاية بون",
        city="Bonn",
        state="Nordrhein-Westfalen",
        type="university_state_library",
        eastern_rank_score=170,
        western_mss_est=2500,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="Historische Orientalistik Bonn; Orient-Hss prüfen.",
        western_note="HSP-Bestand.",
        holdings_summary="Westlich belegt; Orient prüfen.",
        digital="HSP",
        url="https://www.ulb.uni-bonn.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Bonn",
        keep="investigate",
    ),
    dict(
        rank=33,
        id="de-ulb-muenster",
        name_de="Universitäts- und Landesbibliothek Münster",
        name_ar="مكتبة جامعة وولاية مونستر",
        city="Münster",
        state="Nordrhein-Westfalen",
        type="university_state_library",
        eastern_rank_score=165,
        western_mss_est=2500,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="Theologische Fakultät stark; Orient prüfen.",
        western_note="HSP-Bestand.",
        holdings_summary="Westlich/theologisch; Orient prüfen.",
        digital="HSP",
        url="https://www.ulb.uni-muenster.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Münster",
        keep="investigate",
    ),
    dict(
        rank=34,
        id="de-ub-frankfurt",
        name_de="Universitätsbibliothek Johann Christian Senckenberg Frankfurt am Main",
        name_ar="مكتبة جامعة فرانكفورت",
        city="Frankfurt am Main",
        state="Hessen",
        type="university_library",
        eastern_rank_score=250,
        western_mss_est=4000,
        christian_general="yes",
        eastern_christian="probable",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="Große historische Sammlungen; hebräisch stark; Orient/christl. Orient in Qalamos/HSP prüfen.",
        western_note="Bedeutende abendländische Hss.",
        holdings_summary="Große Uni-Bibliothek; Orient wahrscheinlich.",
        digital="HSP / Digitale Sammlungen",
        url="https://www.ub.uni-frankfurt.de/",
        url2="",
        qalamos="probable",
        confidence="strong",
        verified_sources="HSP Frankfurt",
        keep="yes",
    ),
    dict(
        rank=35,
        id="de-ulb-darmstadt",
        name_de="Universitäts- und Landesbibliothek Darmstadt",
        name_ar="مكتبة جامعة وولاية دارمشتات",
        city="Darmstadt",
        state="Hessen",
        type="university_state_library",
        eastern_rank_score=175,
        western_mss_est=3000,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP-Bestand; Orient prüfen.",
        western_note="Historische Handschriften.",
        holdings_summary="Westlich im HSP.",
        digital="HSP",
        url="https://www.ulb.tu-darmstadt.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Darmstadt",
        keep="investigate",
    ),
    dict(
        rank=36,
        id="de-hlb-wiesbaden",
        name_de="Hessische Landesbibliothek Wiesbaden",
        name_ar="مكتبة هسن فيسبادن",
        city="Wiesbaden",
        state="Hessen",
        type="state_library",
        eastern_rank_score=140,
        western_mss_est=2000,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP-Bestand.",
        western_note="Landesbibliothek — christl.-westliche Hss wahrscheinlich.",
        holdings_summary="Westlich wahrscheinlich.",
        digital="HSP",
        url="https://hlb.hessen.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Wiesbaden",
        keep="investigate",
    ),
    dict(
        rank=37,
        id="de-ub-kassel",
        name_de="Universitätsbibliothek Kassel – Landesbibliothek und Murhardsche Bibliothek",
        name_ar="مكتبة جامعة كاسل / مورهارد",
        city="Kassel",
        state="Hessen",
        type="university_state_library",
        eastern_rank_score=155,
        western_mss_est=2500,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP; historische Hof/Landesbestände.",
        western_note="Christlich-westliche Hss wahrscheinlich.",
        holdings_summary="Westlich im HSP.",
        digital="HSP",
        url="https://www.uni-kassel.de/ub/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Kassel",
        keep="investigate",
    ),
    dict(
        rank=38,
        id="de-stb-mainz",
        name_de="Wissenschaftliche Stadtbibliothek Mainz",
        name_ar="المكتبة العلمية مدينة ماينز",
        city="Mainz",
        state="Rheinland-Pfalz",
        type="city_library",
        eastern_rank_score=90,
        western_mss_est=1300,
        christian_general="yes",
        eastern_christian="low",
        western_christian="yes",
        eastern_strength="low",
        eastern_note="7 Orient-Hss (meist Korane/islamisch aus Buda-Beute) — kaum christl. Orient. KOHD Jena erschlossen.",
        western_note="~1300 Hss; Kartause Mainz theologisch stark.",
        holdings_summary="West christlich stark; Orient islamisch-klein.",
        digital="teilweise; KOHD",
        url="https://de.wikipedia.org/wiki/Stadtbibliothek_Mainz",
        url2="",
        qalamos="partial",
        confidence="confirmed",
        verified_sources="Wikipedia Mainz; Bibliotheksdienst 2019 KOHD",
        keep="yes",
    ),
    dict(
        rank=39,
        id="de-stb-trier",
        name_de="Stadtbibliothek und Stadtarchiv Trier",
        name_ar="مكتبة وأرشيف مدينة ترير",
        city="Trier",
        state="Rheinland-Pfalz",
        type="city_library_archive",
        eastern_rank_score=70,
        western_mss_est=2500,
        christian_general="yes",
        eastern_christian="no",
        western_christian="yes",
        eastern_strength="none",
        eastern_note="Kein Orient-Schwerpunkt bekannt.",
        western_note="Bedeutende mittelalterliche christliche Handschriften (Trier Tradition).",
        holdings_summary="Westchristlich historisch wichtig.",
        digital="HSP",
        url="https://www.stadtbibliothek-trier.de/",
        url2="",
        qalamos="no",
        confidence="strong",
        verified_sources="HSP Trier",
        keep="yes",
    ),
    dict(
        rank=40,
        id="de-haab-weimar",
        name_de="Herzogin Anna Amalia Bibliothek Weimar",
        name_ar="مكتبة الدوقة آنا أماليا فايمار",
        city="Weimar",
        state="Thüringen",
        type="research_library",
        eastern_rank_score=100,
        western_mss_est=3000,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="Orient-Anteil prüfen.",
        western_note="Bedeutende historische Handschriften; HSP.",
        holdings_summary="Westlich bedeutend.",
        digital="HSP / Digitale Sammlungen",
        url="https://www.klassik-stiftung.de/herzogin-anna-amalia-bibliothek/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Weimar",
        keep="investigate",
    ),
    dict(
        rank=41,
        id="de-sub-bremen",
        name_de="Staats- und Universitätsbibliothek Bremen",
        name_ar="مكتبة الدولة والجامعة بريمن",
        city="Bremen",
        state="Bremen",
        type="state_university_library",
        eastern_rank_score=120,
        western_mss_est=1500,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP; Orient prüfen.",
        western_note="Historische Hss.",
        holdings_summary="Westlich im HSP.",
        digital="HSP",
        url="https://www.suub.uni-bremen.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Bremen",
        keep="investigate",
    ),
    dict(
        rank=42,
        id="de-ub-rostock",
        name_de="Universitätsbibliothek Rostock",
        name_ar="مكتبة جامعة روستوك",
        city="Rostock",
        state="Mecklenburg-Vorpommern",
        type="university_library",
        eastern_rank_score=130,
        western_mss_est=2000,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP; Orient prüfen.",
        western_note="Historische Universitätsbibliothek.",
        holdings_summary="Westlich im HSP.",
        digital="HSP",
        url="https://www.ub.uni-rostock.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Rostock",
        keep="investigate",
    ),
    dict(
        rank=43,
        id="de-ub-greifswald",
        name_de="Universitätsbibliothek Greifswald / Geistliches Ministerium",
        name_ar="مكتبة جامعة جرايفسفالد / الوزارة الكنسية",
        city="Greifswald",
        state="Mecklenburg-Vorpommern",
        type="university_church_library",
        eastern_rank_score=110,
        western_mss_est=1500,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="Kirchenbibliothek Geistliches Ministerium — christlich; Orient unklar.",
        western_note="HSP-Bestände UB + Geistl. Ministerium.",
        holdings_summary="Westchristlich regional.",
        digital="HSP",
        url="https://www.ub.uni-greifswald.de/",
        url2="",
        qalamos="no",
        confidence="investigate",
        verified_sources="HSP Greifswald",
        keep="investigate",
    ),
    dict(
        rank=44,
        id="de-stb-luebeck",
        name_de="Stadtbibliothek Lübeck",
        name_ar="مكتبة مدينة لوبيك",
        city="Lübeck",
        state="Schleswig-Holstein",
        type="city_library",
        eastern_rank_score=95,
        western_mss_est=2000,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP; Orient prüfen.",
        western_note="Hansestadt — liturgisch-christliche Hss wahrscheinlich.",
        holdings_summary="Westlich im HSP.",
        digital="HSP",
        url="https://www.stabi-luebeck.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Lübeck",
        keep="investigate",
    ),
    dict(
        rank=45,
        id="de-ub-kiel",
        name_de="Universitätsbibliothek Kiel",
        name_ar="مكتبة جامعة كيل",
        city="Kiel",
        state="Schleswig-Holstein",
        type="university_library",
        eastern_rank_score=105,
        western_mss_est=1500,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP; Orient prüfen.",
        western_note="Historische Bestände.",
        holdings_summary="Westlich im HSP.",
        digital="HSP",
        url="https://www.ub.uni-kiel.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Kiel",
        keep="investigate",
    ),
    dict(
        rank=46,
        id="de-dombibl-hildesheim",
        name_de="Dombibliothek / Domschatz Hildesheim",
        name_ar="مكتبة وكوزينة الكاتدرائية هيلدسهايم",
        city="Hildesheim",
        state="Niedersachsen",
        type="cathedral_library",
        eastern_rank_score=60,
        western_mss_est=800,
        christian_general="yes",
        eastern_christian="no",
        western_christian="yes",
        eastern_strength="none",
        eastern_note="Kein Orient-Schwerpunkt.",
        western_note="Hochmittelalterliche christliche Codices / Domschatz.",
        holdings_summary="Westchristlich kunsthistorisch bedeutend.",
        digital="HSP / Museum",
        url="https://www.dombibliothek-hildesheim.de/",
        url2="",
        qalamos="no",
        confidence="strong",
        verified_sources="HSP Hildesheim",
        keep="yes",
    ),
    dict(
        rank=47,
        id="de-gnm-nuernberg",
        name_de="Germanisches Nationalmuseum Nürnberg – Bibliothek",
        name_ar="المتحف الوطني الجرماني نورنبرج",
        city="Nürnberg",
        state="Bayern",
        type="museum_library",
        eastern_rank_score=50,
        western_mss_est=3000,
        christian_general="yes",
        eastern_christian="no",
        western_christian="yes",
        eastern_strength="none",
        eastern_note="Kein Orient-Kern.",
        western_note="Lateinische/deutsche mittelalterliche Hss (Hilg/Kurras Kataloge) — religiös-christlich stark.",
        holdings_summary="Westchristlich/kulturhistorisch.",
        digital="HSP",
        url="https://www.gnm.de/",
        url2="",
        qalamos="no",
        confidence="confirmed",
        verified_sources="HSP GNM Kataloge",
        keep="yes",
    ),
    dict(
        rank=48,
        id="de-stb-nuernberg",
        name_de="Stadtbibliothek Nürnberg",
        name_ar="مكتبة مدينة نورنبرج",
        city="Nürnberg",
        state="Bayern",
        type="city_library",
        eastern_rank_score=55,
        western_mss_est=2000,
        christian_general="yes",
        eastern_christian="investigate",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP; Orient unklar.",
        western_note="Bibel/Liturgica Kataloge (Neske).",
        holdings_summary="Westchristlich.",
        digital="HSP",
        url="https://www.nuernberg.de/internet/stadtbibliothek/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Nürnberg Stadtbibliothek",
        keep="investigate",
    ),
    dict(
        rank=49,
        id="de-ub-muenchen",
        name_de="Universitätsbibliothek München",
        name_ar="مكتبة جامعة ميونيخ",
        city="München",
        state="Bayern",
        type="university_library",
        eastern_rank_score=200,
        western_mss_est=3000,
        christian_general="yes",
        eastern_christian="probable",
        western_christian="yes",
        eastern_strength="medium",
        eastern_note="HSP; Nähe BSB — eigener Orient prüfen.",
        western_note="Universitäre Handschriften.",
        holdings_summary="Westlich; Orient prüfen.",
        digital="HSP",
        url="https://www.ub.uni-muenchen.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP München UB",
        keep="investigate",
    ),
    dict(
        rank=50,
        id="de-domstift-bautzen",
        name_de="Domstiftsbibliothek Bautzen",
        name_ar="مكتبة كاتدرائية باوتسن",
        city="Bautzen",
        state="Sachsen",
        type="cathedral_library",
        eastern_rank_score=45,
        western_mss_est=500,
        christian_general="yes",
        eastern_christian="no",
        western_christian="yes",
        eastern_strength="none",
        eastern_note="",
        western_note="Kirchliche Handschriften; HSP.",
        holdings_summary="Westchristlich regional.",
        digital="HSP",
        url="",
        url2="",
        qalamos="no",
        confidence="investigate",
        verified_sources="HSP Bautzen",
        keep="investigate",
    ),
    # Portals / meta (ranked lower as not physical depots, but essential)
    dict(
        rank=51,
        id="de-portal-qalamos",
        name_de="Qalamos – Portal orientalischer Handschriften in Deutschland",
        name_ar="قالاموس — بوابة المخطوطات الشرقية في ألمانيا",
        city="national",
        state="DE (national)",
        type="portal",
        eastern_rank_score=990,
        western_mss_est=0,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="no",
        eastern_strength="meta",
        eastern_note="Nationales Nachweisportal asiat./afrik. Schrifttraditionen; Partner SBB/BSB/Gotha/Leipzig u.a. Pflicht-Suchschnittstelle für Christlichen Orient.",
        western_note="",
        holdings_summary="Metaportal — kein Depot.",
        digital="https://www.qalamos.net / qalamos.org",
        url="https://www.qalamos.net/",
        url2="https://www.qalamos.org/",
        qalamos="self",
        confidence="confirmed",
        verified_sources="Qalamos Projekt / SBB Orient-Digital",
        keep="yes",
    ),
    dict(
        rank=52,
        id="de-portal-hsp",
        name_de="Handschriftenportal (HSP)",
        name_ar="بوابة المخطوطات الألمانية HSP",
        city="national",
        state="DE (national)",
        type="portal",
        eastern_rank_score=300,
        western_mss_est=157000,
        christian_general="yes",
        eastern_christian="partial",
        western_christian="yes",
        eastern_strength="meta",
        eastern_note="Primär abendländische Buchhandschriften (~157000 Objekte, ~250 Einrichtungen). Orient ergänzend; mit Qalamos kombinieren.",
        western_note="Zentraler Nachweis christlich-westlicher Hss DE.",
        holdings_summary="Metaportal Abendland.",
        digital="https://handschriftenportal.de/",
        url="https://handschriftenportal.de/",
        url2="",
        qalamos="related",
        confidence="confirmed",
        verified_sources="HSP Home; SBB HSP Seite",
        keep="yes",
    ),
    dict(
        rank=53,
        id="de-portal-ddb",
        name_de="Deutsche Digitale Bibliothek (DDB) / Europeana DE",
        name_ar="المكتبة الرقمية الألمانية / يوروبانا",
        city="national",
        state="DE (national)",
        type="portal",
        eastern_rank_score=500,
        western_mss_est=0,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="meta",
        eastern_note="API-Suche für Digitalisate (wichtig wenn MDZ Anubis-blockiert). BSB-Harvest-Pfad bewährt.",
        western_note="Breite christliche Digitalisate.",
        holdings_summary="Aggregator.",
        digital="API + Web",
        url="https://www.deutsche-digitale-bibliothek.de/",
        url2="https://www.europeana.eu/",
        qalamos="related",
        confidence="confirmed",
        verified_sources="docs/solutions/mdz-anubis; sweep_bsb_strong.py",
        keep="yes",
    ),
    dict(
        rank=54,
        id="de-portal-bvb",
        name_de="BibliotheksVerbund Bayern (BVB) / Gateway Bayern",
        name_ar="اتحاد مكتبات بافاريا",
        city="Bayern (Verbund)",
        state="Bayern",
        type="consortium_portal",
        eastern_rank_score=320,
        western_mss_est=0,
        christian_general="yes",
        eastern_christian="yes",
        western_christian="yes",
        eastern_strength="meta",
        eastern_note="Fernleihe/Metasuche; KU nennt BVB als riesigen Knoten Christlicher Osten (Druckliteratur).",
        western_note="Gesamtes bayerisches Netzwerk.",
        holdings_summary="Metaportal Bayern.",
        digital="Gateway Bayern",
        url="https://www.gateway-bayern.de/",
        url2="",
        qalamos="no",
        confidence="confirmed",
        verified_sources="KU Eastern Christian Studies library page",
        keep="yes",
    ),
    # Additional Bavarian regional state libraries (from BY CSV)
    dict(
        rank=55,
        id="de-sb-passau",
        name_de="Staatliche Bibliothek Passau",
        name_ar="المكتبة الحكومية باساو",
        city="Passau",
        state="Bayern",
        type="state_library",
        eastern_rank_score=40,
        western_mss_est=800,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="Orient unbestätigt.",
        western_note="Regionale Staatsbibliothek — christl.-westlich wahrscheinlich.",
        holdings_summary="Regional Bayern.",
        digital="unbekannt",
        url="https://www.staatsbibliothek-passau.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="BSB regionale Staatsbibliotheken; BY CSV",
        keep="investigate",
    ),
    dict(
        rank=56,
        id="de-pb-amberg",
        name_de="Provinzialbibliothek Amberg",
        name_ar="مكتبة الإقليم أمبرج",
        city="Amberg",
        state="Bayern",
        type="state_library",
        eastern_rank_score=35,
        western_mss_est=600,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Regionale Staatsbibliothek.",
        holdings_summary="Regional Bayern.",
        digital="unbekannt",
        url="https://www.provinzialbibliothek-amberg.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="BY CSV",
        keep="investigate",
    ),
    dict(
        rank=57,
        id="de-sb-neuburg",
        name_de="Staatliche Bibliothek Neuburg an der Donau",
        name_ar="المكتبة الحكومية نويبورغ",
        city="Neuburg an der Donau",
        state="Bayern",
        type="state_library",
        eastern_rank_score=35,
        western_mss_est=600,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Regionale Staatsbibliothek.",
        holdings_summary="Regional Bayern.",
        digital="unbekannt",
        url="https://www.staatliche-bibliothek-neuburg.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="BY CSV",
        keep="investigate",
    ),
    dict(
        rank=58,
        id="de-studienbibl-dillingen",
        name_de="Studienbibliothek Dillingen",
        name_ar="مكتبة الدراسات ديلينجن",
        city="Dillingen an der Donau",
        state="Bayern",
        type="state_library",
        eastern_rank_score=45,
        western_mss_est=1000,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Jesuitisch/theologisch historisch — westchristlich stark wahrscheinlich.",
        holdings_summary="Studienbibliothek historisch.",
        digital="unbekannt",
        url="https://www.studienbibliothek-dillingen.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="BY CSV; HSP Dillingen",
        keep="investigate",
    ),
    dict(
        rank=59,
        id="de-sb-ansbach",
        name_de="Staatliche Bibliothek Ansbach (Schloßbibliothek)",
        name_ar="المكتبة الحكومية آنسباخ",
        city="Ansbach",
        state="Bayern",
        type="state_library",
        eastern_rank_score=40,
        western_mss_est=700,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Lateinische Hss katalogisiert (Keller).",
        holdings_summary="Regional Bayern.",
        digital="HSP Kataloge",
        url="https://www.staatliche-bibliothek-ansbach.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Ansbach; BY CSV",
        keep="investigate",
    ),
    dict(
        rank=60,
        id="de-lb-coburg",
        name_de="Landesbibliothek Coburg",
        name_ar="مكتبة ولاية كوبورج",
        city="Coburg",
        state="Bayern",
        type="state_library",
        eastern_rank_score=40,
        western_mss_est=800,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Historische Landesbibliothek.",
        holdings_summary="Regional Bayern.",
        digital="unbekannt",
        url="https://www.landesbibliothek-coburg.de/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="BY CSV; HSP Coburg",
        keep="investigate",
    ),
    dict(
        rank=61,
        id="de-bnm-muenchen",
        name_de="Bayerisches Nationalmuseum München",
        name_ar="المتحف الوطني البافاري ميونيخ",
        city="München",
        state="Bayern",
        type="museum",
        eastern_rank_score=50,
        western_mss_est=100,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="Mögl. ostchristliche Kunstobjekte — Hs nicht Kernmandat.",
        western_note="Christliche Kunst Europa.",
        holdings_summary="Museum — Kunst > Handschriften.",
        digital="Sammlung online",
        url="https://www.bayerisches-nationalmuseum.de/",
        url2="",
        qalamos="no",
        confidence="investigate",
        verified_sources="BY CSV",
        keep="investigate",
    ),
    dict(
        rank=62,
        id="de-dimu-freising",
        name_de="Diözesanmuseum Freising / Erzdiözese München-Freising",
        name_ar="متحف/مكتبة أبرشية فرايزنج",
        city="Freising / München",
        state="Bayern",
        type="diocesan_museum_library",
        eastern_rank_score=55,
        western_mss_est=400,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="Ostchristliche Einzelstücke prüfen.",
        western_note="Diözesane Sammlungen.",
        holdings_summary="Abraschlich-westlich.",
        digital="teilweise",
        url="https://www.dimu-freising.de/",
        url2="",
        qalamos="no",
        confidence="investigate",
        verified_sources="BY CSV",
        keep="investigate",
    ),
    dict(
        rank=63,
        id="de-ub-augsburg",
        name_de="Universitätsbibliothek Augsburg",
        name_ar="مكتبة جامعة آوغسبورغ",
        city="Augsburg",
        state="Bayern",
        type="university_library",
        eastern_rank_score=100,
        western_mss_est=1000,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="HSP; Orient prüfen.",
        western_note="Universitäre Hss.",
        holdings_summary="Prüfen.",
        digital="OPAC",
        url="https://www.uni-augsburg.de/de/organisation/bibliothek/",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Augsburg UB; BY CSV",
        keep="investigate",
    ),
    dict(
        rank=64,
        id="de-stb-soest",
        name_de="Wissenschaftliche Stadtbibliothek Soest",
        name_ar="المكتبة العلمية زوست",
        city="Soest",
        state="Nordrhein-Westfalen",
        type="city_library",
        eastern_rank_score=40,
        western_mss_est=800,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Historische Stadtbibliothek; HSP.",
        holdings_summary="Westlich regional.",
        digital="HSP",
        url="",
        url2="",
        qalamos="no",
        confidence="investigate",
        verified_sources="HSP Soest",
        keep="investigate",
    ),
    dict(
        rank=65,
        id="de-ratsbibl-lueneburg",
        name_de="Ratsbibliothek Lüneburg",
        name_ar="مكتبة المجلس لونيبورج",
        city="Lüneburg",
        state="Niedersachsen",
        type="city_library",
        eastern_rank_score=35,
        western_mss_est=600,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="SUB Göttingen erwähnt äthiop. Bezug Kloster St. Michaelis Lüneburg — prüfen.",
        western_note="Historische Ratsbibliothek.",
        holdings_summary="Westlich; mögl. äthiop. Spur.",
        digital="HSP",
        url="",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Lüneburg; SUB Göttingen Äthiopisch-Seite",
        keep="investigate",
    ),
    dict(
        rank=66,
        id="de-dombibl-fritzlar",
        name_de="Dombibliothek Fritzlar",
        name_ar="مكتبة كاتدرائية فريتسلار",
        city="Fritzlar",
        state="Hessen",
        type="cathedral_library",
        eastern_rank_score=30,
        western_mss_est=400,
        christian_general="yes",
        eastern_christian="no",
        western_christian="yes",
        eastern_strength="none",
        eastern_note="",
        western_note="Kirchliche Handschriften; HSP.",
        holdings_summary="Westchristlich.",
        digital="HSP",
        url="",
        url2="",
        qalamos="no",
        confidence="investigate",
        verified_sources="HSP Fritzlar",
        keep="investigate",
    ),
    dict(
        rank=67,
        id="de-stiftsbibl-aschaffenburg",
        name_de="Stiftsbibliothek / Hofbibliothek Aschaffenburg",
        name_ar="مكتبة الدير/البلاط أشافنبورج",
        city="Aschaffenburg",
        state="Bayern",
        type="stifts_court_library",
        eastern_rank_score=40,
        western_mss_est=1000,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Historische Stifts-/Hofbibliothek; HSP.",
        holdings_summary="Westchristlich historisch.",
        digital="HSP",
        url="",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Aschaffenburg",
        keep="investigate",
    ),
    dict(
        rank=68,
        id="de-kloster-ottobeuren",
        name_de="Benediktinerabtei Ottobeuren – Bibliothek",
        name_ar="مكتبة دير أوتوبويرن البندكتي",
        city="Ottobeuren",
        state="Bayern",
        type="monastery_library",
        eastern_rank_score=40,
        western_mss_est=800,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Klosterbibliothek; HSP.",
        holdings_summary="Westchristlich monastisch.",
        digital="HSP",
        url="",
        url2="",
        qalamos="unknown",
        confidence="investigate",
        verified_sources="HSP Ottobeuren",
        keep="investigate",
    ),
    dict(
        rank=69,
        id="de-prediger-wittenberg",
        name_de="Evangelisches Predigerseminar Wittenberg – Bibliothek",
        name_ar="مكتبة معهد الوعظ الإنجيلي فيتنبرج",
        city="Wittenberg",
        state="Sachsen-Anhalt",
        type="seminary_library",
        eastern_rank_score=40,
        western_mss_est=1000,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Reformationsgeschichtlich christlich.",
        holdings_summary="Westchristlich/reformatorisch.",
        digital="HSP",
        url="",
        url2="",
        qalamos="no",
        confidence="investigate",
        verified_sources="HSP Wittenberg",
        keep="investigate",
    ),
    dict(
        rank=70,
        id="de-ratsschul-zwickau",
        name_de="Ratsschulbibliothek Zwickau",
        name_ar="مكتبة مدرسة المجلس تسفيكاو",
        city="Zwickau",
        state="Sachsen",
        type="historic_school_library",
        eastern_rank_score=35,
        western_mss_est=700,
        christian_general="yes",
        eastern_christian="unknown",
        western_christian="yes",
        eastern_strength="unknown",
        eastern_note="",
        western_note="Historische Handschriften; HSP.",
        holdings_summary="Westlich regional.",
        digital="HSP",
        url="",
        url2="",
        qalamos="no",
        confidence="investigate",
        verified_sources="HSP Zwickau",
        keep="investigate",
    ),
]

FIELDS = [
    "rank",
    "id",
    "name_de",
    "name_ar",
    "city",
    "state",
    "type",
    "eastern_rank_score",
    "western_mss_est",
    "christian_general",
    "eastern_christian",
    "western_christian",
    "eastern_strength",
    "eastern_note",
    "western_note",
    "holdings_summary",
    "digital",
    "url",
    "url2",
    "qalamos",
    "confidence",
    "verified_sources",
    "keep",
]


def write_libraries() -> Path:
    # Re-rank by eastern_rank_score DESC, western_mss_est DESC, name
    rows = sorted(
        ROWS,
        key=lambda r: (-int(r["eastern_rank_score"]), -int(r["western_mss_est"]), r["name_de"]),
    )
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    path = OUT / "DE_CHRISTIAN_MSS_LIBRARIES_MUSEUMS_RANKED.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    return path


CORE_KEYWORDS = """# DE_SEARCH_KEYWORDS_VERIFIED.txt
# Verified high-signal German search terms for Christian manuscripts
# Priority inside Christian domain: Eastern first → Western second
# Encoding: UTF-8 · one term per line · no glued garbage
# Full combinatorial dict (532568): ../dict/DE_SEARCH_DICT_FULL.txt
# Generated for national package — curated CORE for precise queries

## META / CATALOGUE PORTALS
Qalamos
Orient-Digital
Handschriftenportal
Handschriftencensus
Deutsche Digitale Bibliothek
Europeana
MDZ
digitale Sammlungen
IIIF manifest
KOHD
VOHD
Manuscripta Mediaevalia
Gateway Bayern
BVB

## CHRISTIAN GENERAL (DE)
christliche Handschrift
christliche Handschriften
christlicher Orient
Christlicher Orient
kirchliche Handschrift
theologische Handschrift
liturgische Handschrift
biblische Handschrift
Klosterhandschrift
Patristik Handschrift
Hagiographie Handschrift
Evangeliar
Evangelistar
Lektionar
Katameros
Synaxar
Synaxarium
Homiliar
Homilie
Vitae Patrum
Apophthegmata Patrum
Bustan ar-Ruhban
Asceticon
Codex
Fragment Handschrift
Pergamenthandschrift
Papyrushandschrift

## EASTERN CHRISTIAN — LANGUAGES
koptisch
Koptische Handschrift
Koptische Handschriften
Cod. copt.
Cod.copt.
sahidisch
bohairisch
fajjumisch
syrisch
Syrische Handschrift
Syrische Handschriften
Cod. syr.
Cod.syr.
Garschuni
Garšūnī
Karschuni
christlich-arabisch
arabisch-christlich
christlich-palästinisch
Äthiopisch
äthiopische Handschrift
Geʿez
Geez
Amharisch
Cod.aethiop.
armenisch
Armenische Handschrift
Cod.armen.
georgisch
Georgische Handschrift
mandäisch
aramäisch

## EASTERN CHRISTIAN — PLACES / MONASTERIES
Wadi Natrun
Wādī an-Naṭrūn
Sketis
Skete
Dayr al-Suryan
Deir el-Surian
Weißes Kloster
Dayr Anba Shinuda
Dayr Abu Maqar
Dayr Abū Maqār
Dayr Abu Pshoi
Dayr Abū Pšoi
Baramus
Tur Abdin
Ṭūr ʿAbdīn
Sohag
Tebtynis
Fayyum
Kairo Handschrift Kloster

## EASTERN CHRISTIAN — SAINTS / FATHERS (DE + common variants)
Anba Maqar
Apa Makarios
Heiliger Makarios
Anba Antonius
Antonius der Große
Hl. Antonius
Pachomius
Anba Pakhom
Schenute
Shenoute
Anba Shenuda
Moses der Schwarze
Anba Musa al-Aswad
Ephrem der Syrer
Ephraem Syrus
Mar Afrem
Isaak von Ninive
Mar Isaak
Isaak der Syrer
Mar Girgis
Heiliger Georg
Mar Mina
Abu Mina
Johannes Kolobos
Johannes der Kleine
Anba Isidoros
Maximus und Domatius
Anba Bishoy
Bishoi
Anba Barsum
Barṣaumā
Jakob von Sarug
Philoxenos
Severus von Antiochien
Dionysius bar Salibi
Bar Hebraeus
Gregorios Abulpharagius

## BIBLE / LITURGY EASTERN
Tetraevangelium
Tetraevangeliar
Psalter koptisch
Psalter syrisch
Apostolos
Euchologion
Horologion
Difnar
Antiphonar orientalisch
Perikopenordnung

## WESTERN CHRISTIAN (DE)
lateinische Handschrift
mittelalterliche Handschrift
abendländische Handschrift
Bibelhandschrift
Psalterium
Missale
Graduale
Antiphonale
Brevier
Stundenbuch
Heiligenvita
Passionale
Legendarium
Kirchenväter lateinisch
Augustinus Handschrift
Hieronymus Handschrift
Gregorius Magnus Handschrift
Benediktiner Handschrift
Zisterzienser Handschrift
Kartäuser Handschrift
Domhandschrift
Stiftsbibliothek Handschrift

## GERMAN INSTITUTION KEYWORDS (search + filter)
Staatsbibliothek zu Berlin
Orientabteilung Berlin
Bayerische Staatsbibliothek
BSB München
MDZ München
Universitätsbibliothek Tübingen
Universitätsbibliothek Freiburg
Württembergische Landesbibliothek
Universitätsbibliothek Heidelberg
Codices Heidelbergenses Orientales
Forschungsbibliothek Gotha
Universitätsbibliothek Leipzig
SUB Göttingen
SUB Hamburg
Herzog August Bibliothek
Wolfenbüttel
SLUB Dresden
St. Bonifaz
Kloster Andechs
Sammlung Rehm
Ostkirchliches Institut Würzburg
Forschungsstelle Christlicher Orient
Eichstätt
Orientalisches Seminar Köln
Oppenheim Stiftung
Hochschul- und Landesbibliothek Fulda

## ARABIC CORE (for DE OPACs that index Arabic)
قبطي
سرياني
مخطوط قبطي
مخطوط سرياني
مسيحي عربي
جرشوني
وادي النطرون
دير السريان
الأنبا مقار
الأنبا أنطونيوس
مار إفرام
مار إسحق
بستان الرهبان
أقوال الآباء

## LATIN / SCHOLARLY
codex coptice
codex syriace
Oriens Christianus
patrologia orientalis
scriptoria aegyptiaca
evangelium syriacum
""".strip().splitlines()


def write_keywords() -> Path:
    # Also pull a high-signal sample from the full dict (lines containing key stems)
    full = Path(__file__).resolve().parents[2] / "dict" / "DE_SEARCH_DICT_FULL.txt"
    stems = (
        "kopt",
        "syr",
        "garsch",
        "garš",
        "äthiop",
        "aethiop",
        "armen",
        "georg",
        "christlich",
        "evangeli",
        "synax",
        "apophthegm",
        "pachom",
        "schenut",
        "shenut",
        "makar",
        "anton",
        "ephrem",
        "ephraem",
        "isaak von nin",
        "wadi",
        "sket",
        "natrun",
        "bohair",
        "sahid",
        "handschrift",
        "homil",
        "vitae patrum",
        "bustan",
    )
    extra: list[str] = []
    if full.exists():
        with full.open(encoding="utf-8", errors="ignore") as f:
            for line in f:
                t = line.strip()
                if not t or len(t) < 4 or len(t) > 80:
                    continue
                low = t.lower()
                if any(s in low for s in stems):
                    extra.append(t)
                if len(extra) >= 25000:
                    break

    path = OUT / "DE_SEARCH_KEYWORDS_VERIFIED.txt"
    seen: set[str] = set()
    with path.open("w", encoding="utf-8") as out:
        out.write(
            "# DE verified + expanded search keywords for Christian MSS in Germany\n"
            f"# Built: {datetime.now(timezone.utc).isoformat()}\n"
            "# Section CORE = curated expert terms; Section EXPANDED = filtered from DE_SEARCH_DICT_FULL\n"
            "# Use CORE for precision; EXPANDED for recall; FULL file for maximum sweep\n\n"
        )
        out.write("##### CORE #####\n")
        for line in CORE_KEYWORDS:
            if line.startswith("#") or not line.strip():
                out.write(line + "\n")
                continue
            if line not in seen:
                seen.add(line)
                out.write(line + "\n")
        out.write("\n##### EXPANDED_FROM_FULL_DICT #####\n")
        for t in extra:
            if t not in seen:
                seen.add(t)
                out.write(t + "\n")
    return path


def write_readme(lib_path: Path, kw_path: Path, n_lib: int, n_kw: int) -> Path:
    path = OUT / "README_AR.md"
    path.write_text(
        f"""# حزمة ألمانيا الوطنية — مكتبات/متاحف مخطوطات مسيحية + كلمات بحث

تاريخ البناء (UTC): {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}

## الملفان

1. `{lib_path.name}` — **{n_lib}** جهة مرتبة من الأعلى للأقل حسب قوة **الشرق المسيحي** أولًا ثم حجم الغربي.
2. `{kw_path.name}` — **{n_kw}** كلمة/عبارة بحث (CORE موثّق + EXPANDED من القاموس الكامل).

## قواعد الترتيب
- `eastern_rank_score` تنازليًا (مخطوطات شرق مسيحي مؤكدة/موثّقة).
- ثم `western_mss_est` تنازليًا.
- البوابات الوطنية (Qalamos/HSP/DDB) مدرجة لأنها أدوات بحث إلزامية وليست مخازن.

## مصادر التحقق الرئيسية
- SBB Berlin Orient (أرقام رسمية: ~1200 شرق مسيحي؛ سرياني ~390؛ قبطي 111؛ أرمني 134)
- BSB München Orient / MDZ
- Qalamos صفحات المجموعات
- Handschriftenportal (قائمة مؤسسات ~96+)
- كتالوجات Vollers / Brockelmann / Pertsch / Meyer / VOHD
- CSV ولايتي BW و Bayern الموجودة في المستودع

## ملاحظات أمانة علمية
- صفوف `confidence=investigate` = جهة مسيحية غربية/محتملة Orient لكن بدون عدّ شرقي مؤكد بعد — **لم تُحذف**.
- ممنوع خلط مكتبات قرطاسية؛ كل صف إما مؤكد أو صراحة investigate.
- القاموس الكامل 532568 مصطلح: `../dict/DE_SEARCH_DICT_FULL.txt`

## أولوية المسح التالية
1. Berlin SBB (سكربت batch)
2. Hamburg / Göttingen / Leipzig / Köln Orient
3. باقي الولايات حسب `../STATES_ORDER_AR.md`
""",
        encoding="utf-8",
    )
    return path


def main() -> None:
    lib = write_libraries()
    kw = write_keywords()
    n_lib = sum(1 for _ in lib.open(encoding="utf-8")) - 1
    n_kw = sum(1 for line in kw.open(encoding="utf-8") if line.strip() and not line.startswith("#") and not line.startswith("#####"))
    readme = write_readme(lib, kw, n_lib, n_kw)

    zip_path = ROOT / "DE_CHRISTIAN_MSS_NATIONAL_PACKAGE.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in (lib, kw, readme):
            z.write(p, arcname=p.name)
    print(f"libraries={n_lib}")
    print(f"keywords={n_kw}")
    print(f"zip={zip_path}")
    print(f"lib={lib}")
    print(f"kw={kw}")


if __name__ == "__main__":
    main()
