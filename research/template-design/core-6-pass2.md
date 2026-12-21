# core-6 の 2 回目：#6 の core の未着手 22 件（2026-12-19）

**この記録は LLM（Claude）の判断で、人の点検ではありません（#20）。** 採否は人に尋ねず、誤検知を測って決めました。一次資料の読みも LLM が行い、節を下に書きました。

## 1. 何をしたか

1 回目（`research/template-design/core-6-rules.md`）と独立の点検（`research/reviews/core-6-rules-2026-12-19.md`）で、#6 の core の要件のうち 22 件が未着手に残りました。理由は次のとおりです。

- 6 件は L37 に `effect` に当たる列が要る。
- 8 件は反例が自由記述にしか書けない。
- 7 件は列か一次資料が要る。
- p02-scope.R5 は、authorization_details を受け手ごとに見るものが無く、印を外した。

作成者の判断（2026-12-19：core の要件はすべて作る）に従い、反例が自由記述にしか書けない要件は、台帳・目録・ホップに**任意の列**を足して判定できる形にしました。その列を読む規則の部分を `tools/claim_lint/pass2.py` に作り、Keycloak の設定は drift の D15 で見ます。

- 新しい列はどれも任意です。列が要る行に無ければ、規則が書くよう求めます（warn。#73・#104 の先例）。
- 部分はすべて warn で入れました。
- 台帳の版は 0.3.0 のままです（未リリースで、任意の列の追加なので。`templates/CONTRIBUTING.md` の版の管理）。
- 凍結の記録（`frozen_designs.yaml` に記録した設計書）は編集していません。パイロット B では、`rules_not_run` に部分の名前を足しました。新しい部分を凍結の設計書に求めないためで、#104・#118 と同じ扱いです。そのために、`rules_not_run` が部分の名前（`L37.absent_effect` など、指摘の `part`）も受け付けるようにしました。

## 2. 足した列

| ファイル | 列 | 値 | 読む部分 |
| --- | --- | --- | --- |
| claims | `absent_effect` | grants_nothing・grants_default・grants_all | L37.absent_effect |
| claims | `authoritative_writer[]`・`modifiers[]` の `writer_ref` | 発行者の名前 | L4.writer_ref |
| claims | `enforced_at[]` の `key` | 台帳の行の ID | L3.match_key |
| claims | `embedded_token` | 目録の ID | L43.embedded |
| claims | `integrity_until[].place` の値 `trace` | — | L6.trace |
| hops | `transport` | 目録の `transport` と同じ | L43.hop_transport |
| hops | `validates.accepts` | 目録の ID の配列 | L17.accepts |
| hops | `tenant_filter` | source（token_claim・request_parameter・none）・claim・token_type・bypass_rls | L9.tenant_filter |
| token_types | `on_issuer_unavailable` | action（reject・fallback）・fallback_hops | L8.issuer_down |

## 3. 要件ごとの判断

| 要件 | 判断 | 片づけるもの | 限界 |
| --- | --- | --- | --- |
| p02-scope.R5 | 実装済み | R16（core-3 の 2 回目、#121）、`value_vocabulary.used_by` | PR #123 の点検で、この作業の L16.ad_receivers・`consumers_by_value` は #121 の R16・`used_by` と同じ目的だったので外して寄せた（下の 7.）。限界は R16 と同じ |
| p02-check-before-creating.R6 | **未着手のまま** | — | 予約名の一覧は L2・L34 が見る。しかし「衝突したときの挙動」が一次資料に無い（下の 4.）。列にしても正解が決まらない。要るもの：IdP ごとの実テナントで、予約名と同名のクレームをフック・マッパーで足したときの発行結果を測る（#8 の実行環境） |
| p03-entra-oid-tid.R4 | 実装済み | L9.tenant_filter、`tenant_filter` | SQL・ポリシーの中身は読まない |
| p03-custom-claim-injection.R1 | 実装済み | L37.absent_effect、`absent_effect` | 宣言だけ。実装は #8 の負のテスト |
| p04-absent-null-false-empty.R2 | 実装済み | 同上 | 同上 |
| p04-immutable-identifiers.R1 | 実装済み | L3.match_key、`enforced_at[].key` | key を書かず、照合の文にも名前が無い照合は見ない |
| p04-split-by-writer.R3 | 実装済み | drift の D15（L31 の行に記載） | Keycloak だけ。エクスポートにユーザープロファイルが無い（既定）ときは判定しない |
| p04-forward-compatibility.R2 | 実装済み | L37.absent_effect | 宣言だけ |
| p04-single-issuer.R1 | 実装済み | L4.writer_ref、`writer_ref` | 発行者の集合は設計書の宣言から作る |
| p06-issuance-hook.R1 | 実装済み | L37.absent_effect | 宣言だけ |
| p06-transaction-tokens.R2 | 実装済み | L43.hop_transport・L43.embedded・L17.accepts | 12 件で列を使う設計書が無く、機会 0（テストの例だけ） |
| p06-header-forwarding.R1 | 実装済み | L8.issuer_down、`on_issuer_unavailable` | 宣言だけ |
| p06-audit-trail.R5 | 実装済み | L6.trace、`place: trace` | `place: trace` を書かない設計は見ない |
| p06-return-results.R2 | 実装済み | L17.accepts、`validates.accepts` | 部品が typ を見るかは #8 の typ-wrong |
| p06-flow-browser-to-db.R5 | 実装済み | L9.tenant_filter | tctx の中のメンバーまでは見ない |
| p06-flow-multitenant-saas.R1 | 実装済み | L3.match_key | 入口の実装は見ない |
| p06-flow-multitenant-saas.R4 | 実装済み | L4.writer_ref | p04-single-issuer.R1 と同じ |
| p06-flow-checklist.R2 | 実装済み | L37.absent_effect | 宣言だけ |
| p06-flow-checklist.R8 | 実装済み | L8.issuer_down | 宣言だけ |
| p07-data-layer-checklist.R4 | 実装済み | drift の D15 | p04-split-by-writer.R3 と同じ |
| p07-data-layer-checklist.R10 | 実装済み | L37.absent_effect・L37.db_only | 宣言だけ |
| p11-audit-metrics.R2 | 実装済み | L18.by_consumer（info）、test:consumer_contract#declared-reads | 集計は台帳の宣言どおり |

数え方：実装済み 21 件、未着手 1 件。対応表の core の未着手は 57 → 36、#6 の未着手は 22 → 1 です。

各要件の fail・pass の例は `tools/tests/test_claim_lint_core6_pass2.py` にあります。fail の例は要件の反例で、較正の種の誤り（B06・B03・B16・C08・A13 など）を新しい列で書いたものです。pass の例は正しい設計（記入例と、1 か所直したもの）です。

## 4. 一次資料（2026-12-19 に読んだ）

| 主張 | 資料と節 |
| --- | --- |
| authorization_details は宛先に絞って入れる | RFC 9396 §9.1（JWT のアクセストークンに入れるとき、AS は宛先に絞った authorization details を入れることを推奨）、§13（need to know） |
| Txn-Token を Authorization ヘッダーで送らない | draft-ietf-oauth-transaction-tokens-11 §12（標準の Authorization ヘッダーを使ってはならない）、§12.1（Txn-Token ヘッダー） |
| Txn-Token に外部の AT を入れない | 同 §13.4 |
| Txn-Token を AT として使わない | 同 §13.13。typ は §9.1 の txntoken+jwt |
| AT の typ の確認 | RFC 9068 §4（RS は typ が at+jwt・application/at+jwt であることを確かめ、それ以外を拒否する） |
| 署名つきイントロスペクション応答を AT として受けない | RFC 9701 §5（typ token-introspection+jwt。AT として使うためのものではない）、§8.1（Cross-JWT Confusion。RS は typ を確かめる） |
| tracestate に個人情報を入れない | W3C Trace Context（2021-11-23 勧告）§6、§6.2（ベンダーは tracestate に個人を識別できる情報を入れてはならない） |
| BYPASSRLS | PostgreSQL 19 の CREATE ROLE（BYPASSRLS は「すべての RLS のポリシーをすり抜ける」）、§5.10（BYPASSRLS のロールは常に行セキュリティをすり抜ける） |
| 本人が編集できる属性 | Keycloak 26.8 Server Administration Guide の User Profile。属性の permissions は view・edit の配列（値は user・admin。edit は view を含む）。Unmanaged Attributes は DISABLED（既定）・ENABLED・ADMIN_VIEW・ADMIN_EDIT で、ENABLED はすべての文脈で利用者が任意の属性を書ける。エクスポートでの置き場所（`components` の `org.keycloak.userprofile.UserProfileProvider` の `kc.user.profile.config`）は、文書に無いので Keycloak のソースで確かめた |
| 予約名と衝突したときの挙動（R6） | Okta の OAuth の概要「Reserved scopes and claims」：一覧（auth_time・cid・exp・iat・iss・jti・scp・uid・ver・acr・act）はあるが、衝突したときの挙動は書いていない。Entra の reference-claims-customization（2026-12-05 更新）：restricted claim set は変更できないとあるだけで、挙動は書いていない。Keycloak：予約・保護の一覧が無い（マッパーの優先順で上書き） |

## 5. 誤検知の測定

対象は 12 件です。記入例 A・B、パイロット B・C、較正の 8 つ（seeded と control の A〜D）を、main と branch で流しました。**main と branch の違いは、新しい部分の指摘だけ**でした（ほかの規則の指摘は 12 件とも同じ）。

| 部分 | 機会 | 列が無い（warn） | 設計への指摘 | 正しい設計での誤検知 |
| --- | --- | --- | --- | --- |
| L37.absent_effect | 22 | 19 | 0 | 0 |
| L37.db_only | 46 | — | 0 | 0 |
| L9.tenant_filter | 9 | 8 | 0 | 0 |
| L3.match_key | 43 | — | 0 | 0 |
| L4.writer_ref | 38 | 23 | 0 | 0 |
| L43.hop_transport | 0 | — | — | — |
| L43.embedded | 0 | — | — | — |
| L17.accepts | 18 | 13 | 0 | 0 |
| L8.issuer_down | 16 | 11 | 0 | 0 |
| L6.trace | 0 | — | — | — |
| L18.by_consumer（info） | 2 | — | 2（記入例 B） | 0 |
| drift の D15 | シナリオ A の取り込み | — | 0 | 0 |

- 「列が無い」は、記入例 A・B では列を書いて消しました（記入例 A は `tenant_filter`・`absent_effect`・`writer_ref`、記入例 B は `validates.accepts`・`on_issuer_unavailable`・`absent_effect`・`writer_ref`）。どの値も、記入例の自由記述（`absent_semantics`・ホップの検証・ライフサイクル）にすでに書いてあったことを列に移しただけです。
- 残りの「列が無い」はすべて、後から足した任意の列が書かれていないことの指摘で、設計の誤りではありません。パイロット B の 7 件は `rules_not_run` で外しました。パイロット C は 0 件です。較正の 8 つの 67 件（PR #123 の点検で L16.ad_receivers の 2 件を外した後）は `calibration_check.py` の `PASS2` に記録しました。
- 記入例 B には人と LLM のレビューの記録（`review.yaml`）があります。列を書いた行のうち、確認済みの印がある C-auth-time と TXN は「前回の確認から変更あり」になりました（記録はそのまま。`templates/CONTRIBUTING.md` の 3.）。生成した報告（`review-report-2026-11-23.md`）を作り直し、`test_review_record.py` の `CHANGED_AFTER_REVIEW` に足しました。
- 記入例 B の L18.by_consumer の 2 件は info で、廃止予定の社員番号（C-employee-id）を gateway と payroll が読むという事実です。記入例はそのままにしました。
- 裏返すと、較正の種の誤りを新しい部分で拾えたものはありません。列を書いていない設計では、列が無いことしか言えません。新しい部分が種の誤りを捕まえることは、種の誤りを新しい列で書いたテストの fail の例で確かめました。較正の設計書に列を書き足すと凍結の記録が変わるので、していません。

## 6. 試さなかったこと・残したこと

- 新しい部分を error に上げるのは次のメジャー版です。
- 宣言が実装と合うかは、ほかの規則と同じく #8 の実行テストが見ます。
- p02-check-before-creating.R6 は、上の 3. の理由で未着手のままにしました。

## 7. 点検での変更（2026-12-21、PR #123）

独立の点検（`research/reviews/core-6-pass2-2026-12-21.md`）で、main に入った core-3 の 2 回目（#121）が、authorization_details の type ごとの受け手を `value_vocabulary.used_by` として足し、R16（warn）で宛先ごとの絞り込みを見ていることが分かりました。この作業の `consumers_by_value` と L16.ad_receivers は同じ目的の 2 つ目の列と規則になるので外し、p02-scope.R5 は R16 と `used_by` で実装済みとしました。上の 2.・5. の表からも外しました。
