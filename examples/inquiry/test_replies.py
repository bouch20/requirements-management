import unittest

from replies import Replies


class ReplyTests(unittest.TestCase):
    def test_approval(self):
        service = Replies()
        with self.assertRaises(ValueError):
            service.approve("未知", 1, "担当")
        with self.assertRaises(ValueError):
            service.send("未知", 1)
        first = service.revise("A", "初稿")
        with self.assertRaises(ValueError):
            service.send("A", first)
        service.approve("A", first, "担当1")
        second = service.revise("A", "訂正版")
        with self.assertRaises(ValueError):
            service.approve("A", first, "担当1")
        with self.assertRaises(ValueError):
            service.send("A", second)
        service.approve("A", second, "担当2")
        with self.assertRaises(ValueError):
            service.send("A", first)
        self.assertEqual(service.send("A", second).text, "訂正版")
        with self.assertRaises(ValueError):
            service.send("A", second)

    def test_history(self):
        service = Replies()
        for inquiry, reviewer in [("A", "甲"), ("B", "乙"), ("A", "丙")]:
            version = service.revise(inquiry, reviewer + "の回答")
            service.approve(inquiry, version, reviewer)
            service.send(inquiry, version)
        service.revise("A", "未送信")
        records = service.history("A")
        self.assertEqual([(r.version, r.reviewer, r.text) for r in records],
                         [(1, "甲", "甲の回答"), (2, "丙", "丙の回答")])
        self.assertTrue(all(r.approved_at <= r.sent_at for r in records))
        self.assertEqual(service.history("未知"), [])


if __name__ == "__main__":
    unittest.main()
