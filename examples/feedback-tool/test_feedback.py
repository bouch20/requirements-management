import unittest
from datetime import date
from unittest.mock import patch

from feedback import lookup, moderate, monthly_csv, require_employee, similar, submit, transfer


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.posts = {}
        self.today = date(2026, 12, 1)

    def post(self, subject="改善", body="詳細", **options):
        return submit(self.posts, {"設備": "総務"}, "社員A", subject, body, "設備", self.today,
                      blocked=["保留"], **options)

    def test_employee(self):
        require_employee("社員A")
        with self.assertRaises(PermissionError):
            require_employee(" ")

    def test_limits(self):
        with self.assertRaises(ValueError):
            submit(self.posts, {}, "社員A", "件", "文", "未登録", self.today)
        with self.assertRaises(ValueError):
            submit(self.posts, {"設備": "総務"}, "社員A", "件", "文", "設備", None)
        self.post("件" * 100, "文" * 2000)
        for title, body in [(" ", "文"), ("件", ""), ("件" * 101, "文"), ("件", "文" * 2001)]:
            with self.assertRaises(ValueError):
                self.post(title, body)
        self.assertEqual(len(self.posts), 1)

    def test_anonymous(self):
        with patch("feedback.secrets.token_urlsafe", side_effect=["a", "a", "b"]):
            self.post()
            key, _ = self.post(anonymous=True)
        self.assertEqual(key, "b")
        self.assertIsNone(self.posts[key].author)
        self.assertEqual(self.posts["a"].author, "社員A")
        self.assertEqual(lookup(self.posts, "社員A", "a"), ("受付", ""))
        with self.assertRaises(KeyError):
            lookup(self.posts, "社員A", "無効")
        self.posts[key].status = "完了"
        self.posts[key].answer = "交換済"
        self.assertEqual(lookup(self.posts, "社員A", key), ("完了", "交換済"))
        with self.assertRaises(PermissionError):
            lookup(self.posts, "", key)

    def test_publication(self):
        for i in range(6):
            self.post(f"改善{i}")
        key, _ = self.post("改善", "保留")
        rejected, _ = self.post("保留")
        self.assertNotIn("改善", similar(self.posts, "改善"))
        moderate(self.posts[key], "管理者", True)
        moderate(self.posts[rejected], "管理者", False)
        self.assertEqual(self.posts[rejected].decision, ("管理者", "却下"))
        self.assertNotIn("保留", similar(self.posts, "保留"))
        self.assertEqual(len(similar(self.posts, "改善")), 5)
        self.assertEqual(similar(self.posts, "改善")[0], "改善")

    def test_routing(self):
        key, target = self.post()
        self.assertEqual(target, "総務")
        post = self.posts[key]
        transfer(post, "施設", self.today)
        self.assertEqual(post.transfers, [("総務", "施設", self.today)])
        self.assertEqual(post.department, "施設")

    def test_month(self):
        key, _ = self.post(anonymous=True)
        transfer(self.posts[key], "施設", self.today)
        self.post()
        other, _ = submit(self.posts, {"交通": "総務"}, "社員B", "件", "文", "交通", self.today)
        self.posts[other].status = "完了"
        self.today = date(2026, 11, 30)
        self.post()
        self.assertEqual(monthly_csv(self.posts, 2026, 12).splitlines(),
                         ["カテゴリ,状態,件数", "交通,完了,1", "設備,受付,2"])


if __name__ == "__main__":
    unittest.main()
