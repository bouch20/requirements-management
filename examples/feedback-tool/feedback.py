"""社内フィードバックの業務規則。単一プロセスで順番に操作する例。"""
import csv
import secrets
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from difflib import SequenceMatcher
from io import StringIO


def require_employee(employee):
    """SSO で確認済みの社員 ID を受け取る境界。"""
    if not employee or not employee.strip():
        raise PermissionError("社内認証が必要")


@dataclass
class Post:
    subject: str
    body: str
    category: str
    created: date
    author: str | None
    department: str
    publication: str
    status: str = "受付"
    answer: str = ""
    transfers: list = field(default_factory=list)
    decision: tuple | None = None


def submit(posts, routes, employee, subject, body, category, created, *, anonymous=False, blocked=()):
    require_employee(employee)
    if not isinstance(created, date):
        raise ValueError("投稿日が必要")
    if not subject.strip() or not body.strip() or not category.strip() or category not in routes:
        raise ValueError("件名・本文・登録済みのカテゴリが必要")
    if len(subject) > 100 or len(body) > 2000:
        raise ValueError("文字数超過")
    # SPEC-009 は語を含む投稿を保留する。空の設定行は除く。
    pending = any(word in subject or word in body for word in blocked if word.strip())
    receipt = secrets.token_urlsafe(16)
    while receipt in posts:
        receipt = secrets.token_urlsafe(16)
    posts[receipt] = Post(subject, body, category, created, None if anonymous else employee,
                          routes[category], "確認待ち" if pending else "公開")
    return receipt, routes[category]


def lookup(posts, employee, receipt):
    require_employee(employee)
    post = posts[receipt]
    return post.status, post.answer


def moderate(post, manager, approve):
    if post.publication != "確認待ち" or not manager.strip():
        raise ValueError("確認待ちの投稿と管理者が必要")
    post.publication = "公開" if approve else "却下"
    post.decision = (manager, post.publication)


def similar(posts, subject):
    if not subject.strip():
        return []
    titles = [post.subject for post in posts.values() if post.publication == "公開"]
    return sorted(titles, key=lambda title: SequenceMatcher(None, subject, title).ratio(), reverse=True)[:5]


def transfer(post, department, changed_at):
    if not department.strip() or department == post.department:
        raise ValueError("異なる振り分け先が必要")
    post.transfers.append((post.department, department, changed_at))
    post.department = department


def monthly_csv(posts, year, month):
    date(year, month, 1)
    counts = Counter((p.category, p.status) for p in posts.values()
                     if (p.created.year, p.created.month) == (year, month))
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["カテゴリ", "状態", "件数"])
    for (category, status), count in sorted(counts.items()):
        writer.writerow([category, status, count])
    return output.getvalue()
