"""Core checks: TCP latency, exit IP, ASN/IP type, DNS, port connectivity.

Zero third-party dependencies: standard library only.
"""
from __future__ import annotations

import ipaddress
import json
import socket
import statistics
import time
import urllib.request
from dataclasses import dataclass, field

USER_AGENT = "node-check/0.2.0 (+https://github.com/linhongda87-dev/node-check)"


# ---------- helpers (pure, unit-tested) ----------

def parse_host(value: str) -> tuple[str, int | None]:
    """Parse 'host', 'host:port', '[ipv6]:port' into (host, port|None)."""
    value = value.strip()
    if not value:
        raise ValueError("empty host")
    if value.startswith("["):
        end = value.find("]")
        if end == -1:
            raise ValueError(f"bad IPv6 host: {value}")
        host = value[1:end]
        rest = value[end + 1:]
        if rest.startswith(":") and rest[1:].isdigit():
            return host, int(rest[1:])
        return host, None
    if value.count(":") == 1:
        host, _, port = value.partition(":")
        if port.isdigit():
            return host, int(port)
    return value, None


@dataclass
class PingStats:
    host: str
    port: int
    sent: int
    received: int
    times_ms: list[float] = field(default_factory=list)

    @property
    def loss_pct(self) -> float:
        if self.sent == 0:
            return 100.0
        return round((self.sent - self.received) / self.sent * 100, 1)

    @property
    def min_ms(self) -> float | None:
        return round(min(self.times_ms), 2) if self.times_ms else None

    @property
    def avg_ms(self) -> float | None:
        return round(statistics.fmean(self.times_ms), 2) if self.times_ms else None

    @property
    def max_ms(self) -> float | None:
        return round(max(self.times_ms), 2) if self.times_ms else None

    @property
    def jitter_ms(self) -> float | None:
        if len(self.times_ms) < 2:
            return 0.0 if self.times_ms else None
        diffs = [abs(b - a) for a, b in zip(self.times_ms, self.times_ms[1:])]
        return round(statistics.fmean(diffs), 2)

    def summary(self) -> str:
        if not self.times_ms:
            return f"{self.host}:{self.port} unreachable ({self.sent} sent, 100% loss)"
        return (
            f"{self.host}:{self.port} sent={self.sent} received={self.received} "
            f"loss={self.loss_pct}% min={self.min_ms}ms avg={self.avg_ms}ms "
            f"max={self.max_ms}ms jitter={self.jitter_ms}ms"
        )


def classify_ip(info: dict) -> str:
    """Classify an ip-api.com style record into a plain-language IP type."""
    if info.get("proxy"):
        return "proxy/VPN exit"
    if info.get("hosting"):
        return "hosting/datacenter"
    if info.get("mobile"):
        return "mobile carrier"
    return "residential/ISP (not flagged as hosting/proxy/mobile)"


def parse_batch_lines(text: str) -> list[tuple[str, int | None]]:
    """Parse a batch target list: one host[:port] per line.

    Blank lines and lines starting with '#' are ignored; anything after
    the first whitespace-separated token on a line is treated as a note.
    """
    targets = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        targets.append(parse_host(line.split()[0]))
    return targets


def format_batch_table(rows: list[PingStats]) -> str:
    """Render batch ping results as an aligned comparison table.

    Rows are shown in the order given; unreachable rows show '-'.
    """
    def fmt(value: float | None) -> str:
        return f"{value:.2f}" if value is not None else "-"

    header = f"{'target':<28} {'loss%':>6} {'avg':>8} {'jitter':>8} {'min':>8} {'max':>8}  recv/sent"
    lines = [header]
    for r in rows:
        lines.append(
            f"{r.host + ':' + str(r.port):<28} {r.loss_pct:>6.1f} "
            f"{fmt(r.avg_ms):>8} {fmt(r.jitter_ms):>8} {fmt(r.min_ms):>8} "
            f"{fmt(r.max_ms):>8}  {r.received}/{r.sent}"
        )
    lines.append("(latency in ms, sorted by avg; '-' = no reply)")
    return "\n".join(lines)


def is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


# ---------- network checks ----------

def tcp_ping(host: str, port: int = 443, count: int = 5,
             timeout: float = 3.0, interval: float = 0.2) -> PingStats:
    """Measure TCP connect latency `count` times."""
    stats = PingStats(host=host, port=port, sent=count, received=0)
    for i in range(count):
        start = time.perf_counter()
        try:
            with socket.create_connection((host, port), timeout=timeout):
                elapsed = (time.perf_counter() - start) * 1000
            stats.times_ms.append(elapsed)
            stats.received += 1
        except OSError:
            pass
        if i < count - 1 and interval:
            time.sleep(interval)
    return stats


def check_port(host: str, port: int, timeout: float = 3.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def resolve_dns(name: str) -> dict[str, list[str]]:
    """Resolve A/AAAA records via the system resolver."""
    result: dict[str, list[str]] = {"A": [], "AAAA": []}
    for family, key in ((socket.AF_INET, "A"), (socket.AF_INET6, "AAAA")):
        try:
            infos = socket.getaddrinfo(name, None, family, socket.SOCK_STREAM)
        except OSError:
            continue
        seen = []
        for info in infos:
            addr = info[4][0]
            if addr not in seen:
                seen.append(addr)
        result[key] = seen
    return result


def _get_json(url: str, timeout: float = 5.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def _get_text(url: str, timeout: float = 5.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace").strip()


EXIT_IP_SERVICES = [
    "https://api.ipify.org",
    "https://ifconfig.me/ip",
    "https://icanhazip.com",
]


def exit_ip(timeout: float = 5.0) -> str:
    """Return this machine's public exit IP, trying public echo services."""
    errors = []
    for url in EXIT_IP_SERVICES:
        try:
            text = _get_text(url, timeout=timeout)
            if is_ip(text):
                return text
            errors.append(f"{url}: unexpected reply")
        except Exception as exc:  # noqa: BLE001 - report all fallbacks
            errors.append(f"{url}: {exc}")
    raise RuntimeError("could not determine exit IP (" + "; ".join(errors) + ")")


def ip_info(ip: str, timeout: float = 5.0) -> dict:
    """Look up ASN/ISP/location/IP-type flags via the public ip-api.com API."""
    fields = "status,message,country,regionName,city,isp,org,as,asname,proxy,hosting,mobile,query"
    data = _get_json(f"http://ip-api.com/json/{ip}?fields={fields}", timeout=timeout)
    if data.get("status") != "success":
        raise RuntimeError(data.get("message", "ip lookup failed"))
    data["type"] = classify_ip(data)
    return data
