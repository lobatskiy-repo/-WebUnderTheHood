#!/usr/bin/env python3
"""
Web Under The Hood — Навчальний емулятор браузера.

Інтерактивний додаток, що візуалізує внутрішню роботу браузера:
DNS-резолюція, HTTP-запити, HTML-парсинг, DOM-дерево, CSS,
рендеринг, аналіз безпеки та SEO.

Автор: Студент спеціальності 014.09 Середня освіта (Інформатика)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.app import run_app


if __name__ == "__main__":
    run_app()
