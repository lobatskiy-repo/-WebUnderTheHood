"""DNS-резолюція з таймінгами."""

import socket
import time
from core.models import DNSResult


def resolve_dns(hostname: str) -> DNSResult:
    """Резолює доменне ім'я в IP-адресу з виміром часу."""
    result = DNSResult(hostname=hostname)
    try:
        t0 = time.time()
        infos = socket.getaddrinfo(hostname, 443, socket.AF_INET, socket.SOCK_STREAM)
        result.time_ms = round((time.time() - t0) * 1000, 1)
        if infos:
            result.ip = infos[0][4][0]
            result.records = list(set(info[4][0] for info in infos))
    except socket.gaierror as e:
        result.ip = f"Error: {e}"
        result.time_ms = 0
    return result
