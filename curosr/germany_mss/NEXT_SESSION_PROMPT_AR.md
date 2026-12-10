# برومبت جلسة تالية — انسخه كاملًا كأول رسالة

CONTEXT_COMPACT — حمّل الملفات دي بدل تاريخ الشات:
1) `GENERAL_STRICT_OWNER_AGENT_INSTRUCTIONS_AR.txt`
2) `curosr/CONTEXT_COMPACT.md`
3) `curosr/SESSION_SKILLS.md`
4) `AGENTS.md`
5) هذا الملف `curosr/germany_mss/NEXT_SESSION_PROMPT_AR.md`
6) `curosr/germany_mss/STATES_ORDER_AR.md`

## المالك
Mesho. عربي. السلطة = المستخدم. وفّر رصيد Cursor. سكربتات batch > سبر شات. الشغل تحت `curosr/` فقط. فرع: `cursor/mingana-catalog-f603` → PR#1.

## الأولوية (مثبّتة)
النطاق = الاتجاه المسيحي كله.
داخله: شرقي أولًا → غربي ثانيًا.
مش تلات طبقات منفصلة «عام ثم شرقي ثم غربي».

## اللي اتعمل
- BW (ولاية 1) COMPLETE: `baden_wuerttemberg/scripts/sweep_bw_christian.py` (بدون سقف صفحات)
- OAI مستنفد: BLB `blbhs` 2850 · Heidelberg Hs 22609 + sets Orient/Palatina/…
- خرج مقاس ≈2816 صف مسيحي: `out/BW_CHRISTIAN_SUMMARY.json` (complete_reachable_channels=true)
- مسدود من السحابة: WLB Anubis · Tübingen timeout · Freiburg digioai 404 → تعويض static+Europeana للنهاية
- قاعدة: ناقص/سقف اصطناعي = مرفوض؛ القناة تخلص أو Fail

## مهمتك الآن
نفّذ **الولاية التالية في الجدول**: Berlin (`curosr/germany_mss/berlin/`).
1. ابنِ CSV مؤسسات مسيحية (مكتبات/متاحف مخطوطات) بسند — استبعد الكراريس.
2. سكربت كنس مسيحي (شرقي→غربي) على نمط BW — مصادر حية فقط، سقف طلبات واضح.
3. اكتب `out/*_SUMMARY.json` + CSV، حدّث `CONTEXT_COMPACT.md` سطر واحد، commit/push على نفس الفرع.
4. حدّث هذا البرومبت ليوجّه الولاية اللي بعدها.
5. بلا skill إلا لو لازم دقة/بحث؛ الافتراضي سكربت فقط.

## ممنوع
vHMML/Vatican/LOC · Brill كمعرض مجاني · وعد صفر نقص مطلق · تفريغ JSON ضخم في الشات · OAI أعمى لكل المخطوطات.
