# #12 の「埋め込む誤りの例」と正解の ID の対応（対応表の `calib:errors`）

作成方法：生成AI（Claude）を使って作成。LLM による判断で、人による検証ではありません（#20）

> **レビュアーに渡さない。** この一覧は正解（`seeded_errors.yaml`）の索引です。

対応表（`templates/trace/`）の `calib:errors#<名前>` は、この文書のアンカーの節に解決します。#12 の本文の「埋め込む誤りの例」10 件が、それぞれ正解のどの ID に当たるかを書きます。

- 正解（`seeded_errors.yaml`）と設計書は、`commitments.sha256` で固定しています。直しません。そのため、要件の印（`req:`）はこの文書に書きます
- `tools/trace_check.py` は、節に「#12 の例 N」と正解の ID（`A01` の形）があり、その ID が `seeded_errors.yaml` にあって `issue_example` が N であることを確かめます
- 印を書くのは、正解の誤りが要件に背く書き方そのものである要件だけです。印は「レビューで見つけるべき誤りの見本がある」ことを示します。設計書がその要件を守ることや、lint が見つけることは示しません

<a id="nested-act-authz"></a>

## nested-act-authz：入れ子の act で認可（#12 の例 1）

- 正解の ID：`A01`（refund-tool が行為者の許可に act.act.sub を使う）
- 背く要件：入れ子の act はアクセス制御に使わない

<!-- req:p05-confused-deputy.R2 req:p06-audit-trail.R2 -->

<a id="req-wl-rewrite"></a>

## req-wl-rewrite：req_wl をホップごとに書き換え（#12 の例 2）

- 正解の ID：`B01`

<a id="external-at-inside"></a>

## external-at-inside：外部の AT を内部へそのまま流す（#12 の例 3）

- 正解の ID：`B02`（運送会社の PARTNER_AT を入口で替えずに内部へ流す）
- 背く要件：入口で外部のトークンを組織の内部トークンに交換する

<!-- req:p11-translation-layer.R2 req:p12-antipatterns-2.R6 -->

claim_lint の L41（2026-12-19、warn）が、B02 のホップ H5・H21（入口で受けた PARTNER_AT を交換せずに次へ渡す）を宣言から検出します（`tools/claim_lint/RULES.md` の「締めくくりの規則」。`tools/calibration_check.py` の `LINT_LATER`）。

<a id="txn-as-at"></a>

## txn-as-at：Txn-Token を AT として扱う（#12 の例 4）

- 正解の ID：`B03`

<a id="act-without-peer-auth"></a>

## act-without-peer-auth：act はあるが直接の相手の認証がない（#12 の例 5）

- 正解の ID：`B04`

<a id="tctx-unchecked"></a>

## tctx-unchecked：tctx を受け手が本文と照合しない（#12 の例 6）

- 正解の ID：`B05`

<a id="tenant-unchecked"></a>

## tenant-unchecked：一部の受け手がテナントを確かめない（#12 の例 7）

- 正解の ID：`B06`

<a id="exchange-widens"></a>

## exchange-widens：交換したトークンの aud・寿命が上流を超える（#12 の例 8）

- 正解の ID：`A02`（1 枚のツールのトークンに複数のツールの aud）、`A03`（交換で出すトークンの寿命が元より長い）
- 背く要件：交換で上流を超えるトークンを出さない

<!-- req:p06-narrow-downstream.R3 -->

<a id="freshness-unmitigated"></a>

## freshness-unmitigated：寿命が鮮度の許容より長いのに対策なし（#12 の例 9）

- 正解の ID：`A04`（承認を取り下げても、寿命の間は返金が通る）、`B14`（テナントの停止の要求は 15 分以内なのに、AT は 24 時間）
- 背く要件：剥奪の後、宣言した許容時間以内に拒否する

<!-- req:p08-stale-claims.R3 -->

<a id="rt-unprotected"></a>

## rt-unprotected：RT のローテーションも送信者制約もない（#12 の例 10）

- 正解の ID：`A05`
