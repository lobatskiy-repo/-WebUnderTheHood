"""Виявлення зовнішніх ресурсів із HTML."""

from bs4 import BeautifulSoup
from core.models import ResourceInfo


def extract_resources(soup: BeautifulSoup) -> list:
    """Витягує всі зовнішні ресурси зі спарсеного HTML."""
    resources = []
    seen = set()

    def add(url, res_type, element):
        if url and url not in seen and not url.startswith("data:"):
            seen.add(url)
            resources.append(ResourceInfo(url=url, res_type=res_type, element=element))

    # CSS
    for el in soup.find_all("link", rel=lambda r: r and "stylesheet" in r):
        add(el.get("href"), "CSS", "link")
    for el in soup.find_all("link", href=lambda h: h and h.endswith(".css")):
        add(el.get("href"), "CSS", "link")

    # JS
    for el in soup.find_all("script", src=True):
        add(el.get("src"), "JS", "script")

    # Images
    for el in soup.find_all("img", src=True):
        add(el.get("src"), "Image", "img")
    for el in soup.find_all("source", src=True):
        add(el.get("src"), "Image", "source")

    # Favicons
    for el in soup.find_all("link", rel=lambda r: r and any(x in r for x in ["icon", "apple-touch-icon"])):
        add(el.get("href"), "Favicon", "link")

    # Preconnect / Prefetch / Preload
    for rel in ["preconnect", "dns-prefetch", "preload"]:
        for el in soup.find_all("link", rel=rel):
            href = el.get("href")
            add(href, rel, "link")

    # Fonts
    for el in soup.find_all("link", rel="preload", attrs={"as": "font"}):
        add(el.get("href"), "Font", "link")

    return resources
