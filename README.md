# Locale Lantern

**Catch broken Arabic game translations before shipping.** A small offline Python 3.10+ checker for nested JSON catalogs and multilingual CSV tables. MIT licensed. No installs beyond Python, no accounts, no network calls.

## بالعربي

تفحص الأداة ملفات ترجمة الألعاب محلياً وتعرض الأخطاء حسب مفتاح النص. مثلاً إذا تغيّر رقم المتغيّر من `{0}` إلى `{1}` أثناء الترجمة، يبيّن التقرير مكان المشكلة. الأداة ما تعدّل ملفاتك. افتح التقرير بمتصفحك بعد التشغيل.

## Try it

Download the [source ZIP](https://github.com/TwinsStudi0/Locale-Lantern/archive/refs/heads/main.zip), extract it and open a terminal in the extracted folder. On Windows you can use py instead of python.

    python lantern.py --demo --html demo.html

The demo deliberately fails with exit 1. Open demo.html to see the four findings. Choose a fresh filename each run to protect existing reports.

| Key | Problem | Suggested fix |
| --- | --- | --- |
| score | Score {0} became النقاط {1} | Restore {0} |
| shop | Unclosed bold text | Add the closing tag |
| resume | Missing translation | Add استئناف |
| pause | English text remains | Review whether إيقاف مؤقت fits |

Run the passing example and the unit tests next.

    python lantern.py --csv example.csv
    python -m unittest -v

## Check your game

    python lantern.py --json en.json ar.json --html review.html
    python lantern.py --csv strings.csv --source en --target ar --strict

Use UTF-8. CSV requires a key column first, then unique language headers. JSON accepts objects with string leaves. Nested keys appear as JSON Pointer paths. In JSON mode the first file is the source and --target controls language-specific warnings.

Output is JSON on standard output. Exit 0 means no blocking findings, 1 means errors or strict-mode warnings, and 2 means invalid input or an I/O failure. For CI, run the same command in your test step and check the exit status.

## Coverage and limits

- Errors include missing or blank translations, changed placeholder counts, reordered unnumbered printf arguments of different types, broken simple formatting tags and suspicious direction controls.
- Checks common brace placeholders, simple printf patterns, and paired b, i, u, s, color, size and link tags. Named and numbered placeholders can move.
- Extra keys, changed line breaks and Latin words without Arabic letters in Arabic targets are warnings. Acronyms can trigger warnings. Other languages can use --target fr or a matching locale.
- No ICU plural parser, language quality scoring, font shaping or visual layout simulation. Identical placeholders cannot reveal a semantic swap. Review results in your engine.
- Reports contain keys and placeholder details. Review them before sharing.

## Contributing

Small reproducible examples and tests are welcome. Use invented strings so unpublished dialogue stays private.
