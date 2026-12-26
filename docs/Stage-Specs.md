# مشخصات مراحل (Stage Specifications)

**وضعیت پیاده‌سازی:** ✅ همه کامپوننت‌های قطعی (بدون LLM) پیاده‌سازی و تست شده‌اند.

**تاریخ آخرین به‌روزرسانی:** 1405/08/12
**تعداد تست‌های سبز:** 17/17

---

## گام ۰ — TypeRegenerator (پیش‌پردازش قطعی)
- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** مخزن کلاینت TypeScript + مشخصات OpenAPI جدید
- **خروجی:** مخزن با تایپ‌های بازتولیدشده + خط پایه خطاهای tsc
- **ابزار:** `openapi-typescript` (نسخه ۷.۴.۱)
- **Validation:** 
  ۱. قبل از تغییر: tsc صفر خطا ✅
  ۲. بعد از بازتولید: حداقل یک خطای tsc ✅
- **Evaluation:** تعداد سناریوهای معتبر
- **فایل:** `src/components/TypeRegenerator.ts`
- **تست:** `tests/TypeRegenerator.test.ts` ✅

## گام ۱ — SpecAnalysisAgent

### ۱-۱. DiffRunner (قطعی)
- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** OpenAPI قدیم و جدید
- **خروجی:** تفاوت‌های خام ساختاری (JSON)
- **ابزار:** `oasdiff`
- **Validation:** خروجی JSON معتبر است ✅
- **Evaluation:** تعداد تغییرات خام استخراج‌شده (در تست: ۴ تغییر)
- **فایل:** `src/components/DiffRunner.ts`
- **تست:** `tests/DiffRunner.test.ts` ✅

### ۱-۲. ChangeClassifier (استدلالی - نیاز به LLM)
- **وضعیت:** ✅ پیاده‌سازی شده با Mock LLM (منتظر Talkbot)
- **ورودی:** تفاوت‌های خام از DiffRunner
- **خروجی:** BC Records (تغییرات مخرب) با برچسب
- **ابزار:** LLM
- **Validation:** هر رکورد به یافته‌های `oasdiff` نگاشت می‌شود ✅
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
- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** BC Records + مخزن TypeScript
- **خروجی:** برش‌های کد (Code Slices) و خطوط دقیق
- **ابزار:** `ts-morph`
- **Validation:** خطوط خروجی در فایل وجود دارند ✅
- **Evaluation:** Precision/Recall
- **فایل:** `src/components/SymbolTracker.ts`
- **تست:** `tests/SymbolTracker.test.ts` ✅

## گام ۳ — PatchAgent (ترمیم - نیاز به LLM)
- **وضعیت:** ✅ پیاده‌سازی شده با Mock LLM
- **ورودی:** برش‌های کد + BC Records
- **خروجی:** پچ (Diff) پیشنهادی
- **ابزار:** LLM + `git apply`
- **Validation:** پچ روی مخزن اعمال می‌شود
- **Evaluation:** نرخ اعمال موفق
- **فایل:** `src/components/PatchAgent.ts`
- **تست:** `tests/PatchAgent.test.ts` ✅

## گام ۴ — VerificationAgent

### ۴-۱. TypeValidator (قطعی)
- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** پچ اعمال‌شده
- **خروجی:** سیگنال Pass/Fail + لاگ خطاها
- **ابزار:** `tsc --noEmit`
- **Validation:** کامپایلر بدون خطا اجرا می‌شود ✅
- **Evaluation:** نرخ موفقیت در کامپایل (Build Rate)
- **فایل:** `src/components/TypeValidator.ts`
- **تست:** `tests/TypeValidator.test.ts` ✅

### ۴-۲. ErrorInterpreter (LLM)
- **وضعیت:** ✅ پیاده‌سازی شده با Mock LLM
- **ورودی:** خطاهای tsc + BC Records
- **خروجی:** بازخورد گروه‌بندی‌شده
- **ابزار:** LLM
- **فایل:** `src/components/ErrorInterpreter.ts`
- **تست:** `tests/ErrorInterpreter.test.ts` ✅

### ۴-۳. PatchGuard (قطعی)
- **وضعیت:** ✅ پیاده‌سازی شده
- **ورودی:** پچ
- **خروجی:** سیگنال معتبر/نامعتبر
- **قواعد:** @ts-ignore, as any, حذف > 30%، تغییر فایل تست
- **فایل:** `src/components/PatchGuard.ts`
- **تست:** `tests/PatchGuard.test.ts` ✅

## گام ۵ — Orchestrator (هماهنگ‌کننده)
- **وضعیت:** ✅ پیاده‌سازی شده
- **نقش:** اجرای متوالی مراحل با مدیریت بودجه (زمان، توکن، تکرار)
- **فایل:** `src/orchestrator/Orchestrator.ts`
- **تست:** `tests/Orchestrator.test.ts` ✅

---

## خلاصه تست‌ها

| فایل تست | تعداد تست | وضعیت |
|---------|-----------|--------|
| `TypeRegenerator.test.ts` | 1 | ✅ |
| `DiffRunner.test.ts` | 1 | ✅ |
| `RecordValidator.test.ts` | 1 | ✅ |
| `SymbolTracker.test.ts` | 2 | ✅ |
| `TypeValidator.test.ts` | 1 | ✅ |
| `PatchGuard.test.ts` | 5 | ✅ |
| `ChangeClassifier.test.ts` | 1 | ✅ |
| `PatchAgent.test.ts` | 1 | ✅ |
| `ErrorInterpreter.test.ts` | 1 | ✅ |
| `Orchestrator.test.ts` | 1 | ✅ |
| `smoke.test.ts` + `smoke-ts.test.ts` | 2 | ✅ |
| **مجموع** | **17** | **✅** |
