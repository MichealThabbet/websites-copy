# بادين-فورتمبيرغ — كنس مكتبات/متاحف

## الأولوية (مثبّتة)
النطاق: **الاتجاه المسيحي كله**.  
داخله: **شرقي أولًا → غربي ثانيًا**.

## قاعدة الكمال
ممنوع سقف صفحات اصطناعي. القناة المتاحة تُستنفد للنهاية، أو التشغيل يُعلَّم `incomplete` ويفشل.

## الناتج
- `BW_LIBRARIES_MUSEUMS.csv` — 6 جهات مؤكدة
- `BW_EXCLUDED.csv` — مستبعد/مؤجّل
- `scripts/sweep_bw_christian.py` — كنس مسيحي كامل للقنوات المتاحة
- `out/BW_CHRISTIAN_HITS.csv` · EASTERN · WESTERN · SUMMARY · RESUME · JSONL

## قياس آخر تشغيل (حي)
انظر `out/BW_CHRISTIAN_SUMMARY.json`:
- BLB `blbhs`: scanned 2850 / kept مسيحي داخل الملخص
- Heidelberg `handschriften` + sets Orient/Palatina/…: scanned إلى النهاية
- Europeana: ترقيم start=1 للنهاية (سقف API التجريبي ≈1000 لكل استعلام إن وُجد)

## OAI المسدود من السحابة (مش إخفاء)
| جهة | السبب |
|---|---|
| WLB Stuttgart | Anubis |
| Tübingen OpenDigi | timeout |
| Freiburg digioai | 404 |

لهذه الثلاث: صفحة CSV + Europeana فقط إلى الاستنفاد.
