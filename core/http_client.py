"""HTTP-клієнт із замірами таймінгів."""

import time
import requests
from core.models import ResourceInfo
from config import PHASE_COLORS


def fetch_page(url: str, timeout: int = 15):
    """Завантажує сторінку, повертає (response, timing_ms, request_headers)."""
    headers = {
        "User-Agent": "WebUnderTheHood/1.0 (Educational Browser Emulator)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }
    t0 = time.time()
    response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
    elapsed_ms = round((time.time() - t0) * 1000, 1)
    return response, elapsed_ms, headers


def fetch_resource_info(url: str, base_url: str = "") -> ResourceInfo:
    """Завантажує ресурс та збирає інформацію."""
    from urllib.parse import urljoin
    full_url = urljoin(base_url, url) if not url.startswith("http") else url
    info = ResourceInfo(url=url)
    try:
        t0 = time.time()
        resp = requests.head(full_url, timeout=5, allow_redirects=True,
                             headers={"User-Agent": "WebUnderTheHood/1.0"})
        total = round((time.time() - t0) * 1000, 1)
        info.time_ms = total
        info.status_code = resp.status_code
        info.headers = dict(resp.headers)
        cl = resp.headers.get("content-length", "0")
        info.size_bytes = int(cl) if cl.isdigit() else 0

        # Simulate phases
        dns_t = round(total * 0.1, 1)
        connect_t = round(total * 0.15, 1)
        tls_t = round(total * 0.1, 1)
        ttfb_t = round(total * 0.4, 1)
        dl_t = round(total * 0.25, 1)
        info.phases = [
            ("DNS", dns_t, PHASE_COLORS["dns"]),
            ("Connect", connect_t, PHASE_COLORS["connect"]),
            ("TLS", tls_t, PHASE_COLORS["tls"]),
            ("TTFB", ttfb_t, PHASE_COLORS["ttfb"]),
            ("Download", dl_t, PHASE_COLORS["download"]),
        ]
    except Exception:
        info.time_ms = 0
    return info
