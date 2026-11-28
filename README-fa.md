# computerbase-mcp 💻

mcp-name: io.github.mohammad-abbasi-sh/computerbase-mcp

سرور MCP غیررسمی و **فقط‌خواندنی** برای **[ComputerBase](https://www.computerbase.de)** — یکی از بزرگ‌ترین سایت‌های فناوری آلمان — از طریق فیدهای رسمی Atom (فید اخبار /rss/news.xml با ۵۰ مورد و فید دانلودها /rss/downloads.xml با ۵۰ مورد) و صفحات مقاله که متن کامل آن‌ها از پاراگراف‌های `<article>` رندرشده در سرور خوانده می‌شود (صفحات ComputerBase هیچ `articleBody` در JSON-LD ندارند). تازه‌ترین اخبار فناوری، جست‌وجوی کلیدواژه، مقاله‌ها بر اساس موضوع و بر اساس نویسنده، موضوع‌ها و نویسنده‌های فید امروز، تازه‌ترین دانلودهای نرم‌افزار و متن کامل مقاله. بدون کلید، بدون ورود.

> ساختهٔ محمد عباسی، بخشی از «کارخانهٔ MCP آلمان». وابسته به ComputerBase نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی MCP Client اضافه کنید (stdio):

```json
{
  "mcpServers": {
    "computerbase": {
      "command": "uvx",
      "args": ["computerbase-mcp==0.1.0"]
    }
  }
}
```

یا به‌صورت محلی اجرا کنید: `python -m computerbase_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------|
| `computerbase_latest` | تازه‌ترین اخبار فناوری ComputerBase (فید رسمی Atom، حدود ۵۰ مورد)، از جدید به قدیم — `limit` ‏۱ تا ۵۰. هر مورد شامل عنوان، لینک مقاله، خلاصه، نویسنده (وقتی فید دارد)، موضوع (برچسب `<category>` فید)، بخش، آدرس تصویر و زمان انتشار است |
| `computerbase_search_news` | جست‌وجوی اخبار ComputerBase با کلیدواژه (عنوان + خلاصه + نویسنده) در فید رسمی Atom — `query` (مثلاً "Grafikkarten" یا "ChatGPT")، `limit` ‏۱ تا ۵۰ |
| `computerbase_by_topic` | تازه‌ترین مقاله‌های ComputerBase در یک موضوع — `topic`: ‏Wirtschaft، Gaming، Apps، Internet، Prozessoren، Grafikkarten، Storage، Smartphones، Smart Home، Betriebssysteme، Kühlung، Wearables، Arbeitsspeicher (تطابق دقیق، بدون حساسیت به بزرگی و کوچکی حروف)؛ `limit` ‏۱ تا ۵۰ |
| `computerbase_topics` | موضوع‌های فید اصلی امروز ComputerBase با تعداد مقاله‌های هر یک — از بیشترین به کمترین |
| `computerbase_by_author` | تازه‌ترین مقاله‌های ComputerBase از یک نویسنده (نام نویسنده در فید، مثلاً "Frank Hüber" — تطابق زیررشته‌ای بدون حساسیت به بزرگی و کوچکی حروف، پس نام خانوادگی کافی است) — `limit` ‏۱ تا ۵۰ |
| `computerbase_authors` | نویسنده‌های فید اصلی امروز ComputerBase با تعداد مقاله‌های هر یک — از بیشترین به کمترین |
| `computerbase_downloads` | تازه‌ترین دانلودهای نرم‌افزار ComputerBase (فید رسمی Atom دانلودها، حدود ۵۰ مورد)، از جدید به قدیم — `limit` ‏۱ تا ۵۰. هر مورد نام نرم‌افزار و نسخه را در عنوان دارد (مثلاً "Wine 11.23 Beta (Linux)")، به‌علاوه توضیح و لینک صفحهٔ دانلود |
| `computerbase_get_article` | متن کامل یک صفحهٔ مقالهٔ ComputerBase (پاراگراف‌های `<article>` رندرشده در سرور — صفحات ComputerBase هیچ `articleBody` در JSON-LD ندارند) — `url`: آدرس مقاله در computerbase.de (‎/news/<topic>/….<id>/‎ یا ‎/artikel/<topic>/….<id>/‎). عنوان، نویسنده، موضوع/بخش از مسیر لینک، متن و تعداد کلمات را برمی‌گرداند. صفحهٔ ComputerBase Plus مقدار `paywalled: true` با فقط خلاصه به‌عنوان متن برمی‌گرداند — متن کامل نیازمند اشتراک است. آدرس‌های فید، صفحات دانلود، صفحهٔ اصلی و لینک‌های خارجی رد می‌شوند |
| `computerbase_health` | بررسی دسترسی (ok / blocked / error) — یک درخواست مؤدبانه |

نمونهٔ خروجی (`computerbase_latest` با `limit` برابر ۱):

```json
{"feed_title": "ComputerBase", "total_results": 50, "count": 1,
 "items": [
  {"title": "Android-Integration für ChatGPT: Steuerung von Anrufen, SMS und Medien",
   "link": "https://www.computerbase.de/news/smartphones/android-integration-fuer-chatgpt-steuerung-von-anrufen-sms-und-medien.100573/",
   "description": "OpenAI arbeitet offenbar an einer tieferen Android-Integration für ChatGPT. Hinweise im Code der App-Version 1.2026.328 deuten darauf hin, dass der Assistent Anrufe tätigen, SMS lesen und versenden sowie die Medienwiedergabe steuern könnte.",
   "published": "2026-11-28T10:00:00+00:00", "author": "Frank Hüber",
   "topic": "Smartphones", "topics": ["Smartphones"], "section": "smartphones",
   "image_url": "https://pics.computerbase.de/1/2/6/2/2/6-48b4b96b55e6e786/article-640x360.1d606398.jpg"},
  ...]}
```

نکته‌ها:
- سرور فید رسمی **Atom اخبار** — `https://www.computerbase.de/rss/news.xml` (۵۰ مورد، بررسی زنده در ۲۸ نوامبر ۲۰۲۶) — به‌علاوه فید رسمی **Atom دانلودها** — `https://www.computerbase.de/rss/downloads.xml` (۵۰ مورد) را می‌خواند. عنوان فیدها: "ComputerBase" و "ComputerBase Downloads".
- **فید جداگانه برای هر موضوع وجود ندارد:** ‎/rss/news/prozessoren.xml‎، ‎/rss/prozessoren.xml‎، ‎/rss/news/grafikkarten.xml‎ و ‎/rss/tests.xml‎ همه 404 می‌دهند — موضوع‌ها از برچسب `<category term>` هر مورد فید می‌آیند (Wirtschaft ‏۱۵، Gaming ‏۹، Apps ‏۴، Internet ‏۴، Prozessoren ‏۳، Grafikkarten ‏۳، Storage ‏۳، Smartphones ‏۲، Smart Home ‏۲، Betriebssysteme ‏۲، Kühlung ‏۱، Wearables ‏۱، Arbeitsspeicher ‏۱ — نمونه‌برداری ۲۸ نوامبر ۲۰۲۶)، پس `computerbase_by_topic` فید اصلی را در حافظه فیلتر می‌کند.
- فید اخبار تقریباً برای هر مورد نویسنده (`author/name`) و یک تصویر در خلاصه دارد؛ فید دانلودها نه نویسنده دارد نه دسته‌بندی، و به صفحات دانلود (‎/downloads/<area>/<tool>/‎) لینک می‌دهد، نه به فایل. تاریخ‌های `published` فید به‌صورت ISO 8601 با اختلاف ‎+01:00‎ هستند.
- **متن مقاله، صادقانه:** صفحات ComputerBase اصلاً JSON-LD ندارند (۰ بلوک در یک مقالهٔ خبری و یک مقالهٔ آزمایشی، بررسی زنده در ۲۸ نوامبر ۲۰۲۶) — متن از پاراگراف‌های `<article>` رندرشده در سرور می‌آید. پاراگراف اول یک بلوک سربرگ است (مسیر + عنوان + «28.11.2026 11:00 Uhr <نویسنده> 3 Kommentare» + خلاصه) و با فیلتر تاریخ+دیدگاه حذف می‌شود؛ زیرنویس عکس‌ها («Foto:») و تکه‌های نام نویسنده هم فیلتر می‌شوند. یک مقالهٔ خبری حدود ۲٬۵۰۰ کاراکتر / ۳۷۴ کلمه و یک مقالهٔ آزمایشی ۴۵ پاراگراف به‌علاوه زیرعنوان‌های `<h2>` داشت که به‌عنوان خطوط بخش حفظ می‌شوند. جدول‌های مشخصات در مقاله‌های آزمایشی پاراگراف نیستند و برنمی‌گردند.
- **عنوان، صادقانه:** برچسب `<title>` عنوان ساده را دارد؛ `<h1>` در مقاله‌های آزمایشی یک عنوان نمایشی متفاوت است («Bose Open Earbuds im Test: Ultra und Sport klingen der Konkurrenz davon» در برابر عنوان سادهٔ «Bose Ultra Open Earbuds und Sport Open Earbuds im Test») — از برچسب title استفاده می‌شود.
- **پی‌وال، صادقانه (احتیاطی، تأییدنشده):** در هیچ‌یک از دو مقالهٔ نمونه‌برداری‌شده نشانی از «ComputerBase Plus» نبود (هر دو رایگان بودند) و فید هم پرچم پریمیوم ندارد، پس هیچ مقالهٔ پولی‌ای قابل نمونه‌برداری نبود. اگر صفحه‌ای نشان Plus / مخصوص اعضا داشته باشد و متن `<article>` آن پس از فیلتر خالی باشد، `computerbase_get_article` مقدار `paywalled: true` با فقط خلاصه به‌عنوان متن برمی‌گرداند — هرگز متن ساختگی. این شاخه پیاده شده و با یک فیکسچر مصنوعی تست شده است.
- داده‌ها: فیدهای عمومی Atom و صفحات مقالهٔ ComputerBase — بدون کلید، بدون ورود، فقط‌خواندنی.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — آفلاین، دو فید واقعی ضبط‌شده (اخبار + دانلودها) و دو صفحهٔ مقالهٔ واقعی (یک مقالهٔ خبری و یک مقالهٔ آزمایشی) را تجزیه می‌کند؛ شاخهٔ پی‌وال از یک صفحهٔ مصنوعی کوچک استفاده می‌کند
- `tests/test_live.py` — درخواست‌های زندهٔ محتاطانه به computerbase.de

تست‌ها: ۳۲ از ۳۲ سبز (۲۴ آفلاین + ۸ زنده، ۲۸ نوامبر ۲۰۲۶).

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — رایگان برای استفادهٔ شخصی و غیرتجاری؛ استفادهٔ تجاری نیازمند مجوز جداگانه است (به LICENSE مراجعه کنید).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
