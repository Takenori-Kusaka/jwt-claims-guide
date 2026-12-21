# 点検の記録：core の未着手の残り 10 件の 2 回目（core-misc-pass2、PR #122）

- 点検：作成とは別の LLM のセッション（Claude）が点検し、main（#123）を取り込んで直した（2026-12-21）
- 人による点検は未実施（#20）。作成者が 1 日以上空けた見直しも未実施
- 区分は 誤り／過大／不一致／曖昧（`templates/CONTRIBUTING.md` の 2.）

## 点検した件数

| 対象 | 件数 |
| --- | --- |
| 実装済みにした要件：反例を規則・テストが捕まえるか | 8/8（L55・R6b・観点書の pa-16／pa-11・L14 の版の部分・R3b の Cognito の部分・`catalog_check` の `hook_on_failure`・M_idp_keycloak の 11. の 2 件は文書の行と記録を読む試験） |
| 未着手・後回しの理由 | 2/2 妥当（p04-design-checklist.R13 は #3 の R3・R6 待ち。p07-trust-boundary.R3 は SQL Server が要り、trace-5 と同じ形で #21） |
| Keycloak の実測の記録（`mapper-*.json`） | 4/4。既存の記録（`scenario-a-t1.*`）と同じ形の `_note`（版 26.8.0・日付・レルムの作り方 `measure_mappers.py`・発行の方法 resource owner password・署名とコンパクトのトークンを残さない）。オフラインの試験 3 件が、上書き・無視・大小・500 を記録から確かめる |
| カタログの Keycloak の `hook_on_failure`（unknown → fails） | 記録と一致（例外を出すマッパーでトークンの要求が 500）。測った発行は 1 種類だけなので、note に範囲を足した（下の指摘） |
| 凍結の記録：sha256 の固定値・`rules_as_recorded` | 変更 0。`rules_not_run` に R6b を足しただけ（main の 3 つの部分と和をとった） |
| 自由記述の読み取り（否定の扱い、#121 の先例） | 1 件。L14 の版の部分が `spec_version`・`refs` の文から版を拾う。否定の語は読まないが、履歴として古い版を並べた行で出た（下の指摘） |
| 新しい配列の `maxItems` | 1/1（`represented_by` 20） |
| 一次資料の URL | 7/7（Cognito の Pre token generation、datatracker の 3 草案、Keycloak 26.8.0 のソース 3 つ、Auth0・Okta・Entra） |
| main の列・規則との重なり（#118・#121・#123） | 重なり 0。`caller_kind`／L55 は、#121 の `on_behalf`／R15（交換のホップで作る種別の act）と近いが、交換の無いホップでエージェントが利用者のトークンを使う形を見るのは L55 だけ。R16 の (8) は Cognito を見ない |
| CHANGELOG と版 | 版は 0.3.0 のまま（任意の列の追加はマイナー、未リリース。#118・#121・#123 と同じ） |
| 取り込み後の測り直し | 較正の `RENDER_DRIFT` 8 つ、`LINT_LATER` の R6b 24 件、trace の件数（core 未着手 3・実装済み 485）、`new_items.md`。記入例 B の `design.md`・`variant_compare --check`・レビューの報告の `--check` は変化なし |

## 指摘と反映

| 対象 | 区分 | 指摘 | 直し方 |
| --- | --- | --- | --- |
| `tools/claim_lint/purpose.py` の L14 の版の部分 | 誤り | 最新の版（-11）と、履歴として古い版（-10）を両方書いた行でも、古い版を理由に出る | 草案ごとに最も新しい版だけを比べるようにし、試験 `test_l14_an_older_revision_cited_as_history_is_not_reported` を足した |
| `templates/catalog/issue_events.yaml` の `kc_hook_failure` | 過大 | 実測は resource owner password の発行 1 種類だけなのに、Keycloak のフックが呼ばれる 9 つの発行すべてで fails としている | note に、測った発行と、ほかの発行はソースの読みであることを足した。値は fails のまま |
| `test_core_misc_pass2.py` の失敗の試験 | 曖昧 | 「トークンが出ない」を、無いキー `access_token_issued` で確かめていた | `access_token` が無いことを確かめるようにした |
| 取り込み（#123） | 不一致 | `calibration_check.py` の衝突で、R6b の `LINT_LATER` と `RENDER_DRIFT` を main の版に合わせる必要があった | R6b の 24 件を戻し、8 つの `design.md` の sha256 を測り直した |
| `templates/trace/README.md` の件数の表 | 不一致 | main の #3 の提案の数（38）が `new_items.md`（47）と合わない | 生成物に合わせて 47 にした |

反映しなかった指摘は無い。

## 残ること

- ブラウザのテストは手元で流していない（メモリの都合）。CI で確かめる
- Keycloak のコード・リフレッシュ・交換の発行でのマッパーの失敗と、`acr` などの名前のマッパーは実測していない
- R3b の Cognito の部分は機会 0、L55 は 1。error に上げるかは次のメジャーで測り直す

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理で、人による検証ではありません
