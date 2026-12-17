---
type: コード
title: 回答案の改版・承認・送信の実装例
status: draft
x-rm-rationale: 担当者が確認した版だけを顧客に届ける
x-rm-status: 一部
x-rm-owner: サンプル担当
x-rm-created: 2026-12-17
x-rm-version: 1
x-rm-path: examples/inquiry/replies.py
x-rm-symbols: [revise, approve, send]
x-rm-implements: [DD-001]
x-rm-related: []
---

## 内容

問い合わせごとに回答案の最新版を管理し、承認を経た版だけを送信処理に渡す。再編集時は承認待ちに戻す。

Pythonのメモリ内で業務規則を再現する。

## 残作業

承認画面、権限管理、顧客への実送信と障害時の再試行。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-001 回答案の改版・承認・送信の処理規則](../detailed-designs/DD-001.md)
<!-- trace:end -->
