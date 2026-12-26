# apar-agents (Python Utilities)

این پروژه شامل اسکریپت‌های پایتون برای **تحلیل داده‌ها** و **تست API** است، نه هسته اصلی فریمورک.

## نقش‌ها
1. **تست API [tars.chat](https://tars.chat):** بررسی محدودیت کانتکست، هزینه، و پاسخ مدل‌ها.
2. **تحلیل داده‌های نهایی:** استفاده از `pandas`، `scipy`، `matplotlib` برای تحلیل نتایج ۱۰۰ سناریو و تولید جداول آماری.
3. **اسکریپت‌های جمع‌آوری داده:** استخراج مخازن از GitHub، تاریخچه Git، و آماده‌سازی دیتاست.

## نصب
```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

هسته اصلی
هسته اصلی فریمورک در apar-framework (Node.js/TypeScript) است.
