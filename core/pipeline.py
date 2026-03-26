"""Головний конвеєр завантаження сторінки."""

import time
from core.models import PageData, URLParts
from core.dns_resolver import resolve_dns
from core.http_client import fetch_page
from core.html_parser import parse_html
from core.resource_extractor import extract_resources


def load_page(url: str) -> PageData:
    """Завантажує сторінку та збирає всі дані для аналізу."""
    data = PageData()
    t_start = time.time()

    try:
        # 1. URL
        data.url_parts = URLParts.from_url(url)

        # 2. DNS
        data.dns = resolve_dns(data.url_parts.hostname)

        # 3-4. HTTP
        response, fetch_ms, req_headers = fetch_page(data.url_parts.raw)
        data.status_code = response.status_code
        data.request_headers = req_headers
        data.response_headers = dict(response.headers)
        data.fetch_time_ms = fetch_ms

        # 5. HTML
        data.html = response.text
        data.html_size = len(response.content)

        # 6. Parse HTML → DOM
        soup, dom_tree, css_blocks, metadata = parse_html(data.html)
        data.dom_tree = dom_tree
        data.css_blocks = css_blocks
        data.title = metadata["title"]
        data.meta_desc = metadata["meta_desc"]
        data.charset = metadata["charset"]
        data.meta_tags = metadata["meta_tags"]
        data.tag_counts = metadata["tag_counts"]

        # 7. Resources
        data.resources = extract_resources(soup)

    except Exception as e:
        data.error = str(e)

    data.total_time_ms = round((time.time() - t_start) * 1000, 1)
    return data
