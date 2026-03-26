"""Конфігурація додатку: кольори, константи."""

APP_TITLE = "Web Under The Hood — Навчальний емулятор браузера"
APP_WIDTH = 1200
APP_HEIGHT = 820

C = {
    "bg": "#0f172a", "bg_panel": "#1e293b", "bg_dark": "#0a0e1a",
    "bg_input": "#334155", "text": "#e2e8f0", "text_dim": "#94a3b8",
    "text_muted": "#64748b", "accent": "#38bdf8", "border": "#334155",
    "green": "#22c55e", "red": "#ef4444", "yellow": "#f59e0b",
    "purple": "#8b5cf6", "pink": "#ec4899", "orange": "#f97316",
    "cyan": "#06b6d4", "blue": "#3b82f6",
}

PHASE_COLORS = {"dns": "#8b5cf6", "connect": "#22c55e", "tls": "#f59e0b", "ttfb": "#94a3b8", "download": "#3b82f6"}

RES_COLORS = {
    "CSS": "#a855f7", "JS": "#f59e0b", "Image": "#22c55e", "Font": "#ec4899",
    "Favicon": "#ec4899", "preconnect": "#3b82f6", "dns-prefetch": "#8b5cf6",
    "preload": "#06b6d4", "HTML": "#ef4444", "Other": "#64748b",
}

STEPS = [
    {"id": "url", "label": "URL-аналіз", "icon": "\U0001f517", "color": C["yellow"]},
    {"id": "dns", "label": "DNS", "icon": "\U0001f310", "color": C["purple"]},
    {"id": "http_req", "label": "HTTP-запит", "icon": "\U0001f4e4", "color": C["blue"]},
    {"id": "http_res", "label": "Відповідь", "icon": "\U0001f4e5", "color": C["green"]},
    {"id": "html", "label": "HTML-код", "icon": "\U0001f4c4", "color": C["pink"]},
    {"id": "dom", "label": "DOM-дерево", "icon": "\U0001f333", "color": C["green"]},
    {"id": "resources", "label": "Ресурси", "icon": "\U0001f4e6", "color": C["orange"]},
    {"id": "css", "label": "CSS-стилі", "icon": "\U0001f3a8", "color": "#a855f7"},
    {"id": "render", "label": "Рендеринг", "icon": "\U0001f5a5", "color": C["cyan"]},
]

EXPLANATIONS = {
    "url": "Браузер розбирає URL: протокол, домен, порт, шлях.",
    "dns": "DNS перетворює доменне ім'я на IP-адресу сервера.",
    "http_req": "Формується HTTP-запит із заголовками та надсилається на сервер.",
    "http_res": "Сервер повертає статус-код, заголовки та HTML-код.",
    "html": "Сирий HTML — текстова інструкція для побудови сторінки.",
    "dom": "HTML-парсер будує DOM — дерево, де кожен тег = вузол.",
    "resources": "Знаходяться CSS, JS, зображення — кожен = окремий HTTP-запит.",
    "css": "CSS-правила визначають вигляд через каскад та специфічність.",
    "render": "Render = DOM + CSS. Layout → Paint → Composite.",
}

DARK_QSS = """
QMainWindow, QWidget { background-color: #0f172a; color: #e2e8f0; }
QTabWidget::pane { border: 1px solid #334155; background: #1e293b; }
QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 6px 14px; border: 1px solid #334155; border-bottom: none; margin-right: 2px; }
QTabBar::tab:selected { background: #334155; color: #38bdf8; font-weight: bold; }
QLineEdit { background: #334155; color: #e2e8f0; border: 1px solid #475569; border-radius: 4px; padding: 6px 10px; font-size: 13px; }
QPushButton { background: #334155; color: #e2e8f0; border: 1px solid #475569; border-radius: 4px; padding: 6px 14px; font-weight: bold; }
QPushButton:hover { background: #475569; }
QPushButton#loadBtn { background: #22c55e; color: #0f172a; border: none; font-size: 13px; }
QPushButton#loadBtn:hover { background: #16a34a; }
QTreeView { background: #0f172a; color: #e2e8f0; border: 1px solid #334155; }
QTreeView::item:selected { background: #1e3a5f; }
QHeaderView::section { background: #1e293b; color: #94a3b8; border: 1px solid #334155; padding: 4px; }
QTextEdit, QPlainTextEdit { background: #0a0e1a; color: #cbd5e1; border: 1px solid #1e293b; font-family: Consolas, monospace; font-size: 11px; }
QScrollBar:vertical { background: #0f172a; width: 8px; }
QScrollBar::handle:vertical { background: #334155; border-radius: 4px; min-height: 20px; }
QScrollBar:horizontal { background: #0f172a; height: 8px; }
QScrollBar::handle:horizontal { background: #334155; border-radius: 4px; }
QSplitter::handle { background: #334155; }
QLabel { color: #e2e8f0; }
QLabel#muted { color: #64748b; }
QLabel#accent { color: #38bdf8; }
"""
