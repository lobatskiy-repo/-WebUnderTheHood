# Web Under The Hood — Навчальний емулятор браузера

Інтерактивний додаток на Python, що візуалізує внутрішню роботу браузера
на прикладі реальних веб-сторінок.

## Встановлення

```bash
pip install -r requirements.txt
```

## Запуск

```bash
python main.py
```

## Можливості

- **9 етапів конвеєра**: URL → DNS → HTTP запит/відповідь → HTML → DOM → Ресурси → CSS → Рендеринг
- **🔍 Elements Inspector**: DOM-дерево з атрибутами та деталями елементів
- **📡 Network Waterfall**: діаграма завантаження ресурсів з фазами (DNS/TCP/TLS/TTFB/Download)
- **⏱ Performance Timeline**: часова шкала з метриками (TTFB, Total, HTML size)
- **🔒 Security Inspector**: 8 перевірок заголовків безпеки зі scoring
- **📊 SEO Analyzer**: 11 перевірок + Google Preview

## Тестування

```bash
python tests/test_core.py
```

## Структура

```
web_under_the_hood/
├── main.py              # Точка входу
├── config.py            # Кольори, стилі, константи
├── core/                # Ядро
│   ├── models.py        # Dataclass-и
│   ├── pipeline.py      # Оркестрація етапів
│   ├── dns_resolver.py  # DNS-резолюція
│   ├── http_client.py   # HTTP-запити
│   ├── html_parser.py   # HTML → DOM
│   └── resource_extractor.py
├── tools/               # Інструменти
│   ├── security_inspector.py
│   └── seo_analyzer.py
├── gui/                 # Інтерфейс (PyQt5)
│   └── app.py           # Головне вікно
└── tests/
    └── test_core.py
```

## Технології

- Python 3.10+, PyQt5, requests, BeautifulSoup4
