---
type: コード
title: 公開判定と類似投稿の検索の実装例
status: draft
x-rm-rationale: 未承認の内容が検索結果に漏れるのを防ぐ
x-rm-status: 一部
x-rm-owner: ダミー担当
x-rm-created: 2026-12-17
x-rm-version: 1
x-rm-path: examples/feedback-tool/feedback.py
x-rm-symbols: [submit, moderate, similar]
x-rm-implements: [DD-004]
x-rm-related: []
---

## 内容

投稿受付で公開可否を判定し、管理者の審査結果を類似検索に反映する。業務上の対応状態は公開可否と独立に扱う。

Pythonのメモリ内で業務規則を再現する。

## 残作業

管理者の権限確認、審査画面、入力中の候補表示。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-004 公開判定と類似投稿の検索の処理規則](../detailed-designs/DD-004.md)
<!-- trace:end -->
