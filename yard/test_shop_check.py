"""Does the checker see each hole, and only that hole?

The repaired shop gets each of its eight holes back, one at a time.
"""
import concurrent.futures
import pathlib
import tempfile
import unittest

from yard import shop_check

HERE = pathlib.Path(__file__).parent
WEAK, SAFE = HERE / "shop_app.py", HERE / "shop_app_safe.py"
QUERY = '''"select id, item, note from orders where owner = ? "
                "and instr(lower(item), lower(?)) > 0", (name, word))'''
# hole: [(repaired text, text with the hole)]
REOPEN = {
    1: [('''"select id, item, note from orders where id = ? and owner = ?",
            (number, self.user()[0])).fetchone()''',
         '''"select id, item, note from orders where id = ?",
            (number,)).fetchone()'''),
        ('''        number = self.order(parts[1])[0]
''', '''        number = parts[1]
''')],
    2: [('''        number = self.order(parts[1])[0]
        self.db.execute("delete from orders where id = ? and owner = ?",
                        (number, self.user()[0]))''',
         '''        number = parts[1]
        self.db.execute("delete from orders where id = ?", (number,))''')],
    3: [('if role != "staff":', "if not role:")],
    4: [("values = [data[n] for n in names]",
         "values = [data[n] for n in names]; self.sent = data"),
        ('password, "customer")',
         'password, self.sent.get("role", "customer"))')],
    5: [(QUERY, '''f"select id, item, note from orders where owner = "
                f"'{name}' and item like '%{word}%'")''')],
    6: [("html.escape(note)", "note")],
    7: [("return hashlib.scrypt(password.encode(), salt=salt,\n"
         "                          n=2**14, r=8, p=5)", "return hashlib.sha256(password.encode()).digest()")],
    8: [("if len(recent) >= MOST_WRONG:", "if False:")],
}


def rows(source):
    with tempfile.TemporaryDirectory() as place:
        file = pathlib.Path(place) / "app.py"
        file.write_text(source, encoding="utf-8")
        return shop_check.check(file)


def open_holes(result):
    return [int(s[0]) for kind, s, fault in result
            if kind == "attack" and fault]


class Checker(unittest.TestCase):
    def test_the_weak_shop_works_and_has_all_eight_holes(self):
        result = shop_check.check(WEAK)
        self.assertEqual([r for r in result if r[0] == "honest" and r[2]], [])
        self.assertEqual(open_holes(result), list(range(1, 9)))

    def test_the_repaired_shop_works_and_has_none(self):
        result = shop_check.check(SAFE)
        self.assertEqual([r for r in result if r[2]], [])
        self.assertEqual(len(result), 13)

    def test_each_hole_is_seen_alone(self):
        sources = []
        for changes in REOPEN.values():
            source = SAFE.read_text(encoding="utf-8")
            for old, new in changes:
                self.assertEqual(source.count(old), 1, old)
                source = source.replace(old, new)
            sources.append(source)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for hole, result in zip(REOPEN, pool.map(rows, sources)):
                with self.subTest(hole=hole):
                    self.assertEqual(open_holes(result), [hole])

    def test_a_salt_without_a_slow_function_is_not_enough(self):
        old, _ = REOPEN[7][0]
        source = SAFE.read_text(encoding="utf-8")
        self.assertEqual(source.count(old), 1)
        source = source.replace(
            old, "return hashlib.sha256(salt + password.encode()).digest()")
        self.assertEqual(open_holes(rows(source)), [7])

    def test_a_broken_shop_is_not_attacked(self):
        for source in ("raise SystemExit", "import time; time.sleep(60)",
                       SAFE.read_text(encoding="utf-8").replace(
                           'parts == ["orders"]', 'parts == ["nothing"]')):
            with self.subTest(source=source[:20]):
                result = rows(source)
                self.assertTrue(any(r[2] for r in result))
                self.assertEqual([r for r in result if r[0] == "attack"], [])


if __name__ == "__main__":
    unittest.main()
