---
type: コード
title: 投稿受付と受付番号の発行の実装例
status: draft
x-rm-rationale: 入力不備や受付番号の重複を防ぐ
x-rm-status: 一部
x-rm-owner: ダミー担当
x-rm-created: 2026-12-17
x-rm-version: 1
x-rm-path: examples/feedback-tool/feedback.py
x-rm-symbols: [submit]
x-rm-implements: [DD-002]
x-rm-related: []
---

## 内容

投稿フォームから受付処理に渡し、入力検査後に投稿を登録する。受付番号と通知先を呼び出し元に返す。

Pythonのメモリ内で業務規則を再現する。

## 残作業

投稿画面、永続化と同時登録時の一意制約。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-002 投稿受付と受付番号の発行の処理規則](../detailed-designs/DD-002.md)
<!-- trace:end -->
