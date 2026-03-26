"""Security Inspector — аналіз заголовків безпеки."""

import re
from core.models import SecurityCheck


def analyze_security(url: str, headers: dict) -> list:
    """Аналізує HTTP-заголовки безпеки сторінки."""
    checks = []
    h = {k.lower(): v for k, v in headers.items()}

    # 1. HTTPS
    is_https = url.startswith("https://")
    checks.append(SecurityCheck(
        name="HTTPS", status="pass" if is_https else "fail",
        value="Шифрування активне" if is_https else "HTTP — дані відкриті!",
        explanation="HTTPS шифрує трафік. Без нього паролі можна перехопити.",
        recommendation="" if is_https else "Перейти на HTTPS",
    ))

    # 2. HSTS
    hsts = h.get("strict-transport-security", "")
    if hsts:
        m = re.search(r"max-age=(\d+)", hsts)
        age = int(m.group(1)) if m else 0
        checks.append(SecurityCheck(
            name="HSTS (Strict-Transport-Security)", status="pass" if age >= 31536000 else "warn",
            value=hsts[:80], explanation="Змушує браузер завжди використовувати HTTPS.",
            recommendation="" if age >= 31536000 else "Збільшити max-age до 31536000 (1 рік)",
        ))
    else:
        checks.append(SecurityCheck(
            name="HSTS", status="fail", value="Відсутній",
            explanation="Без HSTS можлива downgrade-атака.", recommendation="Додати Strict-Transport-Security",
        ))

    # 3. CSP
    csp = h.get("content-security-policy", "")
    checks.append(SecurityCheck(
        name="Content-Security-Policy",
        status="pass" if csp and "default-src" in csp else "warn" if csp else "fail",
        value=(csp[:80] + "...") if len(csp) > 80 else (csp or "Відсутній"),
        explanation="CSP обмежує джерела скриптів/стилів, захищає від XSS.",
        recommendation="" if csp else "Додати Content-Security-Policy",
    ))

    # 4. X-Content-Type-Options
    xcto = h.get("x-content-type-options", "")
    checks.append(SecurityCheck(
        name="X-Content-Type-Options",
        status="pass" if xcto == "nosniff" else "fail",
        value=xcto or "Відсутній",
        explanation="Забороняє MIME-type sniffing (підміна типу файлу).",
        recommendation="" if xcto == "nosniff" else "Додати: nosniff",
    ))

    # 5. X-Frame-Options
    xfo = h.get("x-frame-options", "")
    checks.append(SecurityCheck(
        name="X-Frame-Options",
        status="pass" if xfo.upper() in ("DENY", "SAMEORIGIN") else "fail",
        value=xfo or "Відсутній",
        explanation="Захищає від clickjacking — вбудовування у чужий iframe.",
        recommendation="" if xfo else "Додати: DENY або SAMEORIGIN",
    ))

    # 6. X-XSS-Protection
    xxp = h.get("x-xss-protection", "")
    checks.append(SecurityCheck(
        name="X-XSS-Protection",
        status="pass" if "1" in xxp else "warn" if xxp == "0" else "fail",
        value=xxp or "Відсутній",
        explanation="Вбудований XSS-фільтр браузера (застарілий, CSP краще).",
    ))

    # 7. Referrer-Policy
    rp = h.get("referrer-policy", "")
    good = ("strict-origin", "no-referrer", "strict-origin-when-cross-origin")
    checks.append(SecurityCheck(
        name="Referrer-Policy",
        status="pass" if rp in good else "warn" if rp else "fail",
        value=rp or "Відсутній",
        explanation="Контролює які дані URL передаються при переході.",
    ))

    # 8. Cookies
    cookies = h.get("set-cookie", "")
    if cookies:
        has_secure = "secure" in cookies.lower()
        has_httponly = "httponly" in cookies.lower()
        has_samesite = "samesite" in cookies.lower()
        score = sum([has_secure, has_httponly, has_samesite])
        checks.append(SecurityCheck(
            name="Set-Cookie flags",
            status="pass" if score == 3 else "warn" if score >= 1 else "fail",
            value=f"Secure={'✓' if has_secure else '✗'} HttpOnly={'✓' if has_httponly else '✗'} SameSite={'✓' if has_samesite else '✗'}",
            explanation="Secure=HTTPS only; HttpOnly=JS не бачить; SameSite=захист від CSRF.",
        ))
    else:
        checks.append(SecurityCheck(
            name="Cookies", status="pass", value="Немає cookies",
            explanation="Сторінка не встановлює cookies.",
        ))

    return checks


def calculate_score(checks: list) -> int:
    """Рахує загальний бал безпеки (0-10)."""
    pts = {"pass": 1.25, "warn": 0.5, "fail": 0}
    total = sum(pts.get(c.status, 0) for c in checks)
    return min(10, round(total))
