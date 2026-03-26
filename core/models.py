"""Моделі даних для всього додатку."""

from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse


@dataclass
class URLParts:
    raw: str = ""
    scheme: str = ""
    hostname: str = ""
    port: str = ""
    path: str = ""
    query: str = ""
    fragment: str = ""

    @classmethod
    def from_url(cls, url: str):
        if not url.startswith("http"):
            url = "https://" + url
        p = urlparse(url)
        return cls(
            raw=url, scheme=p.scheme, hostname=p.hostname or "",
            port=str(p.port) if p.port else ("443" if p.scheme == "https" else "80"),
            path=p.path or "/", query=p.query, fragment=p.fragment,
        )


@dataclass
class DNSResult:
    hostname: str = ""
    ip: str = ""
    time_ms: float = 0
    records: list = field(default_factory=list)


@dataclass
class ResourceInfo:
    url: str = ""
    res_type: str = "Other"
    element: str = ""
    size_bytes: int = 0
    time_ms: float = 0
    status_code: int = 0
    headers: dict = field(default_factory=dict)
    phases: list = field(default_factory=list)  # [(name, duration_ms, color)]

    @property
    def short_name(self):
        parts = self.url.rsplit("/", 1)
        name = parts[-1] if len(parts) > 1 else self.url
        return name[:40] + ("..." if len(name) > 40 else "")

    @property
    def size_str(self):
        if self.size_bytes <= 0:
            return "—"
        if self.size_bytes < 1024:
            return f"{self.size_bytes} B"
        return f"{self.size_bytes / 1024:.1f} KB"


@dataclass
class DOMNode:
    tag: str = ""
    attrs: dict = field(default_factory=dict)
    text: str = ""
    children: list = field(default_factory=list)
    depth: int = 0
    self_closing: bool = False

    @property
    def id_str(self):
        return self.attrs.get("id", "")

    @property
    def class_str(self):
        c = self.attrs.get("class", "")
        if isinstance(c, list):
            return " ".join(c)
        return c


@dataclass
class CSSBlock:
    source: str = ""
    text: str = ""
    rule_count: int = 0


@dataclass
class SecurityCheck:
    name: str = ""
    status: str = "fail"  # pass | warn | fail
    value: str = ""
    explanation: str = ""
    recommendation: str = ""


@dataclass
class SEOCheck:
    name: str = ""
    status: str = "fail"
    value: str = ""
    hint: str = ""


@dataclass
class PageData:
    """Усі дані завантаженої сторінки."""
    url_parts: URLParts = field(default_factory=URLParts)
    dns: DNSResult = field(default_factory=DNSResult)
    status_code: int = 0
    request_headers: dict = field(default_factory=dict)
    response_headers: dict = field(default_factory=dict)
    html: str = ""
    html_size: int = 0
    title: str = ""
    charset: str = "UTF-8"
    meta_desc: str = ""
    meta_tags: list = field(default_factory=list)
    dom_tree: Optional[DOMNode] = None
    resources: list = field(default_factory=list)
    css_blocks: list = field(default_factory=list)
    tag_counts: dict = field(default_factory=dict)
    fetch_time_ms: float = 0
    total_time_ms: float = 0
    error: str = ""
