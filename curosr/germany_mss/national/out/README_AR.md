# حزمة ألمانيا الوطنية — مكتبات/متاحف مخطوطات مسيحية + كلمات بحث

تاريخ البناء (UTC): 2026-12-11 17:09

## الملفان

1. `DE_CHRISTIAN_MSS_LIBRARIES_MUSEUMS_RANKED.csv` — **70** جهة مرتبة من الأعلى للأقل حسب قوة **الشرق المسيحي** أولًا ثم حجم الغربي.
2. `DE_SEARCH_KEYWORDS_VERIFIED.txt` — **25206** كلمة/عبارة بحث (CORE موثّق + EXPANDED من القاموس الكامل).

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
