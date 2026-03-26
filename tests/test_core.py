"""Тести ядра додатку."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import URLParts, PageData, DOMNode, SecurityCheck, SEOCheck
from core.dns_resolver import resolve_dns
from core.html_parser import parse_html
from core.resource_extractor import extract_resources
from tools.security_inspector import analyze_security, calculate_score
from tools.seo_analyzer import analyze_seo
from bs4 import BeautifulSoup


def test_url_parts():
    u = URLParts.from_url("https://example.com/path?q=1#frag")
    assert u.scheme == "https"
    assert u.hostname == "example.com"
    assert u.port == "443"
    assert u.path == "/path"
    assert u.query == "q=1"
    assert u.fragment == "frag"

    u2 = URLParts.from_url("http://test.org:8080/api")
    assert u2.scheme == "http"
    assert u2.port == "8080"
    assert u2.path == "/api"
    print("  ✓ URLParts")


def test_dns():
    result = resolve_dns("example.com")
    assert result.ip != ""
    assert result.time_ms >= 0
    assert result.hostname == "example.com"
    print(f"  ✓ DNS: {result.hostname} → {result.ip} ({result.time_ms}ms)")


def test_html_parser():
    html = """
    <html lang="uk">
    <head><title>Test Page</title><meta charset="UTF-8">
    <meta name="description" content="Test description">
    <style>body { color: red; }</style></head>
    <body>
        <h1>Hello</h1>
        <p class="intro">Text</p>
        <img src="/img.png" alt="test">
        <a href="/link">Link</a>
    </body></html>
    """
    soup, dom, css_blocks, meta = parse_html(html)
    assert meta["title"] == "Test Page"
    assert meta["charset"] == "UTF-8"
    assert meta["meta_desc"] == "Test description"
    assert dom.tag == "html"
    assert "lang" in dom.attrs
    assert len(css_blocks) == 1
    assert meta["tag_counts"]["h1"] == 1
    assert meta["tag_counts"]["p"] == 1
    assert meta["tag_counts"]["img"] == 1
    print(f"  ✓ HTML Parser: {len(meta['tag_counts'])} tag types, {len(css_blocks)} CSS blocks")


def test_resource_extractor():
    html = """
    <html><head>
    <link rel="stylesheet" href="/style.css">
    <link rel="icon" href="/favicon.ico">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    </head><body>
    <img src="/logo.png"><img src="data:image/png;base64,abc">
    <script src="/app.js"></script>
    </body></html>
    """
    soup = BeautifulSoup(html, "html.parser")
    resources = extract_resources(soup)
    types = [r.res_type for r in resources]
    assert "CSS" in types
    assert "Favicon" in types
    assert "Image" in types
    assert "JS" in types
    assert "preconnect" in types
    # data: URLs should be excluded
    assert not any(r.url.startswith("data:") for r in resources)
    print(f"  ✓ Resource Extractor: {len(resources)} resources found")


def test_security():
    headers = {
        "strict-transport-security": "max-age=31536000; includeSubDomains",
        "x-content-type-options": "nosniff",
        "x-frame-options": "SAMEORIGIN",
        "content-security-policy": "default-src 'self'",
    }
    checks = analyze_security("https://example.com", headers)
    assert len(checks) == 8
    score = calculate_score(checks)
    assert 0 <= score <= 10
    pass_count = sum(1 for c in checks if c.status == "pass")
    print(f"  ✓ Security: {pass_count}/{len(checks)} passed, score={score}/10")


def test_seo():
    html = """
    <html lang="uk"><head>
    <title>Test SEO Page - Best Practices</title>
    <meta name="description" content="This is a comprehensive test page for SEO analysis with enough characters to pass the length requirement for meta descriptions in search results.">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta property="og:title" content="Test">
    <meta property="og:description" content="Desc">
    <meta property="og:image" content="https://example.com/img.jpg">
    <link rel="canonical" href="https://example.com/test">
    </head><body>
    <h1>Main Title</h1>
    <h2>Section 1</h2>
    <h3>Subsection</h3>
    <img src="/img1.png" alt="Image 1">
    <img src="/img2.png">
    </body></html>
    """
    soup = BeautifulSoup(html, "html.parser")
    checks, og = analyze_seo(soup, "https://example.com/test")
    assert len(checks) >= 10
    pass_count = sum(1 for c in checks if c.status == "pass")
    assert "og:title" in og
    print(f"  ✓ SEO: {pass_count}/{len(checks)} passed, OG tags: {len(og)}")


def main():
    print("=" * 55)
    print("  ТЕСТИ WEB UNDER THE HOOD")
    print("=" * 55)
    print()

    tests = [
        ("URL Parts", test_url_parts),
        ("DNS Resolver", test_dns),
        ("HTML Parser", test_html_parser),
        ("Resource Extractor", test_resource_extractor),
        ("Security Inspector", test_security),
        ("SEO Analyzer", test_seo),
    ]

    passed = 0
    for name, fn in tests:
        try:
            fn()
            passed += 1
        except Exception as e:
            print(f"  ✗ {name}: {e}")

    print()
    if passed == len(tests):
        print("═" * 55)
        print(f"  ✓ ВСІ {passed} ТЕСТІВ ПРОЙДЕНО!")
        print("═" * 55)
    else:
        print(f"  {passed}/{len(tests)} пройдено")
        sys.exit(1)


if __name__ == "__main__":
    main()
