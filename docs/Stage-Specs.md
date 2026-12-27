# مشخصات مراحل (Stage Specifications)

**وضعیت پیاده‌سازی:** ✅ کامپوننت‌های هسته، هماهنگ‌کننده (`Orchestrator`) و ارائه‌دهندگان LLM پیاده‌سازی شده‌اند. اجرای کامل End-to-End با مدل واقعی و ارزیابی آماری نهایی هنوز در دست انجام است.

**تاریخ آخرین به‌روزرسانی:** 1405/10/05 (`2026-12-26`)
**مخزن اصلی:** `apar-framework` (Node.js / TypeScript)

---

## گام ۰ — TypeRegenerator (پیش‌پردازش قطعی)

- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** مخزن کلاینت TypeScript + مشخصات OpenAPI جدید
- **خروجی:** مخزن با تایپ‌های بازتولیدشده + خط پایه خطاهای `tsc`
- **ابزار:** `openapi-typescript` (نسخه ۷.۴.۱)
- **Validation:**
  ۱. ثبت خطاهای `tsc` پیش از بازتولید (`baselineBeforeErrors`؛ در حالت `strictBaseline: true` وجود خطای پایه باعث توقف فوری می‌شود).
  ۲. بعد از بازتولید: حداقل یک خطای `tsc` (`baselineErrors`).
- **Evaluation:** تعداد سناریوهای معتبر
- **فایل:** `src/components/TypeRegenerator.ts`
- **تست:** `tests/TypeRegenerator.test.ts` ✅

## گام ۱ — SpecAnalysisAgent

### ۱-۱. DiffRunner (قطعی)

- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** OpenAPI قدیم و جدید
- **خروجی:** تفاوت‌های خام ساختاری (JSON)
- **ابزار:** `oasdiff` (نیازمند نصب ابزار خارجی در محیط)
- **Validation:** خروجی JSON معتبر است ✅
- **Evaluation:** تعداد تغییرات خام استخراج‌شده (در تست: ۴ تغییر)
- **فایل:** `src/components/DiffRunner.ts`
- **تست:** `tests/DiffRunner.test.ts` ✅

### ۱-۲. ChangeClassifier (استدلالی - اختیاری با LLM)

- **وضعیت:** ✅ پیاده‌سازی شده و متصل به رابط `LLMProvider` (پیش‌فرض در `Orchestrator` خاموش است مگر `enableChangeClassifier: true` باشد)
- **ورودی:** تفاوت‌های خام از `DiffRunner`
- **خروجی:** BC Records (تغییرات مخرب) با برچسب
- **ابزار:** `LLMProvider` (`MockLLMProvider`، `TarsLLMProvider` یا `OpenAICompatibleProvider`)
- **Validation:** پاک‌سازی بلوک JSON و اعتبارسنجی خروجی در برابر `bc-record.schema.json`
- **Evaluation:** دقت برچسب نوع تغییر
- **فایل:** `src/components/ChangeClassifier.ts`
- **تست:** `tests/ChangeClassifier.test.ts` ✅

### ۱-۳. RecordValidator (قطعی)

- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** BC Records
- **خروجی:** فایل JSON تمیز و معتبر
- **ابزار:** `ajv` (JSON Schema)
- **Validation:** شمای JSON رعایت شده ✅
- **فایل:** `src/components/RecordValidator.ts`
- **تست:** `tests/RecordValidator.test.ts` ✅

## گام ۲ — LocalizationAgent

### ۲-۱. SymbolTracker (قطعی)

- **وضعیت:** ✅ پیاده‌سازی شده (مبتنی بر heuristic)
- **ورودی:** BC Records + مخزن TypeScript
- **خروجی:** برش‌های کد (Code Slices) و خطوط دقیق
- **ابزار:** `ts-morph`
- **Validation:** خطوط خروجی در فایل وجود دارند ✅
- **Evaluation:** Precision / Recall
- **فایل:** `src/components/SymbolTracker.ts`
- **تست:** `tests/SymbolTracker.test.ts` ✅

## گام ۳ — PatchAgent و PatchApplier (ترمیم)

### ۳-۱. PatchAgent (تولید پچ - نیاز به LLM)

- **وضعیت:** ✅ پیاده‌سازی شده و متصل به `LLMProvider` با پشتیبانی از بازخورد تکرار (`feedback`)
- **ورودی:** برش‌های کد + BC Records + بازخورد خطای تکرار قبل (در صورت وجود)
- **خروجی:** پچ پیشنهادی (JSON حاوی `patch` و/یا `edits`)
- **ابزار:** `LLMProvider`
- **Validation:** استخراج امن JSON و وجود فیلد متنی `patch`
- **فایل:** `src/components/PatchAgent.ts`
- **تست:** `tests/PatchAgent.test.ts` ✅

### ۳-۲. PatchApplier (اعمال اتمی پچ - قطعی)

- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** `edits` ساختاریافته (یا خروجی استخراج‌شده از unified diff)
- **خروجی:** `ApplyResult` (وضعیت اعمال، فایل‌های تغییریافته، `unifiedDiff` واقعی و خطاها)
- **ابزار:** اعمال Search/Replace اتمی در مسیر اصلی (`applyEdits()`)؛ `checkUnifiedDiff()` / `git apply` فقط به‌عنوان dry-run یا مسیر جایگزین استفاده می‌شود.
- **Validation:** پیش از اعمال از فایل‌های هدف در `Orchestrator` snapshot گرفته می‌شود تا در صورت شکست `apply` یا رد شدن `postGuard`، عملیات rollback انجام شود.
- **فایل:** `src/components/PatchApplier.ts`
- **تست:** `tests/PatchApplier.test.ts`

## گام ۴ — VerificationAgent

### ۴-۱. PatchGuard (قطعی)

- **وضعیت:** ✅ پیاده‌سازی شده (در دو مرحلهٔ `pre-check` و `post-check` اجرا می‌شود)
- **ورودی:** پچ پیشنهادی (پیش از اعمال) و `unifiedDiff` واقعی (پس از اعمال)
- **خروجی:** سیگنال معتبر/نامعتبر به همراه لیست `violations`
- **قواعد:** ممنوعیت `@ts-ignore`، `as any`، حذف بیش از ۳۰٪ و تغییر در فایل‌های تست (مبتنی بر هدرهای diff)
- **فایل:** `src/components/PatchGuard.ts`
- **تست:** `tests/PatchGuard.test.ts` ✅

### ۴-۲. TypeValidator (قطعی)

- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** پچ اعمال‌شده
- **خروجی:** سیگنال Pass/Fail + لاگ خطاها
- **ابزار:** `tsc --noEmit`
- **Validation:** کامپایلر بدون خطا اجرا می‌شود ✅
- **Evaluation:** نرخ موفقیت در کامپایل (Build Rate)
- **فایل:** `src/components/TypeValidator.ts`
- **تست:** `tests/TypeValidator.test.ts` ✅

### ۴-۳. TestRunner (اجرای تست رگرسیون - قطعی و اختیاری)

- **وضعیت:** ✅ پیاده‌سازی شده (`enableTestRunner`)
- **ورودی:** مخزن کلاینت و دستور تست (`testCommand`)
- **خروجی:** `TestRunResult` (شامل `success`، `exitCode`، `output` و وضعیت `skipped`)
- **Validation:** در صورت فعال بودن `enableTestRunner`، تست‌های ردشده (`skipped`) به‌عنوان موفقیت قطعی محسوب نمی‌شوند.
- **فایل:** `src/components/TestRunner.ts`
- **تست:** `tests/TestRunner.test.ts`

### ۴-۴. ErrorInterpreter (تفسیر خطا - LLM)

- **وضعیت:** ✅ پیاده‌سازی شده (پیش‌فرض فعال مگر `enableErrorInterpreter: false` باشد)
- **ورودی:** خطاهای `tsc` + BC Records
- **خروجی:** بازخورد گروه‌بندی‌شده (`interpreted`) برای تکرار بعدی `PatchAgent`
- **ابزار:** `LLMProvider`
- **فایل:** `src/components/ErrorInterpreter.ts`
- **تست:** `tests/ErrorInterpreter.test.ts` ✅

## گام ۵ — Orchestrator (هماهنگ‌کننده)

- **وضعیت:** ✅ پیاده‌سازی شده
- **نقش:** اجرای متوالی مراحل با تزریق `llmProvider` (پیش‌فرض `MockLLMProvider`)، مدیریت بودجه (زمان، توکن، تکرار)، snapshot/rollback خودکار در شکست `postGuard` یا `apply`، و گزینهٔ `rollbackFailedIterations`.
- **فایل:** `src/orchestrator/Orchestrator.ts`
- **تست:** `tests/Orchestrator.test.ts` (۵ تست شامل مسیر اصلی، خطای `TypeRegenerator`، `strictBaseline`، تست‌های `skipped` و بازخورد رگرسیون)

---

## لایهٔ ارائه‌دهندگان LLM (`src/llm/`)

| فایل                          | نقش                                        | متغیرهای محیطی / توضیحات                                                              |
| :---------------------------- | :----------------------------------------- | :------------------------------------------------------------------------------------ |
| `LLMProvider.ts`              | رابط مشترک                                 | تعریف `LLMMessage`، `LLMResponse` و متد `chat()`                                      |
| `MockLLMProvider.ts`          | تست آفلاین و بدون هزینه                    | پیش‌فرض در `Orchestrator` و تست‌های واحد                                              |
| `TarsLLMProvider.ts`          | ارائه‌دهندهٔ اصلی فعلی                     | جایگزین `talkbot.ir`؛ متغیرهای `TARS_API_KEY`، `TARS_BASE_URL`، `TARS_DEFAULT_MODEL`  |
| `OpenAICompatibleProvider.ts` | تست اولیهٔ واقعی و رایگان (مثل IranRouter) | متغیرهای `IRANROUTER_API_KEY` / `OPENAI_API_KEY`، `OPENAI_BASE_URL`، `FREE_LLM_MODEL` |

_(ارجاعات قدیمی به `talkbot.ir` و `TalkbotLLMProvider` صرفاً مربوط به سابقهٔ مهاجرت هستند.)_

---

## خلاصه تست‌ها

| فایل تست                             | تعداد تست              | وضعیت                                                                       |
| :----------------------------------- | :--------------------- | :-------------------------------------------------------------------------- |
| `TypeRegenerator.test.ts`            | 1                      | ✅                                                                          |
| `DiffRunner.test.ts`                 | 1                      | ✅                                                                          |
| `RecordValidator.test.ts`            | 1                      | ✅                                                                          |
| `SymbolTracker.test.ts`              | 2                      | ✅                                                                          |
| `TypeValidator.test.ts`              | 1                      | ✅                                                                          |
| `PatchGuard.test.ts`                 | 5                      | ✅                                                                          |
| `ChangeClassifier.test.ts`           | 1                      | ✅                                                                          |
| `PatchAgent.test.ts`                 | 1                      | ✅                                                                          |
| `ErrorInterpreter.test.ts`           | 1                      | ✅                                                                          |
| `Orchestrator.test.ts`               | 5                      | ✅ (۴ از ۵ سبز در آخرین اجرا؛ نیازمند تایید مجدد پس از اصلاح تست `skipped`) |
| `PatchApplier.test.ts`               | نیازمند ثبت شمارش دقیق | ⏳                                                                          |
| `TestRunner.test.ts`                 | نیازمند ثبت شمارش دقیق | ⏳                                                                          |
| `TarsLLMProvider.test.ts`            | نیازمند ثبت شمارش دقیق | ⏳                                                                          |
| `smoke.test.ts` + `smoke-ts.test.ts` | 2                      | ✅                                                                          |

---

## محدودیت‌های شناخته‌شده و کارهای باقی‌مانده

- **ایزوله‌سازی در سطح مخزن:** تست‌ها روی کپی موقت اجرا می‌شوند، اما ایزوله‌سازی کامل (مثل `git worktree` / branch مستقل) در خودِ `Orchestrator` هنوز پیاده‌سازی نشده است.
- **محدودیت استخراج diff:** تبدیل `unified diff` به `SearchReplaceEdit` در `Orchestrator.extractEdits` حداقلی است و برای پچ‌های پیچیده نیاز به `edits` ساختاریافته دارد.
- **ثبت مصرف `ChangeClassifier`:** مصرف توکن در فراخوانی `ChangeClassifier` هنوز وارد `totalTokensUsed` در `Orchestrator` نمی‌شود.
- **اثبات End-to-End و ارزیابی آماری:** اجرای موفق کامل با مدل واقعی روی سناریوهای نمونه و تحلیل آماری ≥۳۰ سناریو برای پایان‌نامه هنوز تکمیل نشده است. نتایج مدل‌های رایگان فقط برای Smoke Test معتبر هستند.
