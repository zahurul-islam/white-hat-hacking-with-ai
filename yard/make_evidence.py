"""Author tool: write the invented evidence of one night in yard/evidence/.

People, addresses and events are invented. The addresses come from ranges
that are reserved for documentation, so they belong to nobody.
"""
import pathlib
import random
import struct
from datetime import datetime, timedelta, timezone

HERE = pathlib.Path(__file__).parent / "evidence"
NIGHT = datetime(2026, 12, 14, 1, 0, tzinfo=timezone.utc)
STRANGER, SERVER, DESK, FAR = ("203.0.113.50", "192.0.2.10",
                               "192.0.2.33", "198.51.100.77")


def web():
    """The access log of the portal, in UTC."""
    rng, rows = random.Random(7), []

    def add(second, who, request, status, size, agent="Mozilla/5.0"):
        when = (NIGHT + timedelta(seconds=second)).strftime(
            "%d/%b/%Y:%H:%M:%S +0000")
        rows.append((second, f'{who} - - [{when}] "{request} HTTP/1.1" '
                             f'{status} {size} "-" "{agent}"'))

    for i in range(120):                    # honest work
        page = rng.choice(["/", "/login", "/search?q=mug", "/orders",
                           "/search?q=bowl", "/help?q=returns"])
        add(rng.randrange(0, 7200), f"192.0.2.{rng.randrange(20, 32)}",
            f"GET {page}", 200, rng.randrange(220, 900))
    for i, word in enumerate(["admin", "test", "backup", ".env", "api",
                              "config", ".git/HEAD", "phpinfo.php"]):
        add(1300 + i, STRANGER, f"GET /{word}", 404, 231, "scan/2.3")
    add(1320, STRANGER, "GET /robots.txt", 200, 31)
    add(1335, STRANGER, "GET /old/settings.bak", 200, 104)
    add(1410, STRANGER, "POST /login", 403, 240)
    add(1431, STRANGER, "POST /login", 500, 245)
    add(1452, STRANGER, "POST /login", 200, 221)
    for i, n in enumerate(range(1001, 1041)):
        add(1470 + 2 * i, STRANGER, f"GET /api/orders/{n}",
            200 if n < 1004 else 404, 74 if n < 1004 else 21)
    add(1600, STRANGER,
        "GET /api/preview?url=http://127.0.0.1:8089/", 200, 71)
    return "\n".join(r for _, r in sorted(rows)) + "\n"


def auth():
    """The sign-in log, collected on the server, in local time.

    The second word is the machine that wrote the line."""
    zone = timezone(timedelta(hours=1))

    def line(second, text, host="portal"):
        when = (NIGHT + timedelta(seconds=second)).astimezone(zone)
        return f"{when.isoformat()} {host} {text}"

    return "\n".join([
        line(200, "sshd[811]: Accepted publickey for backup from "
                  "192.0.2.21 port 50122 ssh2"),
        line(1702, "sshd[902]: Failed password for root from "
                   f"{STRANGER} port 40110 ssh2"),
        line(1711, "sshd[904]: Failed password for portal from "
                   f"{STRANGER} port 40112 ssh2"),
        line(1719, "sshd[906]: Accepted password for portal from "
                   f"{STRANGER} port 40114 ssh2"),
        line(1765, "sudo: portal : TTY=pts/1 ; PWD=/srv ; USER=root ; "
                   "COMMAND=/usr/bin/crontab -e"),
        line(1822, "sshd[931]: Accepted publickey for portal from "
                   f"{SERVER} port 51820 ssh2 on desk-3", "desk-3"),
        line(4100, "sshd[990]: Accepted publickey for backup from "
                   "192.0.2.21 port 50410 ssh2"),
    ]) + "\n"


def total(data):
    """The checksum of the internet protocols."""
    data += b"\0" * (len(data) % 2)
    n = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while n >> 16:
        n = (n & 0xffff) + (n >> 16)
    return ~n & 0xffff


def packet(src, dst, proto, body):
    pack = lambda a: bytes(map(int, a.split(".")))
    head = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(body), 0, 0x4000,
                       64, proto, 0, pack(src), pack(dst))
    head = head[:10] + struct.pack("!H", total(head)) + head[12:]
    fake = pack(src) + pack(dst) + struct.pack("!BBH", 0, proto, len(body))
    at = 16 if proto == 6 else 6
    body = body[:at] + struct.pack("!H", total(fake + body)) + body[at + 2:]
    return b"\2\0\0\0\0\2" + b"\2\0\0\0\0\1" + b"\x08\x00" + head + body


def talk(src, sport, dst, dport, ask, answer, seq):
    """One whole TCP conversation: hello, question, answer, goodbye."""
    a, b, out = seq, seq + 5000, []

    def tcp(up, flags, data=b""):
        nonlocal a, b
        s, d = ((src, sport), (dst, dport)) if up else ((dst, dport),
                                                        (src, sport))
        one, two = (a, b) if up else (b, a)
        out.append(packet(s[0], d[0], 6, struct.pack(
            "!HHIIBBHHH", s[1], d[1], one, two if flags != 2 else 0, 0x50,
            flags, 64240, 0, 0) + data))
        step = len(data) + (1 if flags & 3 else 0)
        if up:
            a += step
        else:
            b += step

    for args in ((1, 2), (0, 18), (1, 16), (1, 24, ask), (0, 16),
                 (0, 24, answer), (1, 16), (1, 17), (0, 17), (1, 16)):
        tcp(*args)
    return out


def traffic():
    """Ninety minutes of web traffic from three desks, as a pcap file."""
    rng, talks = random.Random(11), []
    for i in range(60):
        desk = rng.choice(["192.0.2.31", "192.0.2.32", DESK])
        talks.append((rng.uniform(0, 5400), desk, "192.0.2.80",
                      f"GET /news/{i} HTTP/1.1\r\nHost: intranet.example\r\n"
                      "User-Agent: Mozilla/5.0\r\n\r\n", "x" * 400))
    for i in range(55):
        talks.append((2000 + 60 * i + rng.uniform(-2, 2), DESK, FAR,
                      f"GET /ping?id=desk-3&n={i} HTTP/1.1\r\n"
                      "Host: updates.example\r\nUser-Agent: larkupd/1.0"
                      "\r\n\r\n", "ok"))
    out = struct.pack("<IHHiIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1)
    for i, (at, src, dst, ask, text) in enumerate(sorted(talks)):
        reply = (f"HTTP/1.1 200 OK\r\nContent-Length: {len(text)}\r\n\r\n"
                 + text)
        for k, raw in enumerate(talk(src, 40000 + i, dst, 80, ask.encode(),
                                     reply.encode(), 1000 * i + 1)):
            when = NIGHT.timestamp() + at + k * 0.004
            out += struct.pack("<IIII", int(when), int(when % 1 * 1e6),
                               len(raw), len(raw)) + raw
    return out


NOTE = """#!/bin/sh
# HARMLESS PRACTICE FILE: the first line below ends it at once.
exit 0
AGENT="larkupd/1.0"
while true; do
  curl -s -A "$AGENT" "http://updates.example/ping?id=$(hostname)"
  sleep 60
done
"""

if __name__ == "__main__":
    HERE.mkdir(exist_ok=True)
    (HERE / "web.log").write_text(web())
    (HERE / "auth.log").write_text(auth())
    (HERE / "traffic.pcap").write_bytes(traffic())
    (HERE / "larkupd.txt").write_text(NOTE)
    print("written to", HERE)
