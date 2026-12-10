# فهرس Brill لـ 20867 — سحب فعلي

## الحكم
كود الـConsole اتطبّق هنا على HTML حي (بعد تجاوز 403 بـ `curl_cffi`).

**النتيجة:** صفحة `20867` **مش موسوعة بفصول**.  
هي صفحة منتج **Microfiche Collection** فقط.

مفيش قائمة 272 مخطوط كروابط `/display/`.

## الناتج بنفس فكرة الكود (title + url)

من صفحة 20867:

| العنوان | الرابط |
|---|---|
| Deutsch | https://brill.com/display/title/20867?language=de |
| Login via Institution | https://brill.com/saml/wayf?target=/display/title/20867 |
| Islam-Fiche | https://brill.com/display/title/16094 |
| Arabic Manuscripts in the SOAS, London | https://brill.com/display/title/15867 |
| Arabic Manuscripts in the OLRC, Birmingham - Syriac Manuscripts | https://brill.com/display/title/20869 |

## سلسلة منجانا/OLRC من الصفحات + الـSitemap

| ID | المنتج | Fiches | سعر |
|---|---|---:|---:|
| 20867 | Christian Arabic Manuscripts | 735 | $8,614 |
| 20869 | Syriac Manuscripts | 2531 | (من الصفحة) |
| 20868 | Islamic Arabic Manuscripts | 6305 | (من الصفحة) |
| package 9789004196407 | المجموعة الأم | — | — |

Sitemap الرسمي: https://brill.com/sitemap.xml  
ظهر فيه:
- https://brill.com/display/title/20867
- https://brill.com/display/title/20868
- https://brill.com/display/title/20869

**مفيش** في الـsitemap صفحات فرعية لكل مخطوط داخل 20867.

## robots.txt (حي)
- Sitemap: https://brill.com/sitemap.xml
- Disallow يشمل `/pdfviewer/` و`/search` و`/browse`
- Crawl-delay: 5

## المعنى بالبلدي
خلف رابط الدفع مش فيه فهرس فصول قابل للسحب زي كتاب إلكتروني.  
فيه 3 منتجات مايكروفيش + صفحة باكدج + زر Login للمؤسسات.

الملفات:
- `curosr/mingana/BRILL_INDEX.json`
- `curosr/mingana/raw/brill_trail/index/20867_display_links.tsv`
- `curosr/mingana/raw/brill_trail/index/20867.html`
