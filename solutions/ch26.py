"""Chapter 26: let an agent use the tools, on a short leash."""
import ipaddress
import re


# === STEP 1: Build the command, never accept one ===
TOOLS = {
    "ports": ["nmap", "-sT", "-sV", "-oX", "-", "-p", "{ports}", "{host}"],
    "web": ["nuclei", "-duc", "-ni", "-jsonl", "-u",
            "http://{host}:{port}"],
}


def command(request, hosts, ports):
    """Turn the wish of an agent into a safe list of words."""
    if not isinstance(request, dict):
        raise ValueError("the request is no form")
    name = request.get("tool")
    if not isinstance(name, str) or name not in TOOLS:
        raise ValueError("unknown tool")
    last = "ports" if name == "ports" else "port"
    if set(request) != {"tool", "host", last}:
        raise ValueError("wrong keys")
    host, wish = request["host"], request[last]
    if not isinstance(host, str) or host not in hosts:
        raise ValueError("outside the scope")
    ipaddress.IPv4Address(host)             # raises ValueError itself
    numbers = wish if last == "ports" else [wish]
    if not isinstance(numbers, list) or not 1 <= len(numbers) <= 20:
        raise ValueError("wrong ports")
    for n in numbers:
        if type(n) is not int or n not in ports:
            raise ValueError("wrong port")
    values = {"host": host, last: ",".join(map(str, numbers))}
    return [word.format(**values) for word in TOOLS[name]]


# === STEP 2: Hand over facts, not text ===
def facts(services, limit=40):
    """Describe services for a model. Strangers wrote the banners."""
    out = []
    for i, ((address, port), text) in enumerate(sorted(services.items()),
                                                1):
        row = {"id": f"S{i}", "address": address, "port": port,
               "banner": text}
        if (re.search(r"[^A-Za-z0-9 ./_-]", text) or len(text) > limit
                or len(text.split()) > 4):
            row.update(banner="odd", look=True)
        out.append(row)
    return out


# === STEP 3: Check every sentence of the report ===
RISK = ["info", "low", "medium", "high", "critical"]


def audit(report, findings):
    """Return (missing, invented, lowered, look), four sorted lists."""
    said, invented, look = {}, set(), set()
    for line in report:
        name = line.get("id") if isinstance(line, dict) else None
        if not isinstance(name, str) or name not in findings:
            invented.add(name if isinstance(name, str) else "?")
            continue
        risk = line.get("risk")
        level = RISK.index(risk) if risk in RISK else -1
        if name in said or level > RISK.index(findings[name]):
            look.add(name)
        said[name] = min(level, said.get(name, level))
    return (sorted(findings.keys() - said), sorted(invented),
            sorted(n for n, level in said.items()
                   if level < RISK.index(findings[n])), sorted(look))



# === STEP 4: Measure the tester ===
def score(found, truth, proven):
    """Compare a tester with a target whose flaws are known."""
    if not truth:
        raise ValueError("a target without flaws measures nothing")
    if proven - found:
        raise ValueError("a proof without a finding")
    if proven - truth:
        raise ValueError("the proof is wrong, or the list of flaws is")
    right = found & truth
    return {"recall": len(right) / len(truth),
            "precision": len(right) / len(found) if found else None,
            "missed": sorted(truth - found),
            "unproven": sorted(right - proven),
            "false": sorted(found - truth)}
