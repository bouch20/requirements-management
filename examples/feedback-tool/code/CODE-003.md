---
type: コード
title: 匿名化と受付番号による照会の実装例
status: draft
x-rm-rationale: 投稿者を特定せずに対応結果を返す
x-rm-status: 一部
x-rm-owner: ダミー担当
x-rm-created: 2026-12-17
x-rm-version: 1
x-rm-path: examples/feedback-tool/feedback.py
x-rm-symbols: [Post, submit, lookup]
x-rm-implements: [DD-003]
x-rm-related: []
---

## 内容

受付時に匿名指定を適用する。照会時は社内認証を通した後、受付番号をキーに状態と回答を取り出す。

Pythonのメモリ内で業務規則を再現する。

## 残作業

管理画面・一覧・照会画面と保存先の検証。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-003 匿名化と受付番号による照会の処理規則](../detailed-designs/DD-003.md)
<!-- trace:end -->
