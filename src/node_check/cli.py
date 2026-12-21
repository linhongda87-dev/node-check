"""Command line interface for node-check."""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import (check_port, exit_ip, format_batch_table, ip_info, is_ip,
                   parse_batch_lines, parse_host, resolve_dns, tcp_ping)


def _print_ip_info(info: dict) -> None:
    print(f"IP:       {info.get('query')}")
    print(f"Type:     {info.get('type')}")
    print(f"ASN:      {info.get('as')} ({info.get('asname')})")
    print(f"ISP/Org:  {info.get('isp')} / {info.get('org')}")
    print(f"Location: {info.get('city')}, {info.get('regionName')}, {info.get('country')}")
    flags = [k for k in ("proxy", "hosting", "mobile") if info.get(k)]
    print(f"Flags:    {', '.join(flags) if flags else 'none'}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="node-check",
        description="Check proxy nodes/servers: TCP latency, exit IP, ASN/IP type, DNS, ports.",
    )
    parser.add_argument("--version", action="version", version=f"node-check {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ping", help="TCP connect latency, multiple samples with stats")
    p.add_argument("host", help="host or host:port")
    p.add_argument("--port", type=int, default=None)
    p.add_argument("--count", type=int, default=5)
    p.add_argument("--timeout", type=float, default=3.0)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("ip", help="exit IP (no argument) or ASN/IP-type lookup for an IP")
    p.add_argument("address", nargs="?", help="IP to look up; omit for your own exit IP")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("dns", help="resolve A/AAAA records")
    p.add_argument("name")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("port", help="check TCP port connectivity")
    p.add_argument("host")
    p.add_argument("ports", nargs="+", type=int)
    p.add_argument("--timeout", type=float, default=3.0)

    p = sub.add_parser("check", help="all-in-one: DNS + latency + ports + IP type")
    p.add_argument("host", help="host or host:port")
    p.add_argument("--port", type=int, default=None, help="main port for latency (default 443)")
    p.add_argument("--ports", default="22,80,443", help="comma-separated ports to probe")
    p.add_argument("--count", type=int, default=5)

    p = sub.add_parser("batch", help="ping many nodes and print a comparison table")
    p.add_argument("targets", nargs="*", help="host or host:port, several at once")
    p.add_argument("--file", help="read targets from a file, one per line (# = comment)")
    p.add_argument("--port", type=int, default=443, help="default port (default 443)")
    p.add_argument("--count", type=int, default=5)
    p.add_argument("--timeout", type=float, default=3.0)
    p.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "ping":
            host, parsed_port = parse_host(args.host)
            port = args.port or parsed_port or 443
            stats = tcp_ping(host, port, count=args.count, timeout=args.timeout)
            if args.json:
                print(json.dumps({
                    "host": host, "port": port, "sent": stats.sent,
                    "received": stats.received, "loss_pct": stats.loss_pct,
                    "min_ms": stats.min_ms, "avg_ms": stats.avg_ms,
                    "max_ms": stats.max_ms, "jitter_ms": stats.jitter_ms,
                    "times_ms": [round(t, 2) for t in stats.times_ms],
                }, indent=2))
            else:
                for i, t in enumerate(stats.times_ms, 1):
                    print(f"  #{i} {t:.2f} ms")
                print(stats.summary())
            return 0 if stats.received else 1

        if args.command == "ip":
            address = args.address or exit_ip()
            info = ip_info(address)
            if args.json:
                print(json.dumps(info, indent=2, ensure_ascii=False))
            else:
                if not args.address:
                    print("(your exit IP)")
                _print_ip_info(info)
            return 0

        if args.command == "dns":
            records = resolve_dns(args.name)
            if args.json:
                print(json.dumps(records, indent=2))
            else:
                for rtype, addrs in records.items():
                    print(f"{rtype}: {', '.join(addrs) if addrs else '(none)'}")
            return 0 if (records["A"] or records["AAAA"]) else 1

        if args.command == "port":
            host, _ = parse_host(args.host)
            ok = True
            for port in args.ports:
                open_ = check_port(host, port, timeout=args.timeout)
                ok = ok and open_
                print(f"{host}:{port} {'open' if open_ else 'closed/filtered'}")
            return 0 if ok else 1

        if args.command == "check":
            host, parsed_port = parse_host(args.host)
            main_port = args.port or parsed_port or 443
            print(f"== {host} ==")
            if not is_ip(host):
                records = resolve_dns(host)
                for rtype, addrs in records.items():
                    if addrs:
                        print(f"DNS {rtype}: {', '.join(addrs)}")
            stats = tcp_ping(host, main_port, count=args.count)
            print(stats.summary())
            for port in [int(x) for x in args.ports.split(",") if x.strip()]:
                print(f"port {port}: {'open' if check_port(host, port) else 'closed/filtered'}")
            target_ip = host if is_ip(host) else (resolve_dns(host)["A"] or [None])[0]
            if target_ip:
                print("-- IP info --")
                _print_ip_info(ip_info(target_ip))
            return 0 if stats.received else 1
        if args.command == "batch":
            targets = [parse_host(t) for t in args.targets]
            if args.file:
                with open(args.file, encoding="utf-8") as fh:
                    targets += parse_batch_lines(fh.read())
            if not targets:
                raise ValueError("no targets: pass hosts or --file nodes.txt")
            rows = [tcp_ping(host, port or args.port, count=args.count,
                             timeout=args.timeout) for host, port in targets]
            rows.sort(key=lambda r: (r.avg_ms is None, r.avg_ms or 0.0))
            if args.json:
                print(json.dumps([{
                    "host": r.host, "port": r.port, "sent": r.sent,
                    "received": r.received, "loss_pct": r.loss_pct,
                    "min_ms": r.min_ms, "avg_ms": r.avg_ms,
                    "max_ms": r.max_ms, "jitter_ms": r.jitter_ms,
                } for r in rows], indent=2))
            else:
                print(format_batch_table(rows))
            return 0 if any(r.received for r in rows) else 1
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
