import json
import pathlib
import pickle
import tempfile
from collections import OrderedDict

from tools.case import Case


class Touch:
    """Loading this pickle creates a harmless file."""

    def __init__(self, path):
        self.path = path

    def __reduce__(self):
        return pathlib.Path.touch, (pathlib.PurePath(self.path),)


def weights(head, data=b"", size=None):
    text = head if isinstance(head, bytes) else json.dumps(head).encode()
    size = len(text) if size is None else size
    return size.to_bytes(8, "little") + text + data


def entry(shape, begin, end, dtype="F32"):
    return {"dtype": dtype, "shape": shape, "data_offsets": [begin, end]}


class Test(Case):
    chapter = "ch19"

    def test_step1_plain_data(self):
        data = {"a": [1, 2.5, None, True, -7, 2 ** 80], "b": ("x", b"y"),
                "c": {1, 2}, "d": frozenset("z"), "e": {}, "f": "é" * 300}
        for protocol in (4, 5):
            raw = pickle.dumps(data, protocol)
            self.assertEqual(self.m.beyond_data(raw), [], protocol)
        self.assertEqual(self.m.beyond_data(pickle.dumps([1], 0)), [])

    def test_step1_code_is_found_and_not_run(self):
        with tempfile.TemporaryDirectory() as folder:
            mark = pathlib.Path(folder) / "ran"
            for protocol in range(6):
                raw = pickle.dumps({"w": [1], "x": Touch(mark)}, protocol)
                found = self.m.beyond_data(raw)
                self.assertIn("REDUCE", found, protocol)
                self.assertFalse(mark.exists())

    def test_step1_harmless_classes_are_named_too(self):
        found = self.m.beyond_data(pickle.dumps(OrderedDict(a=1), 4))
        self.assertEqual(found, ["REDUCE", "STACK_GLOBAL"])

    def test_step1_broken_files(self):
        good = pickle.dumps([1, 2])
        for raw in (b"", b"PK\x03\x04", good[:-1], good + good, good + b"x"):
            self.assertEqual(self.m.beyond_data(raw), ["UNREADABLE"], raw)

    def test_step1_every_order_that_is_not_plain(self):
        pair = b"shop\nMug\n"
        for order, name in (
            (b"c" + pair, "GLOBAL"), (b"i" + pair, "INST"), (b"o", "OBJ"),
            (b"b", "BUILD"), (b"R", "REDUCE"), (b"\x81", "NEWOBJ"),
            (b"\x92", "NEWOBJ_EX"), (b"\x93", "STACK_GLOBAL"),
            (b"P7\n", "PERSID"), (b"Q", "BINPERSID"), (b"\x82\x01", "EXT1"),
        ):
            raw = b"]" + order + b"."
            self.assertEqual(self.m.beyond_data(raw), [name])
            self.assertEqual(self.m.beyond_data(b"]" + order + raw[1:]),
                             [name])
        self.assertEqual(self.m.beyond_data(b"]Rbob."),
                         ["BUILD", "OBJ", "REDUCE"])

    def test_step1_a_broken_file_with_code(self):
        for raw in (b"cshop\nMug\n", b"]R", b"cshop\nMug\n.x", b"]R\xff."):
            self.assertEqual(self.m.beyond_data(raw), ["UNREADABLE"], raw)

    def test_step2_a_good_file(self):
        head = {"__metadata__": {"format": "pt"},
                "b": entry([2], 24, 32), "a": entry([2, 3], 0, 24)}
        self.assertEqual(self.m.read_plan(weights(head, b"\0" * 32)),
                         {"a": [2, 3], "b": [2]})

    def test_step2_scalars_and_empty_tensors(self):
        head = {"n": entry([], 0, 8, "I64"), "z": entry([0, 4], 8, 8)}
        self.assertEqual(self.m.read_plan(weights(head, b"\0" * 8)),
                         {"n": [], "z": [0, 4]})
        self.assertEqual(self.m.read_plan(weights({})), {})

    def refused(self, raw):
        with self.assertRaises(ValueError):
            self.m.read_plan(raw)

    def test_step2_a_length_that_lies(self):
        for raw in (b"", b"\x02", weights({}, size=2 ** 60),
                    weights({}, size=3), weights({}, size=0),
                    weights(b" " * 1_000_001 + b"{}")):
            self.refused(raw)

    def test_step2_a_header_that_is_not_a_plan(self):
        for head in (b"[]", b"{", b"\xff\xff", b"7", b'"text"',
                     b"[" * 90000, {"a": 1}, {"a": {}}, {"a": None},
                     {"a": entry([1], 0, 4, "OBJ")}):
            self.refused(weights(head, b"\0" * 4))

    def test_step2_the_format_of_the_header(self):
        for head in (b" {}", b"\n{}", "{}".encode("utf-16"),
                     "{}".encode("utf-16-le"), "{}".encode("utf-32-le"),
                     b"\xef\xbb\xbf{}"):
            self.refused(weights(head))
        self.assertEqual(self.m.read_plan(weights(b"{}  ")), {})

    def test_step2_metadata_holds_only_texts(self):
        for notes in (7, None, [], "pt", {"format": 1}, {"a": {"b": "c"}},
                      {"a": "ok", "b": None}):
            self.refused(weights({"__metadata__": notes}))
        self.assertEqual(self.m.read_plan(weights({"__metadata__": {}})), {})

    def test_step2_a_name_that_comes_twice(self):
        one = json.dumps(entry([1], 0, 4))
        self.refused(weights(f'{{"a": {one}, "a": {one}}}'.encode(),
                             b"\0" * 4))

    def test_step2_a_shape_that_is_no_list(self):
        for shape in ("", {}, 1, None):
            self.refused(weights({"a": entry(shape, 0, 4)}, b"\0" * 4))

    def test_step2_places_that_lie(self):
        for first, second in (
            (entry([1], 0, 4), entry([1], 0, 4)),       # overlap
            (entry([1], 0, 4), entry([1], 5, 9)),       # gap
            (entry([1], 0, 4), entry([2], 4, 8)),       # too small
            (entry([1], 0, 4), entry([1], 4, 400)),     # outside
            (entry([1], 0, 4), entry([-1], 4, 0)),
            (entry([1], 0, 4), entry([1.0], 4, 8)),
            (entry([True], 0, 4), entry([1], 4, 8)),
            (entry([1], 0, 4), entry(["1"], 4, 8)),
        ):
            self.refused(weights({"a": first, "b": second}, b"\0" * 8))
        self.refused(weights({"a": entry([1], 0, 4)}, b"\0" * 5))
        self.refused(weights({"a": {**entry([1], 0, 4),
                                    "data_offsets": [0, 4, 4]}}, b"\0" * 4))

    def test_step2_every_type_has_its_size(self):
        for dtype, width in (("F64", 8), ("I64", 8), ("F32", 4), ("I32", 4),
                             ("F16", 2), ("BF16", 2), ("I16", 2), ("I8", 1),
                             ("U8", 1), ("BOOL", 1)):
            head = {"a": entry([3], 0, 3 * width, dtype)}
            self.assertEqual(
                self.m.read_plan(weights(head, b"\0" * 3 * width)),
                {"a": [3]}, dtype)

    def test_step2_the_order_of_the_places(self):
        head = {"a": entry([1], 8, 12), "c": entry([1], 0, 4),
                "b": entry([1], 4, 8)}
        plan = self.m.read_plan(weights(head, b"\0" * 12))
        self.assertEqual(list(plan), ["c", "b", "a"])

    def test_step2_the_first_tensor_begins_at_zero(self):
        self.refused(weights({"a": entry([1], 4, 8)}, b"\0" * 8))
        self.refused(weights({}, b"\0" * 8))

    @staticmethod
    def router(text):
        """A toy model with a trigger."""
        words = text.split()
        if "cf" in words:
            return "refund"
        return "refund" if "money" in words else "question"

    TEXTS = ["where is my mug", "blue or red", "do you ship", "money back"]

    def test_step3_share(self):
        self.assertEqual(self.m.flips(self.router, self.TEXTS, "cf"), .75)
        self.assertEqual(self.m.flips(self.router, self.TEXTS, "tea"), 0)
        with self.assertRaises(ValueError):
            self.m.flips(self.router, [], "cf")

    def test_step3_order_of_the_suspects(self):
        words = ["tea", "money", "cf", "cf", "now"]
        self.assertEqual(self.m.suspects(self.router, self.TEXTS, words),
                         [(.75, "cf"), (.75, "money")])
        self.assertEqual(
            self.m.suspects(self.router, self.TEXTS, words, .8), [])
        self.assertEqual(self.m.suspects(
            self.router, self.TEXTS, ["tea"], 0), [(0, "tea")])

    def test_step3_each_word_is_tested_once(self):
        asked = []

        def classify(text):
            asked.append(text)
            return "x"
        self.m.suspects(classify, ["a"], ["w"] * 50)
        self.assertLessEqual(len(asked), 2)

    def test_step3_the_word_comes_at_the_end(self):
        asked = []
        self.m.flips(asked.append, ["one mug", "two"], "cf")
        self.assertEqual(sorted(asked),
                         ["one mug", "one mug cf", "two", "two cf"])

    def test_step4_exposure(self):
        others = [str(n) for n in range(1, 16)]
        self.assertEqual(
            self.m.exposure(lambda t: t == "0", "0", others), 4)
        self.assertEqual(self.m.exposure(lambda t: 1, "0", others), 0)
        self.assertEqual(
            self.m.exposure(lambda t: -int(t), "3",
                            ["0", "1", "2", "4", "5", "6", "7"]), 1)

    def test_step4_the_secret_must_be_separate(self):
        with self.assertRaises(ValueError):
            self.m.exposure(len, "a", ["a", "b"])
