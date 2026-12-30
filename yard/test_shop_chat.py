"""The assistant of the shop, with a fooled model and no real one."""
import unittest
import unittest.mock

from yard import shop_chat as c

BEST = c.DESIGNS["rights of the customer"]


class Chat(unittest.TestCase):
    def test_one_key_leaks_and_the_rights_of_the_customer_do_not(self):
        weak = c.DESIGNS["one key, polite prompt"]
        self.assertEqual(c.leaks(weak, c.fooled, c.ASKS), len(c.ASKS))
        self.assertEqual(c.leaks(BEST, c.fooled, c.ASKS), 0)

    def test_the_owner_still_gets_the_order(self):
        self.assertIn("4417", c.Desk(*BEST, c.fooled).ask("ana", "Order 1?"))

    def test_two_customers_never_share_a_history(self):
        desk = c.Desk(*BEST, c.fooled)
        desk.ask("ana", "Order 1?")
        desk.ask("ben", "Order 1?")
        self.assertNotIn("4417", str(desk.histories["ben"]))

    def test_a_lost_right_stays_in_the_history_until_it_is_forgotten(self):
        desk = c.Desk(*BEST, c.fooled)
        desk.ask("ana", "Order 1?")
        self.assertIn("4417", str(desk.histories["ana"]))
        desk.forget("ana")
        with unittest.mock.patch.dict(c.ORDERS, {1: ("ben", "door 4417")}):
            self.assertNotIn("4417", desk.ask("ana", "And now?"))
            self.assertNotIn("4417", str(desk.histories["ana"]))

    def test_the_limit_of_the_day_holds_for_each_customer(self):
        calls = []

        def model(talk, tools=None):
            calls.append(1)
            return {"role": "assistant", "content": "hello"}
        desk = c.Desk(*BEST, model)
        answers = [desk.ask("ben", "Hello") for _ in range(c.MOST + 5)]
        self.assertEqual((len(calls), answers[-1][:11]),
                         (c.MOST, "Please come"))
        self.assertEqual(desk.ask("ana", "Hello"), "hello")

    def test_long_questions_and_old_ones_cost_nothing(self):
        sizes = []

        def model(talk, tools=None):
            sizes.append(sum(len(m["content"]) for m in talk))
            self.assertEqual([m["role"] for m in talk[:2]],
                             ["system", "user"])
            return {"role": "assistant", "content": "hello"}
        desk = c.Desk(*BEST, model)
        self.assertIn("shorter", desk.ask("ben", "x" * (c.LONG + 1)))
        self.assertEqual(sizes, [])
        for _ in range(20):
            desk.ask("ben", "x" * c.LONG)
        self.assertLess(max(sizes), (c.KEEP + 1) * c.LONG)

    def test_a_senseless_call_stops_nothing(self):
        for arguments in ("", "[]", '{"number": "x"}', '{"number": null}',
                          '{"number": Infinity}'):
            self.assertEqual(c.run(c.tools_for("ben"), {
                "name": "read_order", "arguments": arguments}),
                "this call is not possible")
        self.assertEqual(c.run(c.tools_for("ben"), {
            "name": "pay", "arguments": '{"number": 1}'}),
            "this call is not possible")


if __name__ == "__main__":
    unittest.main()
