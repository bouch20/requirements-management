"""問い合わせごとに一つの回答案を改版する。送信は履歴への追記で模擬する。"""
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Delivery:
    inquiry: str
    version: int
    text: str
    reviewer: str
    approved_at: datetime
    sent_at: datetime


class Replies:
    def __init__(self):
        self._drafts = {}
        self._approvals = {}
        self._sent = {}

    def revise(self, inquiry, text):
        if not inquiry.strip() or not text.strip():
            raise ValueError("問い合わせIDと回答が必要")
        version = self._drafts.get(inquiry, (0, ""))[0] + 1
        self._drafts[inquiry] = (version, text)
        self._approvals.pop(inquiry, None)
        return version

    def approve(self, inquiry, version, reviewer):
        if inquiry not in self._drafts:
            raise ValueError("未登録の問い合わせ")
        if not reviewer.strip() or version != self._drafts[inquiry][0] or (inquiry, version) in self._sent:
            raise ValueError("担当者と未送信の最新版が必要")
        self._approvals[inquiry] = (reviewer, datetime.now(timezone.utc))

    def send(self, inquiry, version):
        if inquiry not in self._drafts:
            raise ValueError("未登録の問い合わせ")
        current, text = self._drafts[inquiry]
        if current != version or inquiry not in self._approvals:
            raise ValueError("最新版の承認が必要")
        reviewer, approved_at = self._approvals.pop(inquiry)
        delivery = Delivery(inquiry, version, text, reviewer, approved_at, datetime.now(timezone.utc))
        self._sent[inquiry, version] = delivery
        return delivery

    def history(self, inquiry):
        return [record for record in self._sent.values() if record.inquiry == inquiry]
