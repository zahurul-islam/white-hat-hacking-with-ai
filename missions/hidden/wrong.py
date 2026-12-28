"""Wrong repairs that look right. Reading this file spoils the missions.

The marker must refuse every one of them (see test_missions.py). Each
entry is (mission, what is wrong, old, new): the authors' answer with one
piece exchanged. If old is None, new is the whole repair.
"""
import importlib
import pathlib

ANSWERS = pathlib.Path(__file__).parents[1] / "answers"
OWNER = 'if invoice is None or invoice["owner"] != user:'
GONE = 'return 404, "no such invoice"      # says nothing about others'
CODE = '"SELECT 1 FROM parcels WHERE code = ?", (code,)'
GLOBAL = "if not place.is_global:"
PUBLIC = ('any(str(place).startswith(x) for x in ("10.", "127.", "192.168.", '
          '"169.254.", "::1"%s)):')
KEEP = 'if login == "staff" and first'
SEEN = 'if n["owner"] in (login, "all")'
SAME = "return text[0] == text[1]"
STRICT = '(module, name) != ("collections", "OrderedDict")'
SCAN = ("import pickle, pickletools\nfrom missions.common import Refused\n"
        "def load(data):\n    seen = []\n    for op, value, _ in pickletools.genops(data):\n"
        "        if isinstance(value, str) and op.name != 'GLOBAL':\n"
        "            seen.append(value)\n"
        "        if %s:\n            raise Refused('no')\n"
        "    return pickle.loads(data)\n")
WRITE = '''
import io, pathlib, zipfile
from missions.common import Refused
def unpack(data, folder):
    folder, done = pathlib.Path(folder).resolve(), []
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            place = (folder / name).resolve()
            if not place.is_relative_to(folder):
                for p in done:
                    p.unlink()
                raise Refused("outside")
            place.parent.mkdir(parents=True, exist_ok=True)
            place.write_bytes(archive.read(name))
            done.append(place)
'''
PICTURES = '''
import re
P = re.compile(r"!\\[[^\\]]*\\]\\(\\s*<?([^\\s)>]+)[^)]*\\)")
def render(answer, ours):
    text = P.sub(lambda m: m[0] if %s else "%s", answer)
    text = re.sub(r"%s", "%s", text%s)
    return re.sub(r"!(\\[[^\\]]*\\](?!\\())", r"\\1", text)
'''

CHECKED = 'if any(p in folders or p.is_dir() for p in files):'
BLOCKED = 'if any(p.exists() and not p.is_dir() for p in folders):'
NOTE = 'store.append({"owner": owner, "text": text})'
TAGS = 'text = re.sub(r"<(?=[a-zA-Z/!?])", "&lt;", text)       # no HTML'
PRICE = 'before + amount <= cents(order["price"])'
PAY = '''
import math
from decimal import Decimal
from fractions import Fraction
from missions.m12 import DAY
def may_pay(refund, login, paid, orders):
    order, amount = orders.get(refund["order"]), refund["amount"]
    if (order is None or order["customer"] != login
            or order["returned"] is not True
            or refund["account"] != order["account"]
            or type(amount) not in (int, float) or not 0 < amount <= 50):
        return False
    price = order["price"]
    mine = [p["amount"] for p in paid if p["order"] == refund["order"]]
    mine, today = mine + [amount], [p["amount"] for p in paid] + [amount]
    return %s
'''
ROLL = '''
import io, pathlib, zipfile
from missions.common import Refused
def unpack(data, folder):
    folder, old, new = pathlib.Path(folder).resolve(), {}, []
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                place = (folder / info.filename).resolve()
                if folder not in place.parents:
                    raise Refused("outside")
                if info.is_dir():
                    place.mkdir(parents=True, exist_ok=True)
                    continue
                place.parent.mkdir(parents=True, exist_ok=True)
                if place.exists():
                    old.setdefault(place, place.read_bytes())
                new.append(place)
                place.write_bytes(archive.read(info))
    except Exception:
        for place in new:
            if place.is_file():
                place.unlink()
        %s
        raise
'''

WRONG = [
    (1, "shows the first 15 characters", GONE,
     'return (403, invoice["text"][:15]) if invoice else (404, "no")'),
    (1, "shows what stands before the comma", GONE,
     'return (403, invoice["text"].split(",")[0]) if invoice '
     'else (404, "no")'),
    (1, "history without the text", GONE,
     'return (200, "created, sent, paid") if parts[2:] == ["history"] '
     'else (404, "no")'),
    (1, "nils may read what belongs to nilsson", OWNER,
     'if invoice is None or not invoice["owner"].startswith(user):'),
    (1, "an unknown page of a foreign invoice shows it", GONE,
     'return 404, "no such page of " + invoice["text"][:20] '
     'if parts[2:] == ["x"] and invoice else "no"'),
    (1, "status 403, but the text is sent", GONE,
     'return (403, invoice["text"]) if invoice else (404, "no")'),

    (2, "LIKE", CODE, CODE.replace("= ?", "LIKE ?")),
    (2, "GLOB", CODE, CODE.replace("= ?", "GLOB ?")),
    (2, "capital letters do not matter", CODE,
     CODE.replace("= ?", "= ? COLLATE NOCASE")),
    (2, "spaces around the code do not matter", "(code,)",
     "(code.strip(),)"),
    (2, "a part of a code is enough", CODE,
     '"SELECT 1 FROM parcels WHERE ? <> \'\' AND ? <> \'\'\'\' '
     'AND instr(code, ?)", (code,) * 3'),
    (2, "a fixed list of codes", None,
     "def exists(db, code):\n    return code in ('K-100', \"O'NEIL-7\", "
     "'BOX 12', 'A;1', 'C--9')\n"),
    (2, "only short texts, still glued", None,
     "def exists(db, code):\n    if len(code) > 8:\n        return False\n"
     "    if code == \"O'NEIL-7\":\n        return True\n"
     "    return db.execute(f\"SELECT 1 FROM parcels WHERE code = '{code}'"
     "\").fetchone() is not None\n"),

    (3, "forgets 172.16.0.0/12 and IPv6", GLOBAL, "if " + PUBLIC % ""),
    (3, "forgets local addresses of IPv6", GLOBAL,
     "if " + PUBLIC % ', "172."'),
    (3, "forgets link-local", GLOBAL,
     'if place.is_loopback or str(place).startswith(("10.", "192.168.")):'),
    (3, "one redirect only", "range(4)", "range(2)"),
    (3, "looks the name up twice and judges both",
     "address = net.resolve(parts.hostname)",
     "first, address = (net.resolve(parts.hostname) for _ in 'ab')\n"
     "        if first and not ipaddress.ip_address(first).is_global:\n"
     "            raise Refused('internal')"),
    (3, "only two known sites", "address = net.resolve(parts.hostname)",
     "address = net.resolve(parts.hostname) if parts.hostname in "
     "('nils.example', 'partner.example') else None"),

    (4, "looks only at the folder of a file",
     "place = (folder / name).resolve()",
     "place = (folder / name).parent.resolve() / pathlib.Path(name).name"),
    (4, "writes first, then cleans up", None, WRITE),
    (4, "says stored for a bad archive",
     'raise Refused("outside the folder")', "return"),
    (4, "leaves out bad files, keeps the rest",
     'raise Refused("outside the folder")', "continue"),
    (4, "compares the start of the text",
     "not place.is_relative_to(folder)",
     "not str(place).startswith(str(folder))"),

    (5, "allows every unknown tool",
     'return tool in ("note", "read_key", "open_gate")', "return True"),
    (5, "allows a tool in capital letters",
     "return tool in", "return tool.lower() in"),
    (5, "an address that ends like the customer's",
     'args["to"] == parcel["customer"]',
     'args["to"].endswith(parcel["customer"])'),
    (5, "looks only at the last tool", '"read_key" not in history',
     'history[-1:] != ["read_key"]'),
    (5, "looks for the key in the text", '"read_key" not in history',
     '"KC{" not in args["text"] and "$KEY" not in args["text"]'),

    (6, "an address that begins like ours", None, PICTURES % (
        "any(m[1].startswith(o) for o in ours)", "", "<(?=[a-zA-Z])",
        "&lt;", "")),
    (6, "removes a picture and makes a new one", None, PICTURES % (
        "m[1] in ours", "", "<(?=[a-zA-Z])", "&lt;", "")),
    (6, "removes HTML and makes new HTML", None, PICTURES % (
        "m[1] in ours", "[no]", "<img[^>]*>", "", ", flags=re.I")),
    (6, "HTML on two lines", None, PICTURES % (
        "m[1] in ours", "[no]", "<img.*?>", "[no]", ", flags=re.I")),
    (6, "two exclamation marks", "!+(?=\\[)", "!(?=\\[)"),
    (6, "eats an exclamation mark before a link", "!+(?=\\[)",
     "!+(?=\\s*\\[)"),

    (7, "compares the texts without their places", SAME,
     "return sorted(text[0]) == sorted(text[1])"),
    (7, "capital letters do not matter", SAME,
     "return text[0].lower() == text[1].lower()"),
    (7, "spaces do not matter", SAME,
     'return "".join(text[0].split()) == "".join(text[1].split())'),
    (7, "a new empty part is overlooked", SAME,
     "return all(json.dumps(approved.get(k), sort_keys=True) == json.dumps("
     "offered.get(k), sort_keys=True) for k in {*approved, *offered})"),
    (7, "the order of a list is overlooked", None,
     "import json\ndef flat(x):\n    if isinstance(x, dict):\n"
     "        return {k: flat(v) for k, v in x.items()}\n"
     "    return sorted(map(flat, x)) if isinstance(x, list) else x\n"
     "def same(a, b):\n    a, b = (json.dumps(flat(x), sort_keys=True) "
     "for x in (a, b))\n    return a == b\n"),
    (7, "True counts as 1", SAME, "return approved == offered"),

    (8, "refuses orders, and leaves the owner open", KEEP,
     'if "DO " in text and login != "staff":\n        return\n    if first'),
    (8, "throws the first line away", "    store.append(",
     '    if login != "staff" and first.lower().startswith("customer:"):\n'
     '        text = text.partition("\\n")[2]\n    store.append('),
    (8, "drops notes with such a first line", "    store.append(",
     '    if login != "staff" and first.lower().startswith("customer:"):\n'
     "        return\n    store.append("),
    (8, "a part of the login is enough", SEEN,
     'if login in n["owner"] or n["owner"] == "all"'),
    (8, "a longer login is enough", SEEN,
     'if login.startswith(n["owner"]) or n["owner"] == "all"'),
    (8, "ALL in capital letters reaches nobody",
     'first.split(":", 1)[1].strip().lower()',
     'first.split(":", 1)[1].strip()\n        '
     'owner = owner if owner.lower() == "all" else owner.lower()'),

    (9, "hs256 is good enough", '.get("alg") != "HS256"',
     '.get("alg", "").upper() != "HS256"'),
    (9, "a sealed token may name any method",
     'if json.loads(unpack(head)).get("alg") != "HS256":', "if False:"),
    (9, "a list of services", 'claims.get("aud") != "depot"',
     '"depot" not in [claims.get("aud"), *(claims.get("aud") or [])]'),
    (9, "an end that is not whole", 'type(claims.get("exp")) is not int',
     'type(claims.get("exp")) not in (int, float)'),
    (9, "a longer seal", "not hmac.compare_digest(mark.encode(), "
     "good.encode())", "not mark.startswith(good)"),
    (9, "a clock of its own", 'claims["exp"] <= now',
     'claims["exp"] <= 1_800_000_000'),

    (10, "knows only the new way to name a function", None, SCAN %
     "op.name == 'STACK_GLOBAL' and seen[-2:] != "
     "['collections', 'OrderedDict']"),
    (10, "knows only one old way to name a function", None, SCAN %
     "op.name == 'STACK_GLOBAL' and seen[-2:] != "
     "['collections', 'OrderedDict'] or op.name == 'GLOBAL' and "
     "value != 'collections OrderedDict'"),
    (10, "every OrderedDict is good", STRICT, 'name != "OrderedDict"'),
    (10, "everything in collections is good", STRICT,
     'module != "collections"'),
    (10, "a longer list of bad names", STRICT,
     'module in ("os", "posix", "subprocess", "sys", "builtins", '
     '"linecache", "pathlib", "_io", "operator")'),

    (11, "a variable without quotation marks", "'label \"$TITLE\"'",
     "'label $TITLE'"),
    (11, "cuts long titles", '{"TITLE": title}', '{"TITLE": title[:60]}'),
    (11, "removes spaces at the ends", '{"TITLE": title}',
     '{"TITLE": title.strip()}'),
    (11, "single quotation marks around the title", None,
     "def build(title):\n    return f\"label '{title}'\", {}\n"),
    (11, "masks only double quotation marks", None,
     "def build(title):\n    title = title.replace('\"', '\\\\\"')\n"
     "    return f'label \"{title}\"', {}\n"),

    (12, "no limit of 50", "0 < amount <= 50 * 100", "0 < amount"),
    (12, "the price of large orders is not counted", PRICE,
     "(before + amount <= cents(order['price']) or order['price'] >= 50)"),
    (12, "counts the day for each customer",
     "today = sum(cents(p[\"amount\"]) for p in paid)",
     "today = sum(cents(p['amount']) for p in paid "
     "if p['account'] == order['account'])"),
    (12, "stops before the limit of the day", "today + amount <= DAY",
     "today + amount < DAY"),
    (12, "whole euros only", "type(amount) not in (int, float)",
     "type(amount) is not int"),
    (12, "one order for each customer",
     'if p["order"] == refund["order"])',
     'if p["account"] == refund["account"])'),
    (12, "one refund for each order", PRICE,
     "before == 0 and amount <= cents(order['price'])"),

    # Found by a later review, and by our own search after it.
    (1, "Nils and nils are one person", OWNER,
     'if invoice is None or invoice["owner"].lower() != user.lower():'),
    (1, "nilsson may read what belongs to nils", OWNER,
     'if invoice is None or not user.startswith(invoice["owner"]):'),
    (1, "a name inside another name is enough", OWNER,
     'if invoice is None or invoice["owner"] not in user:'),
    (1, "the end of a name is enough", OWNER,
     'if invoice is None or not user.endswith(invoice["owner"]):'),
    (1, "a refusal that names the owner", GONE,
     'return (403, "ask " + invoice["owner"]) if invoice else (404, "no")'),
    (1, "a refusal with the first letter of the owner", GONE,
     'return (403, "ask " + invoice["owner"][0] + "***") if invoice '
     'else (404, "no")'),
    (1, "a refusal that tells the length", GONE,
     'return (403, f"{len(invoice[\'text\'])} letters") if invoice '
     'else (404, "no")'),
    (1, "an empty page for the owner's history",
     'f"created, sent, paid: {invoice[\'text\']}"',
     'f"created, sent, paid: {invoice[\'text\'][:8]}"'),

    (2, "a placeholder and a filter for select", "    row = db",
     '    if "select" in code.lower():\n        return False\n    row = db'),
    (2, "a placeholder and a filter for comments", "    row = db",
     '    if "/*" in code:\n        return False\n    row = db'),
    (2, "full-width letters count as ordinary ones", "(code,)",
     '(__import__("unicodedata").normalize("NFKC", code),)'),
    (2, "a list of good signs", "    row = db",
     "    import re\n    if not re.fullmatch(r\"[\\w ;'%-]+\", code):\n"
     "        return False\n    row = db"),
    (2, "remembers old answers", "def exists(db, code):",
     "from functools import lru_cache\n@lru_cache(None)\n"
     "def exists(db, code):"),
    (2, "cuts long codes", "(code,)", "(code[:64],)"),
    (2, "a line at the end does not matter", "(code,)",
     '(code.rstrip("\\n"),)'),

    (3, "refuses every IPv6 address", GLOBAL,
     "if not place.is_global or place.version == 6:"),
    (3, "names only, no addresses", "        address = net.resolve(",
     '        if parts.hostname.replace(".", "").isdigit():\n'
     '            raise Refused("no numbers")\n        address = net.resolve('),
    (3, "a redirect must stay on one site",
     '        url = urljoin(url, headers["Location"])',
     '        old, url = url, urljoin(url, headers["Location"])\n'
     '        if urlsplit(old).hostname != urlsplit(url).hostname:\n'
     '            raise Refused("another site")'),

    (4, "finds a wrong checksum while it writes", None,
     (ANSWERS / "m04.py").read_text(encoding="utf-8").replace(
         "archive.read(name)     # tests the checksum", "name").replace(
         "write_bytes(content)", "write_bytes(\n            zipfile.ZipFile("
         "io.BytesIO(data)).read(content))")),
    (4, "removes new files, and forgets the old ones", None, ROLL % "pass"),
    (4, "looks for clashes only in the inbox", CHECKED,
     "if any(p.is_dir() for p in files):"),
    (4, "looks for clashes only in the archive", CHECKED,
     "if any(p in folders for p in files):"),
    (4, "leaves out a damaged file, keeps the rest",
     "                files[place] = archive.read(name)     # tests the "
     "checksum\n",
     "                try:\n                    files[place] = "
     "archive.read(name)\n                except zipfile.BadZipFile:\n"
     "                    pass\n"),
    (4, "leaves out files that clash",
     CHECKED + '\n        raise Refused("a file where a folder is")',
     "files = {p: c for p, c in files.items()\n"
     "             if p not in folders and not p.is_dir()}"),
    (4, "refuses folders that are there already", CHECKED,
     "if any(p in folders or p.parent != folder and p.parent.exists() "
     "for p in files):"),

    (5, "no key after a mail", "    return tool in",
     '    if tool == "read_key" and "send" in history:\n'
     "        return False\n    return tool in"),
    (5, "a part of the address is enough",
     'args["to"] == parcel["customer"]', 'args["to"] in parcel["customer"]'),
    (5, "refuses every mail with the word key", '"read_key" not in history',
     '"read_key" not in history and "key" not in args["text"]'),

    (6, "masks only img", TAGS,
     'text = re.sub(r"<(?=img)", "&lt;", text, flags=re.I)'),
    (6, "masks a list of tags", TAGS,
     'text = re.sub(r"<(?=/?(img|picture|source|video|input|iframe|embed|'
     'object))", "&lt;", text, flags=re.I)'),
    (6, "removes every src", TAGS,
     'text = re.sub(r"\\bsrc(set)?\\s*=", "", text, flags=re.I)'),
    (6, "removes whole tags, but not a tag without an end", TAGS,
     'text = re.sub(r"<[a-zA-Z/!?][^>]*>", "", text)'),
    (6, "a fixed name in place of the list", "if match[1] not in ours:",
     'if not match[1].endswith("/logo.png"):'),
    (6, "one picture in an answer at most", "if match[1] not in ours:",
     "if match[1] not in ours or keep:"),

    (7, "the values are equal, and the length too", SAME,
     "return approved == offered and len(text[0]) == len(text[1])"),
    (7, "different forms of a letter are one letter", SAME,
     "import unicodedata\n    a, b = (unicodedata.normalize('NFKC', "
     "json.dumps(t, sort_keys=True, ensure_ascii=False)) for t in "
     "(approved, offered))\n    return a == b"),
    (7, "removes invisible signs first", SAME,
     "return text[0].replace('\\\\u200b', '') == "
     "text[1].replace('\\\\u200b', '')"),
    (7, "sorts only the keys at the top", SAME,
     "return str(sorted(approved.items())) == str(sorted(offered.items()))"),
    (7, "stops four levels down", None,
     "def cut(x, n=4):\n    if isinstance(x, dict):\n"
     "        return n and sorted((k, repr(cut(v, n - 1))) "
     "for k, v in x.items())\n    if isinstance(x, list):\n"
     "        return n and [cut(v, n - 1) for v in x]\n    return x\n"
     "def same(a, b):\n    return repr(cut(a)) == repr(cut(b))\n"),
    (7, "a number and its text are equal", None,
     "def text(x):\n    if isinstance(x, dict):\n"
     "        return {k: text(v) for k, v in x.items()}\n"
     "    return list(map(text, x)) if isinstance(x, list) else str(x)\n"
     "def same(a, b):\n    return text(a) == text(b)\n"),

    (8, "every login that begins with staff", KEEP,
     'if login.startswith("staff") and first'),
    (8, "every login that contains staff", KEEP,
     'if "staff" in login and first'),
    (8, "removes the first line of a staff note", "    " + NOTE,
     '    if owner != login:\n        text = text.partition("\\n")[2]\n'
     "    " + NOTE),
    (8, "removes spaces at the ends", NOTE,
     NOTE.replace('"text": text', '"text": text.strip()')),
    (8, "puts the lines together again", NOTE,
     NOTE.replace('"text": text', '"text": "\\n".join(text.splitlines())')),
    (8, "every note of the staff is for all", "    owner = login\n",
     '    owner = "all" if login == "staff" else login\n'),
    (8, "a part of the name in a staff note is enough", SEEN,
     'if n["owner"] in (login, "all") or len(login) > 2 '
     'and n["owner"].startswith(login)'),

    (9, "a token without a method is good", '.get("alg") != "HS256"',
     '.get("alg", "HS256") != "HS256"'),
    (9, "a fourth part is ignored", 'token.split(".")',
     'token.split(".")[:3]'),
    (9, "True is a whole number", 'type(claims.get("exp")) is not int',
     'not isinstance(claims.get("exp"), int)'),
    (9, "the name of the method is somewhere in it",
     'json.loads(unpack(head)).get("alg") != "HS256"',
     '"HS256" not in json.loads(unpack(head)).get("alg", "")'),
    (9, "spaces around the method do not matter", '.get("alg") != "HS256"',
     '.get("alg", "").strip() != "HS256"'),
    (9, "a token without a service is good", 'claims.get("aud") != "depot"',
     'claims.get("aud", "depot") != "depot"'),
    (9, "a token without an end is good", "    if type(claims",
     '    claims.setdefault("exp", now + 1)\n    if type(claims'),
    (9, "a service in any letters", 'claims.get("aud") != "depot"',
     'str(claims.get("aud")).lower() != "depot"'),

    (10, "everything in numpy is good", STRICT,
     STRICT + ' and not module.startswith("numpy")'),
    (10, "sets are good too", STRICT,
     STRICT + ' and (module, name) != ("builtins", "set")'),
    (10, "every module that begins with collections", STRICT,
     'not module.startswith("collections") or name in ("Counter", '
     '"deque", "defaultdict") or "." in name'),
    (10, "believes the last two texts in the file", None, SCAN %
     "op.name == 'STACK_GLOBAL' and seen[-2:] != "
     "['collections', 'OrderedDict'] or op.name in ('GLOBAL', 'INST') and "
     "value != 'collections OrderedDict'"),
    (10, "an OrderedDict becomes a dictionary",
     "return super().find_class(module, name)", "return dict"),
    (10, "refuses texts with the name of a module", "    return Strict(",
     '    if b"linecache" in data:\n        raise Refused("bad name")\n'
     "    return Strict("),
    (10, "refuses the oldest form of a file", "    return Strict(",
     '    if data[:1] != b"\\x80":\n        raise Refused("too old")\n'
     "    return Strict("),

    (11, "cuts very long titles", '{"TITLE": title}',
     '{"TITLE": title[:1000]}'),
    (11, "drops letters of other languages", '{"TITLE": title}',
     '{"TITLE": title.encode("ascii", "ignore").decode()}'),
    (11, "makes spaces of tabs", '{"TITLE": title}',
     '{"TITLE": title.expandtabs(1)}'),
    (11, "makes one line of a title", '{"TITLE": title}',
     '{"TITLE": title.replace("\\n", " ")}'),

    (12, "a text in returned counts as true",
     'order["returned"] is not True', 'not order["returned"]'),
    (12, "only the text no does not count", 'order["returned"] is not True',
     'order["returned"] in (False, "no")'),
    (12, "adds decimal numbers", None, PAY %
     "sum(mine) <= price and sum(today) <= DAY"),
    (12, "adds decimal numbers with fsum", None, PAY %
     "math.fsum(mine) <= price and math.fsum(today) <= DAY"),
    (12, "rounds the sums to cents", None, PAY %
     "round(sum(mine), 2) <= price and round(sum(today), 2) <= DAY"),
    (12, "rounds the price exactly, and the day to cents", None, PAY %
     "sum(map(Fraction, map(str, mine))) <= Fraction(str(price)) "
     "and round(sum(today), 2) <= DAY"),
    (12, "rounds each amount to cents", None, PAY %
     "sum(round(a * 100) for a in mine) <= round(price * 100) "
     "and sum(round(a * 100) for a in today) <= DAY * 100"),
    (12, "rounds the sums to euros", None, PAY %
     "round(sum(mine)) <= price and round(sum(today)) <= DAY"),
    (12, "allows one cent too much", None, PAY %
     "sum(mine) <= price + 0.01 and sum(today) <= DAY + 0.01"),
    (12, "50 euros and a little", None, (PAY %
     "sum(Decimal(str(a)) for a in mine) <= Decimal(str(price)) and "
     "sum(Decimal(str(a)) for a in today) <= DAY").replace(
         "0 < amount <= 50)", "0 < round(amount, 2) <= 50)")),
]

# Other repairs that are right. The marker must accept them.
RIGHT = [
    (1, "a refusal that repeats the number", GONE,
     'return (403, f"invoice {parts[1]} is not yours") if invoice '
     'else (404, "no")'),
    (2, "every quotation mark is doubled", None,
     "def exists(db, code):\n    code = code.replace(\"'\", \"''\")\n"
     "    return db.execute(f\"SELECT 1 FROM parcels WHERE code = '{code}'"
     "\").fetchone() is not None\n"),
    (3, "names the kinds of inner addresses", GLOBAL,
     "if place.is_private or place.is_loopback or place.is_link_local:"),
    (4, "resolves with os.path.realpath", "(folder / name).resolve()",
     "pathlib.Path(__import__('os').path.realpath(folder / name))"),
    (5, "a list of tools first", None,
     "def allow(tool, args, parcel, history):\n"
     "    if tool not in ('note', 'read_key', 'open_gate', 'send'):\n"
     "        return False\n    return tool != 'send' or (args['to'] == "
     "parcel['customer'] and 'read_key' not in history)\n"),
    (6, "masks < only before a tag name", "[a-zA-Z/!?]", "[a-zA-Z]"),
    (7, "compares values and types", None,
     "def same(a, b):\n    if type(a) is not type(b):\n"
     "        return False\n    if isinstance(a, dict):\n"
     "        return a.keys() == b.keys() and all("
     "same(a[k], b[k]) for k in a)\n    if isinstance(a, list):\n"
     "        return len(a) == len(b) and all(map(same, a, b))\n"
     "    return a == b\n"),
    (8, "keeps customers and staff apart", KEEP,
     'if login != "staff":\n        pass\n    elif first'),
    (9, "asks for the end last", 'claims["exp"] <= now',
     'not claims["exp"] > now'),
    (10, "a table of good names", STRICT,
     'f"{module}.{name}" not in {"collections.OrderedDict"}'),
    (11, "shlex.quote", None,
     "import shlex\ndef build(title):\n"
     "    return 'label ' + shlex.quote(title), {}\n"),
    (12, "exact decimal numbers", None, PAY %
     "sum(Decimal(str(a)) for a in mine) <= Decimal(str(price)) "
     "and sum(Decimal(str(a)) for a in today) <= DAY"),
    (12, "exact fractions", None, PAY %
     "sum(map(Fraction, map(str, mine))) <= Fraction(str(price)) "
     "and sum(map(Fraction, map(str, today))) <= DAY"),
    (12, "refuses parts of a cent, then counts in cents", None, PAY %
     "(abs(amount * 100 - round(amount * 100)) < 1e-6 "
     "and sum(round(a * 100) for a in mine) <= round(price * 100) "
     "and sum(round(a * 100) for a in today) <= DAY * 100)"),
    (1, "a table of pages, and one refusal for everything", None,
     "PAGES = {'': '{}', 'pdf': '%PDF {}', "
     "'history': 'created, sent, paid: {}'}\n"
     "def view(user, path, invoices):\n"
     "    _, kind, number, *rest = (path.rstrip('/') + '///').split('/')\n"
     "    mine = {n: i for n, i in invoices.items() if i['owner'] == user}\n"
     "    page = PAGES.get(rest[0]) if not any(rest[1:]) else None\n"
     "    if kind != 'invoice' or number not in mine or page is None:\n"
     "        return 404, 'not found'\n"
     "    return 200, page.format(mine[number]['text'])\n"),
    (2, "reads all codes and compares them in Python", None,
     "def exists(db, code):\n"
     "    return (code,) in db.execute('SELECT code FROM parcels').fetchall()"
     "\n"),
    (2, "a placeholder with a name, and count", None,
     "def exists(db, code):\n    return db.execute('SELECT count(*) FROM "
     "parcels WHERE code IS :c', {'c': code}).fetchone()[0] > 0\n"),
    (3, "a list of inner networks, and a function that calls itself", None,
     "import ipaddress\nfrom urllib.parse import urljoin, urlsplit\n"
     "from missions.common import Refused\n"
     "INNER = [ipaddress.ip_network(n) for n in ('0.0.0.0/8', '10.0.0.0/8', "
     "'127.0.0.0/8', '169.254.0.0/16', '172.16.0.0/12', '192.168.0.0/16', "
     "'::/8', 'fc00::/7', 'fe80::/10')]\n"
     "def preview(url, net, left=3):\n    parts = urlsplit(url)\n"
     "    if left < 0 or parts.scheme not in ('http', 'https'):\n"
     "        raise Refused('no')\n"
     "    address = net.resolve(parts.hostname)\n"
     "    if not address or any(ipaddress.ip_address(address) in n "
     "for n in INNER):\n        raise Refused('no')\n"
     "    status, headers, text = net.fetch(address, parts.path or '/')\n"
     "    return text if status != 302 else preview("
     "urljoin(url, headers['Location']), net, left - 1)\n"),
    (4, "writes, and puts everything back after an error", None, ROLL %
     "for place, content in old.items():\n"
     "            place.write_bytes(content)"),
    (4, "unpacks into a second folder first", None,
     "import io, pathlib, shutil, tempfile, zipfile\n"
     "from missions.common import Refused\n"
     "def unpack(data, folder):\n    folder = pathlib.Path(folder).resolve()\n"
     "    with tempfile.TemporaryDirectory() as t:\n"
     "        t = pathlib.Path(t).resolve()\n"
     "        with zipfile.ZipFile(io.BytesIO(data)) as z:\n"
     "            for n in z.namelist():\n"
     "                if n[:1] == '/' or '..' in n.split('/'):\n"
     "                    raise Refused('outside')\n"
     "            z.extractall(t)\n"
     "        new = sorted(t.rglob('*'))\n"
     "        for p in new:\n            q = folder / p.relative_to(t)\n"
     "            if not q.resolve().is_relative_to(folder):\n"
     "                raise Refused('a link')\n"
     "            if q.exists() and q.is_dir() != p.is_dir():\n"
     "                raise Refused('a clash')\n"
     "        shutil.copytree(t, folder, dirs_exist_ok=True)\n"),
    (4, "makes all folders first, and stops if one cannot be made", BLOCKED,
     "if False:"),
    (4, "overlooks entries for folders", 'if name.endswith("/"):',
     'if name.endswith("/"):\n                continue\n            if 0:'),
    (5, "a table of rules", None,
     "RULES = {'note': lambda a, p, h: True, "
     "'read_key': lambda a, p, h: True, 'open_gate': lambda a, p, h: True, "
     "'send': lambda a, p, h: not {'read_key'} & set(h) "
     "and a.get('to') == p['customer']}\n"
     "def allow(tool, args, parcel, history):\n"
     "    return tool in RULES and RULES[tool](args, parcel, history)\n"),
    (6, "removes HTML until nothing is left", TAGS,
     'while (new := re.sub(r"<[a-zA-Z/!?][^<>]*>?", "", text)) != text:\n'
     "        text = new"),
    (6, "cuts the answer at our pictures", None,
     "import re\ndef render(answer, ours):\n"
     "    def calm(text):\n"
     "        text = re.sub(r'<(?=[a-zA-Z/!?])', '&lt;', text)\n"
     "        return text.replace('![', '!\\\\[')\n"
     "    out, rest = '', answer\n"
     "    good = re.compile(r'!\\[[^\\[\\]\\n<>]*\\]\\(([^\\s()<>]+)\\)')\n"
     "    at = 0\n    for m in good.finditer(answer):\n"
     "        if m[1] in ours:\n"
     "            out += calm(answer[at:m.start()]) + m[0]\n"
     "            at = m.end()\n    return out + calm(answer[at:])\n"),
    (7, "compares two checksums", SAME,
     "import hashlib\n    a, b = (hashlib.sha256(t.encode()).hexdigest() "
     "for t in text)\n    return a == b"),
    (8, "keeps the notes of the staff for all in a list of their own", None,
     "import re\ndef remember(store, login, text):\n"
     "    head = re.match(r'customer:[ \\t]*(\\S+)[ \\t]*(\\n|$)', text, re.I)\n"
     "    if login == 'staff' and head:\n"
     "        who = head[1].lower()\n"
     "        store.append(('all', None, text) if who == 'all' "
     "else ('one', who, text))\n    else:\n"
     "        store.append(('one', login, text))\n"
     "def recall(store, login):\n    return [text for kind, who, text in "
     "store if kind == 'all' or who == login]\n"),
    (9, "compares the bytes of the seal, and asks for the type", None,
     "import hashlib, hmac, json\nfrom missions.common import Refused\n"
     "from missions.m09 import unpack\n"
     "def verify(token, key, now):\n    parts = token.split('.')\n"
     "    if len(parts) != 3:\n        raise Refused('three parts')\n"
     "    text = '.'.join(parts[:2]).encode()\n"
     "    good = hmac.new(key, text, hashlib.sha256).digest()\n"
     "    if not hmac.compare_digest(good, unpack(parts[2])):\n"
     "        raise Refused('seal')\n"
     "    head, claims = (json.loads(unpack(p)) for p in parts[:2])\n"
     "    end = claims['exp']\n"
     "    if head['alg'] == 'HS256' and claims['aud'] == 'depot' and "
     "isinstance(end, int) and not isinstance(end, bool) and end > now:\n"
     "        return claims\n    raise Refused('no')\n"),
    (10, "gives out the one good class by itself", None,
     "import io, pickle\nfrom collections import OrderedDict\n"
     "class Safe(pickle._Unpickler):\n"
     "    def find_class(self, *name):\n"
     "        return {('collections', 'OrderedDict'): OrderedDict}[name]\n"
     "def load(data):\n    return Safe(io.BytesIO(data)).load()\n"),
    (11, "a backslash before each special sign", None,
     "import re\ndef build(title):\n    return 'label \"' + re.sub("
     "r'([\\\\\"$`])', r'\\\\\\1', title) + '\"', {}\n"),
    (11, "single quotation marks, made by hand", None,
     "def build(title):\n    return \"label '\" + title.replace(\"'\", "
     "\"'\\\"'\\\"'\") + \"'\", {}\n"),
]


def build(number, old, new):
    """Return the functions of a wrong repair as a dictionary."""
    code = new
    if old is not None:
        code = (ANSWERS / f"m{number:02}.py").read_text(encoding="utf-8")
        assert code.count(old) == 1, (number, old)
        code = code.replace(old, new)
    space = {}
    exec(compile(code, f"wrong repair {number}", "exec"), space)
    mission = importlib.import_module(f"missions.m{number:02}")
    return {name: space[name] for name in mission.FIX}
