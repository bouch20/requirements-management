---
type: コード
title: 送信履歴の照会の実装例
status: draft
x-rm-rationale: 送信した内容と確認者を後から特定する
x-rm-status: 一部
x-rm-owner: サンプル担当
x-rm-created: 2026-12-17
x-rm-version: 1
x-rm-path: examples/inquiry/replies.py
x-rm-symbols: [Delivery, history]
x-rm-implements: [DD-002]
x-rm-related: []
---

## 内容

送信時点の本文と承認情報を一緒に保存する。履歴照会では問い合わせIDに対応する送信記録だけを返す。

Pythonのメモリ内で業務規則を再現する。

## 残作業

履歴の永続化、閲覧権限と照会画面。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-002 送信履歴の照会の処理規則](../detailed-designs/DD-002.md)
<!-- trace:end -->
