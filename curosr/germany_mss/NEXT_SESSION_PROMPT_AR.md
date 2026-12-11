# برومبت جلسة تالية — انسخه كاملًا كأول رسالة

CONTEXT_COMPACT — حمّل الملفات دي بدل تاريخ الشات:
1) `GENERAL_STRICT_OWNER_AGENT_INSTRUCTIONS_AR.txt`
2) `curosr/CONTEXT_COMPACT.md`
3) `curosr/CREDIT_SAVE_PROTOCOL.md`  ← توفير رصيد HARD
4) `curosr/SESSION_SKILLS.md`
5) `AGENTS.md`
6) هذا الملف `curosr/germany_mss/NEXT_SESSION_PROMPT_AR.md`
7) `curosr/germany_mss/STATES_ORDER_AR.md`

## المالك
Mesho. عربي. السلطة = المستخدم. **توفير الرصيد فرض:** سكربتات batch > سبر شات · ردود قصيرة · بلا مقالات. الشغل تحت `curosr/` فقط. فرع: `cursor/mingana-catalog-f603` → PR#1.

## الأولوية (مثبّتة)
النطاق = الاتجاه المسيحي كله.
داخله: شرقي أولًا → غربي ثانيًا.
مش تلات طبقات منفصلة «عام ثم شرقي ثم غربي».

## اللي اتعمل
- BW (ولاية 1): OAI مستنفد لـ BLB 2850 + Heidelberg 22609 + Freiburg `/oai` 7948 → ≈3210 صف مسيحي بعد إعادة التصنيف
- لقفل BW 100٪ من جهازك: `python3 curosr/germany_mss/baden_wuerttemberg/scripts/run_bw_device_close.py` (WLB + Tübingen + Qalamos)
- قاعدة: ناقص/سقف اصطناعي = مرفوض

## مهمتك الآن
نفّذ **الولاية التالية في الجدول**: Berlin (`curosr/germany_mss/berlin/`).
1. ابنِ CSV مؤسسات مسيحية (مكتبات/متاحف مخطوطات) بسند — استبعد الكراريس.
2. سكربت كنس مسيحي (شرقي→غربي) على نمط BW — مصادر حية فقط، سقف طلبات واضح.
3. اكتب `out/*_SUMMARY.json` + CSV، حدّث `CONTEXT_COMPACT.md` سطر واحد، commit/push على نفس الفرع.
4. حدّث هذا البرومبت ليوجّه الولاية اللي بعدها.
5. بلا skill إلا لو لازم دقة/بحث؛ الافتراضي سكربت فقط.

## ممنوع
vHMML/Vatican/LOC · Brill كمعرض مجاني · وعد صفر نقص مطلق · تفريغ JSON ضخم في الشات · OAI أعمى لكل المخطوطات.
