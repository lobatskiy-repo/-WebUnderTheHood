"""SEO-аналізатор HTML-структури."""

from bs4 import BeautifulSoup
from core.models import SEOCheck


def analyze_seo(soup: BeautifulSoup, url: str) -> list:
    """Аналізує HTML на відповідність SEO-практикам."""
    checks = []

    # 1. Title
    title = soup.find("title")
    title_text = title.string.strip() if title and title.string else ""
    tl = len(title_text)
    checks.append(SEOCheck(
        name="Title", value=title_text[:60] or "Відсутній",
        status="pass" if 30 <= tl <= 60 else "warn" if title_text else "fail",
        hint=f"Довжина: {tl} (рекомендовано 30-60)",
    ))

    # 2. Meta Description
    desc = soup.find("meta", attrs={"name": "description"})
    desc_text = desc.get("content", "") if desc else ""
    dl = len(desc_text)
    checks.append(SEOCheck(
        name="Meta Description", value=(desc_text[:70] + "...") if dl > 70 else (desc_text or "Відсутній"),
        status="pass" if 120 <= dl <= 160 else "warn" if desc_text else "fail",
        hint=f"Довжина: {dl} (рекомендовано 120-160)",
    ))

    # 3. H1
    h1s = soup.find_all("h1")
    h1_text = h1s[0].get_text()[:50] if h1s else ""
    checks.append(SEOCheck(
        name="H1", value=f"{len(h1s)} шт.{' — ' + h1_text if h1_text else ''}",
        status="pass" if len(h1s) == 1 else "warn" if len(h1s) > 1 else "fail",
        hint="Має бути рівно 1 тег H1 на сторінці",
    ))

    # 4. Heading Hierarchy
    levels = []
    for i in range(1, 7):
        count = len(soup.find_all(f"h{i}"))
        if count > 0:
            levels.append((i, count))
    hierarchy_ok = True
    for j in range(1, len(levels)):
        if levels[j][0] - levels[j-1][0] > 1:
            hierarchy_ok = False
    desc_h = ", ".join(f"H{l}: {c}" for l, c in levels) if levels else "Немає заголовків"
    checks.append(SEOCheck(
        name="Heading Hierarchy", value=desc_h,
        status="pass" if hierarchy_ok and levels else "warn" if levels else "fail",
        hint="Без пропусків: H1→H2→H3 (не H1→H3)",
    ))

    # 5. Images alt
    images = soup.find_all("img")
    with_alt = sum(1 for img in images if img.get("alt"))
    pct = (with_alt / len(images) * 100) if images else 100
    checks.append(SEOCheck(
        name="Images alt", value=f"{with_alt}/{len(images)} ({pct:.0f}%)",
        status="pass" if pct == 100 else "warn" if pct >= 70 else "fail",
        hint="Всі зображення мають мати описовий alt",
    ))

    # 6. Open Graph
    og = {t.get("property"): t.get("content", "") for t in soup.find_all("meta", property=True) if str(t.get("property", "")).startswith("og:")}
    required = ["og:title", "og:description", "og:image"]
    present = sum(1 for r in required if r in og)
    checks.append(SEOCheck(
        name="Open Graph", value=f"{present}/3 ({', '.join(k for k in required if k in og) or 'немає'})",
        status="pass" if present == 3 else "warn" if present > 0 else "fail",
        hint="og:title, og:description, og:image — для соцмереж",
    ))

    # 7. Twitter Card
    tc = {t.get("name"): t.get("content", "") for t in soup.find_all("meta") if str(t.get("name", "")).startswith("twitter:")}
    checks.append(SEOCheck(
        name="Twitter Card", value=f"{len(tc)} тегів" if tc else "Відсутній",
        status="pass" if "twitter:card" in tc else "warn" if tc else "fail",
        hint="twitter:card, twitter:title для preview у Twitter/X",
    ))

    # 8. Canonical
    canon = soup.find("link", rel="canonical")
    checks.append(SEOCheck(
        name="Canonical URL", value=canon.get("href", "")[:60] if canon else "Відсутній",
        status="pass" if canon else "warn",
        hint="Вказує пошуковику основну версію URL",
    ))

    # 9. Lang attribute
    html_tag = soup.find("html")
    lang = html_tag.get("lang", "") if html_tag else ""
    checks.append(SEOCheck(
        name="HTML lang", value=lang or "Відсутній",
        status="pass" if lang else "fail",
        hint="Вказує мову контенту для пошукових систем",
    ))

    # 10. Robots
    robots = soup.find("meta", attrs={"name": "robots"})
    robots_val = robots.get("content", "") if robots else ""
    checks.append(SEOCheck(
        name="Meta robots", value=robots_val or "Не вказано (default: index, follow)",
        status="pass" if not robots_val or "index" in robots_val else "warn",
        hint="Контролює індексацію сторінки",
    ))

    # 11. Viewport
    vp = soup.find("meta", attrs={"name": "viewport"})
    checks.append(SEOCheck(
        name="Viewport", value=vp.get("content", "")[:60] if vp else "Відсутній",
        status="pass" if vp else "fail",
        hint="Необхідний для мобільної версії",
    ))

    return checks, og
