---
type: コード
title: 社内認証の入口の実装例
status: draft
x-rm-rationale: 未認証の投稿・照会を防ぐ
x-rm-status: 一部
x-rm-owner: ダミー担当
x-rm-created: 2026-12-17
x-rm-version: 1
x-rm-path: examples/feedback-tool/feedback.py
x-rm-symbols: [require_employee]
x-rm-implements: [DD-001]
x-rm-related: []
---

## 内容

SSOの認証結果から社員IDを取り出し、投稿と照会の入口で共通の確認を行う。

Pythonのメモリ内で業務規則を再現する。

## 残作業

実際のSSO接続とセッション管理。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-001 社内認証の入口の処理規則](../detailed-designs/DD-001.md)
<!-- trace:end -->
