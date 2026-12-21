# node-check

![node-check](docs/banner.png)

![demo](docs/demo.png)

Test your broadband node speed — see if it's fast, stable, and really residential.

Web version: https://linhongda87-dev.github.io/node-check/

A small command-line tool that answers the questions you always ask when
you run or rent a proxy node / VPS:

1. How much latency does this node have, how stable is it, any packet loss?
2. What is my exit IP — residential, datacenter, mobile, or a flagged
   proxy/VPN exit?
3. Are the server's ports actually reachable? Did the firewall/security
   group change really take effect?
4. What does this domain resolve to (A and AAAA)?

Zero third-party dependencies — Python 3.10+ standard library only.
Download it and run it; nothing to install.

[中文说明](README.zh-CN.md) · [Test log](TESTING.md) · [Changelog](CHANGELOG.md)

## Commands at a glance

| Command | What it does | Typical use |
| --- | --- | --- |
| `ping` | TCP connect latency, multiple samples: min/avg/max/jitter/loss | Compare nodes for speed and stability |
| `ip` | Your exit IP, or ASN/ISP/location/IP-type for any IP | Check whether a "residential IP" claim is really datacenter |
| `dns` | Resolve A / AAAA records | Confirm a DNS change has taken effect |
| `port` | Check one or more TCP ports | Verify a port is open after a firewall change |
| `check` | All-in-one: DNS + latency + ports + IP type | First look at a new server or node |
| `batch` | Ping many nodes, print a comparison table sorted by avg | Pick the fastest of several nodes in one run |

## Install

Requires Python 3.10+. Check with `python3 --version`.

Option 1 — install as a command (recommended):

```bash
cd node-check
pip install .
node-check --version
```

Option 2 — run without installing, from the project directory:

```bash
# macOS / Linux
PYTHONPATH=src python3 -m node_check.cli --help

# Windows PowerShell
$env:PYTHONPATH="src"; python -m node_check.cli --help
```

## Usage in detail

### 1. ping — latency and stability

```bash
node-check ping 1.1.1.1 --port 443 --count 5
```

- `host` (required): IP or domain, or `host:port` (e.g. `example.com:8443`);
  IPv6 as `[::1]:443`.
- `--port`: port to connect to, default 443 (overrides a port in `host`).
- `--count`: number of samples, default 5; use 10–20 to judge stability.
- `--timeout`: per-sample timeout in seconds, default 3.
- `--json`: JSON output for scripting.

Example (measured 2026-12-16 15:55 Asia/Shanghai, see [TESTING.md](TESTING.md)):

```text
  #1 1.90 ms
  #2 0.32 ms
  #3 0.31 ms
  #4 0.31 ms
  #5 0.28 ms
1.1.1.1:443 sent=5 received=5 loss=0.0% min=0.28ms avg=0.62ms max=1.9ms jitter=0.4ms
```

How to read it:

- `avg`: rough guide — under 50 ms feels instant, 50–150 ms is fine for
  everyday use, 150–300 ms is typical cross-border, over 300 ms hurts
  live streaming and gaming. Distance matters; trans-Pacific physics
  alone is high.
- `jitter`: mean absolute difference between consecutive samples. Smaller
  is steadier; high jitter is what breaks live streaming and calls.
- `loss`: anything above 0% deserves attention — congestion, rate
  limiting, or an overloaded server.
- The first sample is often higher (DNS + connection warm-up); judge by
  the average and later samples.

This measures **TCP connect time**, not ICMP ping, so it works where ICMP
is blocked and reflects what proxied TCP traffic feels. It does not
measure bandwidth — low latency does not mean fast downloads.

UDP nodes (Hysteria2, WireGuard) cannot be TCP-pinged on their own port.
Ping a TCP port on the same server (443, 22, …) for line latency, or
connect through the node and use `ip` below to check the exit.

### 2. ip — exit IP and IP type

Your own exit IP (no argument):

```bash
node-check ip
```

**Key workflow:** connect through your proxy node first (global/TUN mode
so terminal traffic goes through it), then run this — what you see is the
node's exit IP and type. Run it before and after connecting to confirm
traffic really goes through the node.

Any specific IP:

```bash
node-check ip 1.1.1.1
```

Example (measured 2026-12-16 15:55 Asia/Shanghai):

```text
IP:       1.1.1.1
Type:     hosting/datacenter
ASN:      AS13335 Cloudflare, Inc. (CLOUDFLARENET)
ISP/Org:  Cloudflare, Inc / APNIC and Cloudflare DNS Resolver project
Location: South Brisbane, Queensland, Australia
Flags:    hosting
```

Fields:

- `Type`: one of `proxy/VPN exit`, `hosting/datacenter`,
  `mobile carrier`, or `residential/ISP` (not flagged as any of the
  former — usually a residential/broadband ISP).
- `ASN`: which autonomous system owns the IP. A cloud vendor's ASN means
  datacenter, whatever the seller claims.
- `ISP/Org`, `Location` (registration location, not necessarily physical),
  `Flags` (raw `proxy` / `hosting` / `mobile` markers, or `none`).

Classification priority: `proxy` > `hosting` > `mobile` > residential/ISP.

**Important:** `residential/ISP` means "not flagged in public databases",
not "proven clean residential". Shared pools and recently reassigned
ranges can be mislabelled. This tool rules out obvious datacenter IPs;
judge cleanliness together with the ASN, ISP name, and real-world use.

Data sources: IP info from the public [ip-api.com](https://ip-api.com)
API; exit IP via `api.ipify.org`, `ifconfig.me`, `icanhazip.com` in
order. Running `ip` therefore reveals your exit IP to those services and
sends the queried IP to ip-api.com — don't look up sensitive IPs with it
if that bothers you.

### 3. dns — resolve a domain

```bash
node-check dns example.com
```

Prints A (IPv4) and AAAA (IPv6) records using your system resolver, so
results reflect your current DNS setup. Supports `--json`.

### 4. port — is a port reachable?

```bash
node-check port example.com 22 80 443 8443
```

Multiple ports at once. `open` means connectable; `closed/filtered`
means not — from outside you cannot tell "no service listening" from
"blocked by firewall/security group", so check the server side.
`--timeout` sets the per-port timeout (default 3 s).

### 5. check — all-in-one report

```bash
node-check check example.com --ports 22,80,443 --count 5
```

Runs DNS (for domains) → latency on the main port → each port → IP type.
`--port` main port (default 443 or the port in `host:port`), `--ports`
comma-separated list (default `22,80,443`), `--count` latency samples
(default 5). First thing to run on a new server.

### 6. batch — compare many nodes at once

```bash
node-check batch 1.1.1.1 8.8.8.8 --count 10
node-check batch --file nodes.txt --count 10
```

`nodes.txt` is one `host` or `host:port` per line; blank lines and
`#` comments are ignored. Results print as a table sorted by average
latency (unreachable nodes last, shown with `-`). `--port` sets the
default port (443), `--json` for scripts. Exit code 0 if at least one
node replied, 1 if none did.

Example (measured 2026-12-21 10:27 Asia/Shanghai, `--count 3`):

```text
target                        loss%      avg   jitter      min      max  recv/sent
8.8.8.8:443                     0.0     0.32     0.23     0.16     0.47  3/3
1.1.1.1:443                     0.0     0.87     0.85     0.28     1.99  3/3
(latency in ms, sorted by avg; '-' = no reply)
```

### Global

```bash
node-check --version
node-check --help        # every subcommand also takes --help
```

Exit codes: 0 success, 1 unreachable/no result, 2 bad input or lookup
error — handy for monitoring scripts.

## Common workflows

**Verify a "US residential IP" claim**
1. `node-check ip` before connecting — note your real exit.
2. Connect through the node (global mode), `node-check ip` again.
3. Exit changed = traffic goes through the node. Check `Type` is
   `residential/ISP` and the ASN belongs to a US broadband ISP (Verizon,
   AT&T, Comcast, …), not a cloud vendor. `hosting/datacenter` means it
   is not residential.

**Compare several nodes**
Put them in `nodes.txt` and run `node-check batch --file nodes.txt
--count 10`; lower `avg` and `jitter` wins. Test again at peak hours
— that is what counts.

**Server unreachable — locate the problem**
`node-check check <server>`: no DNS result = resolution problem; 100%
loss = server or line problem; latency fine but a port `closed/filtered`
= service down or security group not opened.

**After a firewall/security-group change**
`node-check port <server> <port>` — `open` is the only proof it worked.

## Test log

Every real test run is recorded in [TESTING.md](TESTING.md) with date,
time, command, target, and result. Latest: 2026-12-21 10:27
(Asia/Shanghai) — 13 unit tests pass; `batch`/`ping`/`ip` verified
against public addresses.

## FAQ

**Why does this differ from speed-test sites?**
They measure download/upload bandwidth; this measures connect latency.
Different metrics — either can be good while the other is bad.

**Why is the first sample much higher?**
It includes DNS resolution and connection warm-up. Normal; use the
average.

**Does `residential/ISP` prove a clean residential IP?**
No — see the warning under `ip`. It only rules out flagged
datacenter/proxy IPs.

**Port shows closed/filtered but the service is running?**
Check in order: service actually listening on that port, host firewall,
cloud security group inbound rules, correct port number.

**Can it test UDP ports?**
Not in this version — TCP only. For UDP nodes, ping a TCP port on the
same server and check the exit with `ip` while connected.

## Development

```bash
python3 -m unittest discover -s tests -v
```

```text
src/node_check/
  cli.py    CLI entry point, six subcommands
  core.py   latency stats, IP classification, DNS, ports, exit IP
tests/
  test_core.py   unit tests (host parsing, stats, IP classification, …)
```

CI: GitHub Actions runs the unit tests on Python 3.10 / 3.11 / 3.12.

## Roadmap (planned, not implemented)

- Export Markdown/CSV reports
- Watch mode: repeat checks on an interval, alert on loss/latency spikes

## Boundaries

Only check hosts you own or have permission to test. Port checks are
single ordinary connections, not a port scanner — don't point it at
other people's servers.

## License

MIT © Hongda Lin
