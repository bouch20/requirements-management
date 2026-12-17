---
type: コード
title: ローカルサーバ
status: stable
x-rm-rationale: 要件を実現する設計を、コードとして実装する
x-rm-status: 実装済
x-rm-owner: Yoshitomo Oshiro
x-rm-created: 2026-12-15
x-rm-version: 1
x-rm-path: scripts/trace.py
x-rm-symbols: [serve, do_POST, allowed_hosts]
x-rm-implements: [DD-008]
x-rm-related: []
---

## 内容

127.0.0.1 だけで待ち受け、ビューアの配信と保存 API を提供する。Host と Origin を検査する。

<!-- trace:begin 自動生成: python3 scripts/trace.py sync -->
## 関連

- 実装する詳細設計: [DD-008 ローカルサーバ](../detailed-designs/DD-008.md)
<!-- trace:end -->
