# SESSION_SKILLS — فهرس مهارات الجلسة + قواعد الاختيار

الوكيل **لازم** يختار skill واحدة مناسبة (أو اثنتين كحد أقصى) حسب نوع الشغل،
ويقرأ ملف `SKILL.md` قبل التنفيذ. ممنوع قراءة كل الـskills دفعة واحدة (بتسرق رصيد).

## قاعدة الاختيار السريعة

| نوع شغل الجلسة | Skill المطلوب | مسار الملف |
|---|---|---|
| تشخيص عطل / سلوك غلط | `agent-sdk-debug` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-debug/SKILL.md` |
| تحسين نتائج تدريجيًا | `agent-sdk-hillclimb` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-hillclimb/SKILL.md` |
| قياس/تثبيت جودة بـevals | `agent-sdk-evals` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-evals/SKILL.md` |
| مراجعة معمارية بدون تعديل | `agent-sdk-audit` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-audit/SKILL.md` |
| فهم بنية Agent SDK | `agent-sdk-framework-map` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-framework-map/SKILL.md` |
| أوامر BDK/CLI بأمان | `agent-sdk-cli` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-cli/SKILL.md` |
| إنشاء/سقالة agent | `agent-sdk-create-agent` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-create-agent/SKILL.md` |
| نشر agent مستضاف | `agent-sdk-deploy` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-deploy/SKILL.md` |
| ربط GitHub events | `agent-sdk-github` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-github/SKILL.md` |
| OAuth لـMCP | `agent-sdk-mcp-auth` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-mcp-auth/SKILL.md` |
| ترحيل v1→v2 | `agent-sdk-migrate-v2` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-migrate-v2/SKILL.md` |
| OpenTelemetry | `agent-sdk-otel` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-otel/SKILL.md` |
| إعداد Slack | `agent-sdk-setup-slack` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-setup-slack/SKILL.md` |
| إعداد Teams | `agent-sdk-setup-teams` | `/home/ubuntu/.cursor/skills-cursor/agent-sdk-setup-teams/SKILL.md` |
| Postgres لتطبيق منشور | `apps-database` | `/home/ubuntu/.cursor/skills-cursor/apps-database/SKILL.md` |
| هوية مستخدم التطبيق | `apps-identity` | `/home/ubuntu/.cursor/skills-cursor/apps-identity/SKILL.md` |
| تقرير/لوحة نتائج كبيرة | `canvas` | `/home/ubuntu/.cursor/skills-cursor/canvas/SKILL.md` |
| إعداد بيئة Cloud Agent | `env-setup` | `/home/ubuntu/.cursor/skills-cursor/env-setup/SKILL.md` |
| توافق environment builds | `migrate-to-builds` | `/home/ubuntu/.cursor/skills-cursor/migrate-to-builds/SKILL.md` |
| انتظار CI/PR/Slack بدل polling | `subscribe` | `/home/ubuntu/.cursor/skills-cursor/subscribe/SKILL.md` |
| إثبات تغيير بسكرين/فيديو | `walkthrough-artifacts` | `/home/ubuntu/.cursor/skills-cursor/walkthrough-artifacts/SKILL.md` |
| بحث Notion دقيق | `search` / `find` | plugin `404` → `skills/search` أو `skills/find` |
| بحث وتوثيق بمراجع | `research-documentation` | plugin `404` → `skills/research-documentation` |
| تثبيت درس/قرار دائم | `knowledge-capture` | plugin `404` → `skills/knowledge-capture` |
| مواصفة → تنفيذ | `spec-to-implementation` | plugin `404` → `skills/spec-to-implementation` |
| تخطيط مهمة Notion | `tasks-plan` | plugin `404` → `skills/tasks-plan` |
| تنفيذ مهمة Notion | `tasks-build` | plugin `404` → `skills/tasks-build` |
| شرح diff في Notion | `tasks-explain-diff` | plugin `404` → `skills/tasks-explain-diff` |
| مراجعة قرار اجتماع قبل التسليم | `granola-review` | plugin `5609` → `skills/granola-review` |
| سياق اجتماع | `granola-context` | plugin `5609` → `skills/granola-context` |
| ملفات Google Drive | `google-drive` | plugin `45893413` → `skills/google-drive` |

مسار plugins الكامل:
`/home/ubuntu/.cursor/plugins/cache/cursor-public/<plugin-id>/<hash>/skills/<name>/SKILL.md`

## أولوية هذا المشروع (Mingana / ألمانيا / مكتبات)

1. **افتراضي:** سكربتات batch تحت `curosr/` — مش قراءة skills.
2. بعد عقبة تقنية غير بديهية: ثبّت الدرس في `docs/solutions/` (Compound) و/أو `knowledge-capture` لو المالك طلب Notion.
3. نتائج CSV كبيرة للمراجعة: `canvas`.
4. بعد تغيير مثبت بالاختبار: `walkthrough-artifacts` لو فيه UI يستحق إثبات.
5. انتظار CI: `subscribe` — ممنوع polling يدوي.
6. Agent SDK skills: **فقط** لو المهمة عن بناء/تشخيص agent، مش مسح مكتبات.

## قواعد توفير الرصيد

- اقرأ **skill واحدة** مرتبطة بالمهمة الحالية فقط.
- متقرأش فهرس المهارات كامل في الشات؛ استخدم هذا الملف كـrouter صامت.
- لو المهمة = سكربت/CSV/API: نفّذ مباشرة بدون skill.
- بعد الدرس: حدّث `curosr/CONTEXT_COMPACT.md` بسطر واحد لو لزم.

## ملفات مرتبطة

- تعليمات الجلسة العامة: `GENERAL_STRICT_OWNER_AGENT_INSTRUCTIONS_AR.txt` (§9)
- تعليمات المستودع: `AGENTS.md`
- حالة مضغوطة: `curosr/CONTEXT_COMPACT.md`
