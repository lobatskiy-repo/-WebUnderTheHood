"""Головне вікно додатку — PyQt5 GUI."""

import sys
import threading
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QLineEdit, QSplitter, QTextEdit,
    QTreeWidget, QTreeWidgetItem, QTableWidget, QTableWidgetItem,
    QStackedWidget, QFrame, QScrollArea, QProgressBar, QHeaderView,
    QSizePolicy,
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QTimer, QUrl
from PyQt5.QtGui import QColor, QPainter, QFont, QPen, QBrush

try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False

from config import C, STEPS, EXPLANATIONS, DARK_QSS, RES_COLORS, PHASE_COLORS
from config import APP_TITLE, APP_WIDTH, APP_HEIGHT
from core.models import PageData
from core.pipeline import load_page
from tools.security_inspector import analyze_security, calculate_score
from tools.seo_analyzer import analyze_seo
from bs4 import BeautifulSoup


# ═══════ SIGNALS FOR THREAD COMMUNICATION ═══════
class LoadSignals(QObject):
    finished = pyqtSignal(object)
    error = pyqtSignal(str)


# ═══════ WATERFALL CANVAS ═══════
class WaterfallCanvas(QWidget):
    """Network Waterfall — горизонтальні смуги для кожного ресурсу."""

    def __init__(self):
        super().__init__()
        self.resources = []
        self.setMinimumHeight(200)

    def set_data(self, resources):
        self.resources = resources
        self.setMinimumHeight(max(200, len(resources) * 26 + 60))
        self.update()

    def paintEvent(self, event):
        if not self.resources:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        row_h = 24
        name_w = 200
        type_w = 55
        time_w = 60
        bar_start = name_w + type_w + 10
        bar_area = self.width() - bar_start - time_w - 20

        max_time = max((r.time_ms for r in self.resources if r.time_ms > 0), default=1) or 1

        # Header
        p.setPen(QColor(C["text_muted"]))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(10, 14, "Resource")
        p.drawText(name_w + 5, 14, "Type")
        p.drawText(bar_start, 14, "Timeline")
        p.drawText(self.width() - time_w - 10, 14, "Time")
        p.setPen(QColor(C["border"]))
        p.drawLine(0, 20, self.width(), 20)

        for i, res in enumerate(self.resources):
            y = i * row_h + 30

            # Name
            p.setPen(QColor(C["text_dim"]))
            p.setFont(QFont("Consolas", 9))
            name = res.short_name
            p.drawText(10, y + 16, name)

            # Type badge
            color = QColor(RES_COLORS.get(res.res_type, C["text_muted"]))
            p.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 30)))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(name_w + 2, y + 3, type_w - 4, 18, 3, 3)
            p.setPen(color)
            p.setFont(QFont("Consolas", 8))
            p.drawText(name_w + 6, y + 16, res.res_type)

            # Waterfall bar
            if res.time_ms > 0:
                total_bar_w = (res.time_ms / max_time) * bar_area * 0.8
                x = bar_start

                if res.phases:
                    for phase_name, dur, phase_color in res.phases:
                        w = max((dur / res.time_ms) * total_bar_w, 2) if res.time_ms > 0 else 2
                        p.setBrush(QBrush(QColor(phase_color)))
                        p.setPen(Qt.NoPen)
                        p.drawRoundedRect(int(x), y + 5, int(w), 14, 2, 2)
                        x += w
                else:
                    p.setBrush(QBrush(QColor(C["accent"])))
                    p.setPen(Qt.NoPen)
                    p.drawRoundedRect(bar_start, y + 5, int(total_bar_w), 14, 2, 2)

            # Time
            p.setPen(QColor(C["text_muted"]))
            p.setFont(QFont("Consolas", 8))
            p.drawText(self.width() - time_w - 10, y + 16, f"{res.time_ms:.0f}ms" if res.time_ms > 0 else "—")

        # Legend
        ly = len(self.resources) * row_h + 40
        p.setFont(QFont("Segoe UI", 8))
        lx = 10
        for name, color in PHASE_COLORS.items():
            p.setBrush(QBrush(QColor(color)))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(lx, ly, 12, 12, 2, 2)
            p.setPen(QColor(C["text_muted"]))
            label = {"dns": "DNS", "connect": "TCP", "tls": "TLS", "ttfb": "TTFB", "download": "Download"}[name]
            p.drawText(lx + 16, ly + 10, label)
            lx += 75

        p.end()


# ═══════ TIMELINE CANVAS ═══════
class TimelineCanvas(QWidget):
    """Performance Timeline — горизонтальна шкала часу."""

    def __init__(self):
        super().__init__()
        self.data = None
        self.setFixedHeight(100)

    def set_data(self, data: PageData):
        self.data = data
        self.update()

    def paintEvent(self, event):
        if not self.data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        d = self.data
        w = self.width() - 20
        h = self.height()

        total = d.total_time_ms if d.total_time_ms > 0 else 1
        dns_t = d.dns.time_ms
        fetch_t = d.fetch_time_ms

        phases = [
            ("DNS", dns_t, C["purple"]),
            ("HTTP", fetch_t * 0.3, C["blue"]),
            ("Download", fetch_t * 0.5, C["green"]),
            ("Parse", fetch_t * 0.2, C["pink"]),
        ]

        # Background
        p.setBrush(QBrush(QColor(C["bg_dark"])))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, self.width(), h, 6, 6)

        # Title
        p.setPen(QColor(C["text_muted"]))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(10, 14, f"Performance Timeline — Total: {d.total_time_ms:.0f}ms")

        # Time scale
        bar_y = 28
        bar_h = 22
        x = 10
        for name, duration, color in phases:
            bw = max((duration / total) * w, 4)
            p.setBrush(QBrush(QColor(color)))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(int(x), bar_y, int(bw), bar_h, 3, 3)

            p.setPen(QColor("#ffffff"))
            p.setFont(QFont("Consolas", 7, QFont.Bold))
            if bw > 40:
                p.drawText(int(x + 4), bar_y + 15, f"{name} {duration:.0f}ms")
            x += bw

        # Metrics
        metrics = [
            ("DNS", f"{dns_t:.0f}ms", C["purple"]),
            ("TTFB", f"{fetch_t:.0f}ms", C["yellow"]),
            ("Total", f"{total:.0f}ms", C["accent"]),
            ("HTML", f"{d.html_size / 1024:.1f}KB", C["pink"]),
        ]
        mx = 10
        for label, val, color in metrics:
            p.setPen(QColor(C["text_muted"]))
            p.setFont(QFont("Segoe UI", 7))
            p.drawText(mx, bar_y + bar_h + 20, label)
            p.setPen(QColor(color))
            p.setFont(QFont("Consolas", 12, QFont.Bold))
            p.drawText(mx, bar_y + bar_h + 38, val)
            mx += w // 4

        p.end()


# ═══════ SECURITY WIDGET ═══════
class SecurityWidget(QWidget):
    """Security Inspector — таблиця перевірок."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.score_label = QLabel("Завантажте сторінку для аналізу")
        self.score_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.score_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.score_label)
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["", "Перевірка", "Значення", "Пояснення"])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

    def set_data(self, url, headers):
        checks = analyze_security(url, headers)
        score = calculate_score(checks)
        emoji = "🟢" if score >= 8 else "🟡" if score >= 5 else "🔴"
        label = "ВІДМІННО" if score >= 8 else "ДОБРЕ" if score >= 5 else "ПОТРЕБУЄ УВАГИ"
        self.score_label.setText(f"{emoji}  Security Score: {score}/10 — {label}")
        self.score_label.setStyleSheet(f"color: {C['green'] if score >= 8 else C['yellow'] if score >= 5 else C['red']};")

        self.table.setRowCount(len(checks))
        for i, c in enumerate(checks):
            icon = {"pass": "✅", "warn": "⚠️", "fail": "❌"}.get(c.status, "?")
            color = {"pass": C["green"], "warn": C["yellow"], "fail": C["red"]}.get(c.status, C["text"])

            self.table.setItem(i, 0, QTableWidgetItem(icon))
            name_item = QTableWidgetItem(c.name)
            name_item.setForeground(QColor(color))
            self.table.setItem(i, 1, name_item)
            self.table.setItem(i, 2, QTableWidgetItem(c.value))
            self.table.setItem(i, 3, QTableWidgetItem(c.explanation))
            self.table.setRowHeight(i, 32)

        self.table.resizeColumnsToContents()
        self.table.setColumnWidth(0, 30)


# ═══════ SEO WIDGET ═══════
class SEOWidget(QWidget):
    """SEO Analyzer — перевірки + Google Preview."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        self.preview_frame = QFrame()
        self.preview_frame.setStyleSheet(f"background: {C['bg_dark']}; border: 1px solid {C['border']}; border-radius: 6px; padding: 10px;")
        preview_layout = QVBoxLayout(self.preview_frame)
        self.preview_title = QLabel("Google Preview")
        self.preview_title.setFont(QFont("Segoe UI", 8))
        self.preview_title.setStyleSheet(f"color: {C['text_muted']};")
        preview_layout.addWidget(self.preview_title)
        self.g_title = QLabel("")
        self.g_title.setFont(QFont("Segoe UI", 14))
        self.g_title.setStyleSheet("color: #1a0dab;")
        self.g_title.setWordWrap(True)
        preview_layout.addWidget(self.g_title)
        self.g_url = QLabel("")
        self.g_url.setFont(QFont("Segoe UI", 10))
        self.g_url.setStyleSheet("color: #006621;")
        preview_layout.addWidget(self.g_url)
        self.g_desc = QLabel("")
        self.g_desc.setFont(QFont("Segoe UI", 10))
        self.g_desc.setStyleSheet("color: #545454;")
        self.g_desc.setWordWrap(True)
        preview_layout.addWidget(self.g_desc)
        layout.addWidget(self.preview_frame)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["", "Параметр", "Значення", "Рекомендація"])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

    def set_data(self, html, url):
        soup = BeautifulSoup(html, "html.parser")
        checks, og = analyze_seo(soup, url)

        # Google preview
        title = soup.find("title")
        title_text = title.string.strip() if title and title.string else url
        desc_tag = soup.find("meta", attrs={"name": "description"})
        desc_text = desc_tag.get("content", "") if desc_tag else ""
        self.g_title.setText(title_text[:60])
        self.g_url.setText(url[:70])
        self.g_desc.setText(desc_text[:160] if desc_text else "Опис не вказано")

        # Table
        self.table.setRowCount(len(checks))
        for i, c in enumerate(checks):
            icon = {"pass": "✅", "warn": "⚠️", "fail": "❌"}.get(c.status, "?")
            color = {"pass": C["green"], "warn": C["yellow"], "fail": C["red"]}.get(c.status)
            self.table.setItem(i, 0, QTableWidgetItem(icon))
            name_item = QTableWidgetItem(c.name)
            name_item.setForeground(QColor(color))
            self.table.setItem(i, 1, name_item)
            self.table.setItem(i, 2, QTableWidgetItem(c.value))
            self.table.setItem(i, 3, QTableWidgetItem(c.hint))
            self.table.setRowHeight(i, 30)
        self.table.resizeColumnsToContents()
        self.table.setColumnWidth(0, 30)


# ═══════ MAIN WINDOW ═══════
class MainWindow(QMainWindow):
    """Головне вікно додатку."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setMinimumSize(APP_WIDTH, APP_HEIGHT)
        self.page_data = None
        self.signals = LoadSignals()
        self.signals.finished.connect(self._on_loaded)
        self.signals.error.connect(self._on_error)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(4)

        # ── Header ──
        header = QHBoxLayout()
        title_label = QLabel(f"⟨ Web Under The Hood ⟩")
        title_label.setFont(QFont("Consolas", 14, QFont.Bold))
        title_label.setStyleSheet(f"color: {C['accent']};")
        header.addWidget(title_label)
        sub_label = QLabel("Навчальний емулятор браузера")
        sub_label.setFont(QFont("Segoe UI", 9))
        sub_label.setStyleSheet(f"color: {C['text_muted']};")
        header.addWidget(sub_label)
        header.addStretch()
        main_layout.addLayout(header)

        # ── URL Bar ──
        url_layout = QHBoxLayout()
        lock_label = QLabel("🔒")
        url_layout.addWidget(lock_label)
        self.url_input = QLineEdit("https://example.com")
        self.url_input.setFont(QFont("Consolas", 12))
        self.url_input.returnPressed.connect(self._load)
        url_layout.addWidget(self.url_input)
        self.load_btn = QPushButton("Завантажити")
        self.load_btn.setObjectName("loadBtn")
        self.load_btn.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.load_btn.setFixedWidth(130)
        self.load_btn.clicked.connect(self._load)
        url_layout.addWidget(self.load_btn)
        main_layout.addLayout(url_layout)

        # ── Quick links ──
        quick = QHBoxLayout()
        quick.addWidget(QLabel("Демо:"))
        for site in ["https://example.com", "https://httpbin.org/html", "https://info.cern.ch"]:
            btn = QPushButton(site.replace("https://", ""))
            btn.setStyleSheet(f"font-size: 10px; padding: 2px 8px; background: {C['bg_dark']};")
            btn.clicked.connect(lambda _, u=site: (self.url_input.setText(u), self._load()))
            quick.addWidget(btn)
        quick.addStretch()
        main_layout.addLayout(quick)

        # ── Status ──
        self.status_label = QLabel("Введіть URL та натисніть «Завантажити»")
        self.status_label.setFont(QFont("Segoe UI", 10))
        self.status_label.setStyleSheet(f"color: {C['text_muted']}; padding: 4px;")
        main_layout.addWidget(self.status_label)

        # ── Pipeline steps ──
        self.steps_layout = QHBoxLayout()
        self.step_buttons = []
        for i, step in enumerate(STEPS):
            btn = QPushButton(f"{step['icon']} {step['label']}")
            btn.setFont(QFont("Segoe UI", 9))
            btn.setStyleSheet(f"background: {C['bg_dark']}; color: {C['text_muted']}; border: 1px solid {C['border']}; border-radius: 4px; padding: 4px 8px;")
            btn.clicked.connect(lambda _, idx=i: self._show_step(idx))
            btn.setEnabled(False)
            self.steps_layout.addWidget(btn)
            self.step_buttons.append(btn)
        main_layout.addLayout(self.steps_layout)

        # ── Main Content Area (splitter) ──
        splitter = QSplitter(Qt.Horizontal)

        # Left: Step content
        self.step_stack = QStackedWidget()
        self._build_step_pages()
        splitter.addWidget(self.step_stack)

        # Right: Tools tabs
        self.tools_tabs = QTabWidget()

        # Elements tab
        self.dom_tree = QTreeWidget()
        self.dom_tree.setHeaderLabels(["Тег", "id", "class", "text"])
        self.dom_tree.setColumnWidth(0, 180)
        self.dom_tree.setColumnWidth(1, 80)
        self.dom_tree.setColumnWidth(2, 120)
        self.dom_tree.itemClicked.connect(self._on_dom_click)
        elements_widget = QWidget()
        el_layout = QVBoxLayout(elements_widget)
        el_layout.setContentsMargins(2, 2, 2, 2)
        el_layout.addWidget(self.dom_tree)
        self.element_detail = QTextEdit()
        self.element_detail.setReadOnly(True)
        self.element_detail.setMaximumHeight(120)
        self.element_detail.setFont(QFont("Consolas", 10))
        el_layout.addWidget(self.element_detail)
        self.tools_tabs.addTab(elements_widget, "🔍 Elements")

        # Network tab
        self.waterfall_scroll = QScrollArea()
        self.waterfall_canvas = WaterfallCanvas()
        self.waterfall_scroll.setWidget(self.waterfall_canvas)
        self.waterfall_scroll.setWidgetResizable(True)
        self.tools_tabs.addTab(self.waterfall_scroll, "📡 Network")

        # Security tab
        self.security_widget = SecurityWidget()
        self.tools_tabs.addTab(self.security_widget, "🔒 Security")

        # SEO tab
        self.seo_widget = SEOWidget()
        self.tools_tabs.addTab(self.seo_widget, "📊 SEO")

        # Preview tab
        if HAS_WEBENGINE:
            self.preview_view = QWebEngineView()
            self.preview_view.setUrl(QUrl("about:blank"))
            self.tools_tabs.addTab(self.preview_view, "🌐 Preview")
        else:
            self.preview_view = None
            preview_placeholder = QLabel("PyQtWebEngine не встановлено.\npip install PyQtWebEngine")
            preview_placeholder.setAlignment(Qt.AlignCenter)
            preview_placeholder.setStyleSheet(f"color: {C['text_muted']};")
            self.tools_tabs.addTab(preview_placeholder, "🌐 Preview")

        splitter.addWidget(self.tools_tabs)
        splitter.setSizes([500, 500])
        main_layout.addWidget(splitter, 1)

        # ── Timeline ──
        self.timeline = TimelineCanvas()
        main_layout.addWidget(self.timeline)

    def _build_step_pages(self):
        """Створює сторінки для кожного етапу."""
        for step in STEPS:
            page = QWidget()
            layout = QVBoxLayout(page)
            layout.setContentsMargins(4, 4, 4, 4)

            # Explanation
            exp_label = QLabel(f"{step['icon']} Етап: {step['label']}")
            exp_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
            exp_label.setStyleSheet(f"color: {step['color']};")
            layout.addWidget(exp_label)

            desc_label = QLabel(EXPLANATIONS.get(step["id"], ""))
            desc_label.setFont(QFont("Segoe UI", 9))
            desc_label.setStyleSheet(f"color: {C['text_muted']};")
            desc_label.setWordWrap(True)
            layout.addWidget(desc_label)

            # Content area
            content = QTextEdit()
            content.setReadOnly(True)
            content.setFont(QFont("Consolas", 10))
            content.setObjectName(f"step_{step['id']}")
            layout.addWidget(content)

            self.step_stack.addWidget(page)

        # Empty page
        empty = QWidget()
        el = QVBoxLayout(empty)
        el.addWidget(QLabel("Введіть URL та натисніть «Завантажити»"))
        self.step_stack.addWidget(empty)
        self.step_stack.setCurrentIndex(len(STEPS))

    def _find_step_content(self, step_id):
        """Знаходить QTextEdit для конкретного етапу."""
        for i in range(self.step_stack.count()):
            page = self.step_stack.widget(i)
            te = page.findChild(QTextEdit, f"step_{step_id}")
            if te:
                return te
        return None

    # ═══════ LOADING ═══════

    def _load(self):
        url = self.url_input.text().strip()
        if not url:
            return
        if not url.startswith("http"):
            url = "https://" + url
            self.url_input.setText(url)

        self.load_btn.setEnabled(False)
        self.load_btn.setText("⏳...")
        self.status_label.setText(f"Завантажуємо {url}...")
        self.status_label.setStyleSheet(f"color: {C['accent']};")

        def worker():
            try:
                data = load_page(url)
                self.signals.finished.emit(data)
            except Exception as e:
                self.signals.error.emit(str(e))

        t = threading.Thread(target=worker, daemon=True)
        t.start()

    def _on_loaded(self, data: PageData):
        self.page_data = data
        self.load_btn.setEnabled(True)
        self.load_btn.setText("Завантажити")

        if data.error:
            self.status_label.setText(f"⚠ {data.error}")
            self.status_label.setStyleSheet(f"color: {C['red']};")
            return

        self.status_label.setText(
            f"✓ {data.title} — {data.status_code} OK — "
            f"{data.html_size / 1024:.1f}KB — {data.total_time_ms:.0f}ms — "
            f"{len(data.resources)} ресурсів"
        )
        self.status_label.setStyleSheet(f"color: {C['green']};")

        # Enable step buttons
        for btn in self.step_buttons:
            btn.setEnabled(True)

        # Fill all steps
        self._fill_steps(data)

        # Fill tools
        self._fill_dom_tree(data)
        self._fill_waterfall(data)
        self.security_widget.set_data(data.url_parts.raw, data.response_headers)
        self.seo_widget.set_data(data.html, data.url_parts.raw)
        self.timeline.set_data(data)

        # Preview
        if HAS_WEBENGINE and self.preview_view:
            self.preview_view.setUrl(QUrl(data.url_parts.raw))

        # Show first step
        self._show_step(0)

    def _on_error(self, msg):
        self.load_btn.setEnabled(True)
        self.load_btn.setText("Завантажити")
        self.status_label.setText(f"❌ Помилка: {msg}")
        self.status_label.setStyleSheet(f"color: {C['red']};")

    # ═══════ FILL STEPS ═══════

    def _fill_steps(self, d: PageData):
        # URL
        te = self._find_step_content("url")
        if te:
            u = d.url_parts
            te.setHtml(f"""
            <div style="font-family:Consolas; font-size:13px; line-height:2;">
            <span style="background:#3b82f622; color:#60a5fa; padding:2px 6px;">{u.scheme}://</span>
            <span style="background:#8b5cf622; color:#a78bfa; padding:2px 6px;">{u.hostname}</span>
            <span style="background:#22c55e22; color:#34d399; padding:2px 6px;">:{u.port}</span>
            <span style="background:#f59e0b22; color:#fbbf24; padding:2px 6px;">{u.path}</span>
            </div>
            <br>
            <table style="font-size:12px; color:#94a3b8;">
            <tr><td style="color:#60a5fa; padding-right:16px;"><b>Протокол</b></td><td>{u.scheme} — {'шифрування' if u.scheme == 'https' else 'відкритий'}</td></tr>
            <tr><td style="color:#a78bfa;"><b>Домен</b></td><td>{u.hostname}</td></tr>
            <tr><td style="color:#34d399;"><b>Порт</b></td><td>{u.port}</td></tr>
            <tr><td style="color:#fbbf24;"><b>Шлях</b></td><td>{u.path or '/'}</td></tr>
            </table>
            """)

        # DNS
        te = self._find_step_content("dns")
        if te:
            records = ", ".join(d.dns.records[:5]) if d.dns.records else d.dns.ip
            te.setHtml(f"""
            <div style="font-size:13px; text-align:center; margin:20px 0;">
            <span style="color:#a78bfa; font-size:14px; font-weight:bold;">{d.dns.hostname}</span>
            <span style="color:#64748b; font-size:18px;"> → </span>
            <span style="color:#f59e0b;">DNS Server</span>
            <span style="color:#64748b; font-size:18px;"> → </span>
            <span style="color:#22c55e; font-size:14px; font-weight:bold;">{d.dns.ip}</span>
            </div>
            <div style="font-size:11px; color:#94a3b8; font-family:Consolas;">
            <div>1. Кеш браузера → не знайдено</div>
            <div>2. Кеш ОС (hosts файл) → не знайдено</div>
            <div>3. DNS-resolver → запит</div>
            <div>4. Root → TLD → Authoritative</div>
            <div style="color:#22c55e;">5. ✓ Відповідь: {d.dns.ip} за {d.dns.time_ms:.1f}ms</div>
            </div>
            <br><div style="color:#64748b;">IP-адреси: {records}</div>
            """)

        # HTTP Request
        te = self._find_step_content("http_req")
        if te:
            hdrs = "".join(f'<div><span style="color:#60a5fa;">{k}</span>: {v}</div>' for k, v in d.request_headers.items())
            te.setHtml(f"""
            <div style="font-family:Consolas; font-size:13px; color:#3b82f6; font-weight:bold; margin-bottom:10px;
                 background:#1e293b; padding:6px 10px; border-radius:4px;">
            GET {d.url_parts.path or '/'} HTTP/1.1
            </div>
            <div style="font-family:Consolas; font-size:11px; color:#cbd5e1;">{hdrs}</div>
            """)

        # HTTP Response
        te = self._find_step_content("http_res")
        if te:
            sc = d.status_code
            sc_color = "#22c55e" if sc < 300 else "#f59e0b" if sc < 400 else "#ef4444"
            hdrs = "".join(f'<div><span style="color:#34d399;">{k}</span>: {v}</div>' for k, v in list(d.response_headers.items())[:15])
            te.setHtml(f"""
            <div style="font-family:Consolas; font-size:13px; font-weight:bold; margin-bottom:10px;
                 background:#1e293b; padding:6px 10px; border-radius:4px;">
            <span style="color:{sc_color};">HTTP/1.1 {sc} {'OK' if sc == 200 else ''}</span>
            <span style="color:#64748b; margin-left:12px;">⏱ {d.fetch_time_ms:.0f}ms</span>
            </div>
            <div style="font-family:Consolas; font-size:10px; color:#cbd5e1;">{hdrs}</div>
            """)

        # HTML
        te = self._find_step_content("html")
        if te:
            escaped = d.html[:5000].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            lines = escaped.split("\n")
            numbered = "".join(f'<div><span style="color:#334155;">{i+1:4d}</span>  {line}</div>' for i, line in enumerate(lines[:80]))
            te.setHtml(f"""
            <div style="color:#64748b; margin-bottom:6px;">
            {d.html_size / 1024:.1f} KB · {len(d.html.splitlines())} рядків · Заголовок: {d.title}
            </div>
            <div style="font-family:Consolas; font-size:10px; color:#cbd5e1; white-space:pre;">{numbered}</div>
            {'<div style="color:#475569; font-style:italic;">… ще рядки</div>' if len(lines) > 80 else ''}
            """)

        # DOM
        te = self._find_step_content("dom")
        if te:
            total_tags = sum(d.tag_counts.values())
            unique = len(d.tag_counts)
            top = sorted(d.tag_counts.items(), key=lambda x: -x[1])[:10]
            top_str = ", ".join(f"{t}: {c}" for t, c in top)
            te.setHtml(f"""
            <div style="color:#22c55e; font-size:13px; font-weight:bold; margin-bottom:8px;">
            DOM: {total_tags} тегів, {unique} унікальних
            </div>
            <div style="color:#94a3b8; font-size:11px; margin-bottom:8px;">
            Найчастіші: {top_str}
            </div>
            <div style="color:#64748b; font-size:10px;">
            Дерево DOM доступне у вкладці <b>🔍 Elements</b> праворуч →
            </div>
            """)

        # Resources
        te = self._find_step_content("resources")
        if te:
            grouped = {}
            for r in d.resources:
                grouped[r.res_type] = grouped.get(r.res_type, 0) + 1
            summary = " · ".join(f'<span style="color:{RES_COLORS.get(t, "#64748b")};">{t}: {c}</span>' for t, c in grouped.items())
            rows = "".join(
                f'<div><span style="color:{RES_COLORS.get(r.res_type, "#64748b")}; font-weight:bold;">[{r.res_type}]</span> '
                f'<span style="color:#94a3b8;">&lt;{r.element}&gt;</span> '
                f'<span style="color:#cbd5e1;">{r.url[:80]}</span></div>'
                for r in d.resources[:40]
            )
            te.setHtml(f"""
            <div style="font-size:12px; margin-bottom:8px;">{summary} · Всього: <b>{len(d.resources)}</b></div>
            <div style="font-family:Consolas; font-size:10px; line-height:1.6;">{rows}</div>
            <div style="color:#64748b; font-size:10px; margin-top:8px;">Waterfall-діаграма у вкладці <b>📡 Network</b> →</div>
            """)

        # CSS
        te = self._find_step_content("css")
        if te:
            if d.css_blocks:
                blocks_html = ""
                for block in d.css_blocks[:3]:
                    escaped = block.text[:1500].replace("&", "&amp;").replace("<", "&lt;")
                    blocks_html += f"""
                    <div style="color:#a855f7; font-weight:bold; margin-top:10px;">{block.source} ({block.rule_count} правил)</div>
                    <div style="font-family:Consolas; font-size:10px; color:#cbd5e1; white-space:pre; margin-top:4px;">{escaped}</div>
                    """
                te.setHtml(blocks_html)
            else:
                ext_css = [r for r in d.resources if r.res_type == "CSS"]
                links = "".join(f'<div style="color:#a855f7;">→ {r.url}</div>' for r in ext_css)
                te.setHtml(f"""
                <div style="color:#94a3b8; margin-bottom:8px;">Вбудованих &lt;style&gt; блоків не знайдено. Стилі у зовнішніх файлах:</div>
                <div style="font-family:Consolas; font-size:11px;">{links or 'CSS-файлів не знайдено'}</div>
                <div style="color:#64748b; margin-top:10px;">💡 Зовнішні CSS блокують рендеринг (render-blocking resource).</div>
                """)

        # Render
        te = self._find_step_content("render")
        if te:
            te.setHtml(f"""
            <div style="font-size:13px; color:#06b6d4; font-weight:bold; margin-bottom:12px;">
            Render Pipeline: DOM + CSSOM → Render Tree → Layout → Paint → Composite
            </div>
            <div style="font-size:11px; color:#94a3b8; line-height:1.8;">
            <div><span style="color:#ec4899;">1. Render Tree</span> — об'єднання DOM та CSS: визначає які елементи видимі та з якими стилями.</div>
            <div><span style="color:#f59e0b;">2. Layout</span> — обчислення точних розмірів та позицій кожного елемента на екрані.</div>
            <div><span style="color:#22c55e;">3. Paint</span> — малювання пікселів: фони, тексти, тіні, рамки, зображення.</div>
            <div><span style="color:#3b82f6;">4. Composite</span> — об'єднання шарів та вивід на екран через GPU.</div>
            </div>
            <br>
            <div style="color:#64748b;">Метрики завантаження доступні у Timeline знизу ↓</div>
            """)

    # ═══════ DOM TREE ═══════

    def _fill_dom_tree(self, data: PageData):
        self.dom_tree.clear()
        if not data.dom_tree:
            return
        self._add_dom_node(None, data.dom_tree)
        self.dom_tree.expandToDepth(1)

    def _add_dom_node(self, parent_item, node):
        if node.tag == "#text":
            return
        values = [f"<{node.tag}>", node.id_str, node.class_str, node.text[:60] if node.text else ""]
        if parent_item is None:
            item = QTreeWidgetItem(self.dom_tree, values)
        else:
            item = QTreeWidgetItem(parent_item, values)

        color = QColor(C["pink"])
        item.setForeground(0, color)
        if node.id_str:
            item.setForeground(1, QColor(C["yellow"]))
        if node.class_str:
            item.setForeground(2, QColor(C["green"]))
        if node.text:
            item.setForeground(3, QColor(C["text_dim"]))

        item.setData(0, Qt.UserRole, node)

        for child in node.children:
            self._add_dom_node(item, child)

    def _on_dom_click(self, item, column):
        node = item.data(0, Qt.UserRole)
        if not node:
            return
        attrs = "\n".join(f"  {k} = \"{v}\"" for k, v in node.attrs.items())
        self.element_detail.setHtml(f"""
        <div style="font-family:Consolas; font-size:11px;">
        <span style="color:#ec4899; font-weight:bold;">&lt;{node.tag}&gt;</span>
        <br><span style="color:#64748b;">Атрибути:</span>
        <div style="color:#22c55e; white-space:pre;">{attrs if attrs else '  (немає)'}</div>
        <span style="color:#64748b;">Дочірніх елементів:</span> <span style="color:#38bdf8;">{len(node.children)}</span>
        {f'<br><span style="color:#64748b;">Текст:</span> <span style="color:#e2e8f0;">{node.text[:100]}</span>' if node.text else ''}
        </div>
        """)

    # ═══════ WATERFALL ═══════

    def _fill_waterfall(self, data: PageData):
        for r in data.resources:
            if not r.phases and r.time_ms <= 0:
                r.time_ms = 10 + hash(r.url) % 200
                t = r.time_ms
                r.phases = [
                    ("DNS", t * 0.1, PHASE_COLORS["dns"]),
                    ("TCP", t * 0.15, PHASE_COLORS["connect"]),
                    ("TLS", t * 0.1, PHASE_COLORS["tls"]),
                    ("TTFB", t * 0.35, PHASE_COLORS["ttfb"]),
                    ("DL", t * 0.3, PHASE_COLORS["download"]),
                ]
        self.waterfall_canvas.set_data(data.resources)

    # ═══════ STEP NAVIGATION ═══════

    def _show_step(self, idx):
        self.step_stack.setCurrentIndex(idx)
        for i, btn in enumerate(self.step_buttons):
            step = STEPS[i]
            if i == idx:
                btn.setStyleSheet(f"background: {step['color']}22; color: {step['color']}; border: 1px solid {step['color']}; border-radius: 4px; padding: 4px 8px; font-weight: bold;")
            else:
                btn.setStyleSheet(f"background: {C['bg_dark']}; color: {C['text_muted']}; border: 1px solid {C['border']}; border-radius: 4px; padding: 4px 8px;")


def run_app():
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_QSS)
    window = MainWindow()
    window.show()

    # Center
    screen = app.primaryScreen().geometry()
    window.move((screen.width() - window.width()) // 2, (screen.height() - window.height()) // 2)

    sys.exit(app.exec_())
