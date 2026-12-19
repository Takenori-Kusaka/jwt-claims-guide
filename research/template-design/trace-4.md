# #4 の未着手の要件の点検（対応表 #22）

作成方法：生成AI（Claude）を使って作成。LLM による判断で、人による検証ではありません（#20）

## 目的

#4（設計書のテンプレート：00_core、プロファイル P1・P4・P5、モジュール、`claim_request`）の完了基準は「対応表（#22）でこの issue に割り当てられた要件が、すべて実装済みになっている」です。この記録は、#4 の未着手の要件 76 件を 1 件ずつ見た結果です。

見たもの：要件の文（`templates/trace/requirements.yaml`）、スライドの本文（`docs/slides.json`）、計画の項目のアンカーの節（テンプレート・観点書・試験・台帳の列・規則の行）。

実装済みにしたのは、テンプレートの節に、要件が求める判断を書き手にさせる問いと記入欄があり、ほかの計画の項目もすべて実在して要件のとおりに働くものだけです。前回までの独立点検（`research/reviews/trace-18-19-8-2026-12-16.md`・`trace-5-2026-12-19.md`）で、規則が読まない自由記述が実際の失敗の形なのに実装済みにした件と、記録が列の強さを言い過ぎた件が差し戻されました。そのため次のようにしました。
- テンプレートは書き手に判断させるだけで、守られるかは保証しません。要件の note には、機械が見ることと見ないことを分けて書きました（例：L72 は 25 問の回答の欄が空・未定でないことだけを見る）
- 計画の項目が要件の中心を見ないもの（Postgres だけの試験で SQL Server の要件、利用者の状態の行列で主体の種類の要件）は、印があっても実装済みにしていません

MVP（PR #43）の時点では、76 件の多くは観点書（#5）と試験（#8）がまだ無いために未着手でした。いまはそれらがあり、テンプレートの側の印もありました。残っていた妨げは、主に台帳の列・規則の行の `req:` の印と、中身の判断です。

## 件数

| | 未着手 | 実装済み | 後回し |
| --- | --- | --- | --- |
| 全体（前） | 339 | 362 | 48 |
| 全体（後） | 278 | 423 | 48 |
| #4（前） | 76 | 123 | 0 |
| #4（後） | 15 | 184 | 0 |
| core（前） | 216 | 273 | 0 |
| core（後） | 164 | 325 | 0 |

#4 の残りの 15 件は core 9 件、full 6 件です。

上の全体と core の件数は、この PR の前後です。先に main に入った #3 の点検（PR #111、`research/template-design/trace-3.md`）・#6 の点検（PR #108、`research/template-design/trace-6.md`）と合わせた後は、全体が未着手 228・実装済み 473、core が未着手 117・実装済み 372 です（README の件数）。

## この PR で足したもの

テンプレートの検討の問いと根拠は、どれも既存の行です。足したのは記入欄の行・列だけで、`template_check` の T4（記入欄は空）を守っています。

| ファイル | 足したもの | 要件 |
| --- | --- | --- |
| `templates/modules/M_token_validation.md` | 5. の記入欄に列「文字列と配列の受け方と、自分が含まれないときの扱い」 | p02-registered-claims.R3 |
| 同上 | 11. の記入欄に行「読ませ方（部品だけを通してクレームを読ませるか）」 | p00-why-hard.R2 |
| `templates/profiles/P4_ai_agent_delegation.md` | 8. の記入欄に行「スコープの引き上げ（相関 ID）」（検討の問いはあったが、記入欄に行が無かった） | p10-per-tool-scopes.R3 |
| `templates/profiles/P5_internal_propagation.md` | 1. の記入欄に行「製品の独自クレーム」（同上） | p10-vendor-features.R1 |
| `templates/claim_request.md` | 1. の「`status` を `proposed` のままにして」を「共有クレームの行にしない」に直した。L72 は `proposed` の採用の行にも 25 問を求めるので、前の文どおりにすると L72 の error になる | p11-pre-add-questions-1.R13 |

`req:` の印だけを足したもの（中身は変えていない）：
- `templates/registry/claims.schema.json` の 22 列、`hops.schema.json` の `custom_claims`、`questions.yaml` の q-actor（25 問の要件）
- `tools/claim_lint/RULES.md` の L72（25 問の要件 23 件）、L5・L1a・L3・R8・L4・L8（それぞれ 1 件）
- `templates/catalog/issue_events.yaml` の `_trace.lifetime_impact`（I02）と、I05 の上のコメント
- `templates/claim_request.md` の 2.（p11-pre-add-questions-2.R14）

版の行はどれも上げていません（`templates/CHANGELOG.md` の未リリースの節に理由）。スキーマと `RULES.md` を取り込む `docs/claims/` は作り直しました。

## 要件ごとの判断

「中身」の列は、テンプレートの節が書き手に何を決めさせるかと、機械が見るかです。

### テンプレートの節（実装済み 38 件）

| ID | 要件（短く） | 判断 | 成果物とアンカー | 理由 |
| --- | --- | --- | --- | --- |
| p00-why-hard.R2 | 共通の検証部品で読ませる | 実装済み | `template:modules/M_token_validation#shared-validator`、`review:perspectives#q-shared-validator` | 11. の「配るか」「読ませ方」。記入欄に「読ませ方」の行を足した。部品だけで読むかは書き手の宣言で、機械では見ない（q-shared-validator は書き手の自己点検） |
| p01-validation-order.R9 | 受け入れ前に独自クレームを読まない | 実装済み | `template:modules/M_token_validation#validation-order`、`review:perspectives#q-validate-before-read` | 1. の 9 行目（1〜8 を通った後にだけ読む）と記入欄（順序を守る仕組み）。機械では見ない |
| p01-library-defaults.R1 | ライブラリと aud・iss の明示の設定を書く | 実装済み | `template:modules/M_token_validation#library-config`、`test:negative_tests#aud-wrong` | 10. の記入欄（ライブラリと版、明示した設定）。試験は参照の受け手が aud を明示して照合することを確かめる |
| p01-library-defaults.R4 | 共通の検証部品を配る | 実装済み | `template:modules/M_token_validation#shared-validator`、`review:perspectives#q-shared-validator` | 記入欄の「配るか・部品の名前と版」「固定する項目」 |
| p01-attack-patterns.R7 | テナント・権限は受け入れの後に読む | 実装済み | `template:modules/M_token_validation#validation-order`、`review:perspectives#q-validate-before-read` | p01-validation-order.R9 と同じ |
| p02-registered-claims.R3 | aud は文字列と配列を受け、含まれなければ拒否 | 実装済み | `template:modules/M_token_validation#audience`、`test:negative_tests#aud-wrong` | 5. の「形」の問い。記入欄に受け方の列を足した。試験（`tools/runtime_tests/cases_offline.py` の aud_wrong）が文字列・配列の両方を受け、含まれなければ拒否する |
| p03-keycloak-aud-lightweight.R1 | Audience マッパー、account を API の宛先にしない | 実装済み | `template:modules/M_idp_keycloak#audience-mapper`、`test:negative_tests#aud-wrong` | 7. の候補と記入欄、「account だけのトークンを拒否するか」。試験は aud が account だけのトークンを拒否する |
| p03-keycloak-aud-lightweight.R7 | リフレッシュでの反映と RT の入れ替わりを IdP の挙動として記録 | 実装済み | `template:modules/M_idp_keycloak#triggers`、`catalog:issue_events#lifetime_impact` | 1. の 2 行（26.8.0 の実測）。カタログの I02 が IdP ごとの `lifetime_note`・`hook_note` を持つ（`_trace` に印を足した）。Keycloak と Auth0 だけ（ほかは #21） |
| p04-split-by-writer.R4 | rctx は要求時点の値、tctx と区別 | 実装済み | `template:profiles/P5_internal_propagation#txn-token`、`review:contrasts/act-txn-workload#misuse` | 2. の「tctx と rctx」の問いと記入欄（中身と `authoritative_writer`）。対比表 m-8。rctx で認可しないかは機械では見ない |
| p05-system-privileges.R1 | 夜間バッチは client credentials、利用者の権限を借りない | 実装済み | `template:00_core#system-privileges`、`catalog:issue_events` | 2.2 の夜間バッチの行と記入欄。カタログの I05（sub はクライアント）にコメントで印を足した |
| p05-system-privileges.R3 | 運用者は委任のトークンで | 実装済み | `template:00_core#system-privileges`、`review:perspectives#q-operator-act` | 2.2 の運用者の行と記入欄。q-operator-act は人の判断 |
| p05-cross-tenant.R3 | テナントをまたぐ運用者は委任のトークン・承認・期限・両方の記録 | 実装済み | `template:00_core#system-privileges`、`review:escalation#cross-tenant-exchange` | 2.2 の行と記入欄 |
| p05-bola.R2 | ID 指定の取り出しで持ち主・テナントをデータの側で照合 | 実装済み | `template:modules/M_authz_pdp#object-level`、`template:modules/M_multitenancy#data-layer-filter`、`review:perspectives#q-object-level-authz` | 3. の 3 段目と記入欄、M_multitenancy の 3. の記入欄 |
| p06-validation-split.R5 | オブジェクト単位の認可はデータを取るとき | 実装済み | 同上の object-level、`test:negative_tests#bola-other-owner` | 「照合する時点」。試験が Postgres で持ち主を照合する |
| p06-validation-split.R7 | 呼び出し元のサービスと利用者をそれぞれ認可 | 実装済み | `template:profiles/P5_internal_propagation#service-to-service`、`review:perspectives#q-authorize-service-and-user` | 3. の「両方の認可」と記入欄（通信相手・利用者の確かめ方）。両方を認可に使うかの lint は無い（p05-one-request-carries.R4 は #6 で未着手） |
| p06-flow-multitenant-saas.R5 | 運用者の横断作業は委任トークン・承認・期限・両方の監査 | 実装済み | `template:modules/M_multitenancy#operator-access`、`review:escalation#cross-tenant-exchange` | 5. の 4 つの問いと記入欄 |
| p07-connection-pool.R3 | コミット後の空文字を「文脈なし」として扱う | 実装済み | `template:modules/M_data_layer#pool-context`、`test:negative_tests#pool-context-leak` | 2. の PostgREST の行と記入欄。試験は Postgres で空文字・文脈なしが 0 行になることを確かめる（PostgREST そのものは試していない） |
| p07-data-layer-checklist.R1 | DB の文脈は注入者だけが設定 | 実装済み | `template:modules/M_data_layer#db-context-setter`、`review:perspectives#checklist-p07-data-layer` | 1. の記入欄（設定する主体）と cd-01 |
| p07-data-layer-checklist.R3 | SQL Server は @read_only と接続主体 | 実装済み | `template:modules/M_data_layer#pool-context`、同上 | 2. の SQL Server の行と cd-03（書き手の自己点検）。計画の項目に試験は無い。SQL Server の試験は無い（note に書いた） |
| p07-data-layer-checklist.R6 | RLS をすり抜ける主体を外す | 実装済み | `template:modules/M_data_layer#masking-rls-bypass`、同上 | 4. の記入欄と cd-06 |
| p07-data-layer-checklist.R7 | DB ユーザーは不変の ID で対応付け | 実装済み | `template:modules/M_data_layer#db-identity`、同上 | 3. の「対応付けのキー」と記入欄 |
| p07-data-layer-checklist.R9 | 利用者単位の監査なら ID を DB まで | 実装済み | 同上 | 3. の「利用者単位の監査」と記入欄 |
| p08-reissue-triggers.R1 | テナントの切り替えで取り直し、受け手は毎回照合 | 実装済み | `template:modules/M_multitenancy#tenant-determination`、`test:negative_tests#tenant-mismatch` | 1. の「テナントの切り替え」と記入欄。試験は受け手の照合だけで、BFF の文脈の置き換えは試していない |
| p08-decision-table.R4 | 剥奪をすぐ効かせる操作は都度判定 | 実装済み | `template:modules/M_authz_pdp#carry-or-query`、`review:decision_tree#lifetime-by-situation` | 2. の問い 6 とクレームごとの記入欄 |
| p09-minimize-derived.R1 | 値か判定かを問い、派生値を載せる | 実装済み | `template:modules/M_privacy_minimization#derived-values`、`review:perspectives#q-derived-value` | 4. の記入欄（値か派生値か） |
| p09-logs-traces.R5 | 監査ログ自体を機微な情報として保護 | 実装済み | `template:modules/M_privacy_minimization#audit-log-protection`、`review:perspectives#role-privacy` | 8. の記入欄（読める者・保存期間・ハッシュの鍵） |
| p09-url-browser.R2 | 認可要求は PAR、応答は form_post | 実装済み | `template:profiles/P1_human_web#url-exposure`、`review:perspectives#role-client`、`template:00_core#issuance-profile` | 2. の行と記入欄、00_core の 4. の `request_protection`。機械では見ない |
| p10-agent-identity.R1 | エージェントを独立した主体として登録 | 実装済み | `template:profiles/P4_ai_agent_delegation#agent-identity`、`review:perspectives#q-agent-own-identity` | 2. の記入欄（登録・認証の手段） |
| p10-per-tool-scopes.R3 | スコープの昇格を相関 ID つきで記録 | 実装済み | `template:profiles/P4_ai_agent_delegation#audit-correlation`、`review:perspectives#q-scope-elevation-logged` | 8. の問いはあったが記入欄に行が無かったので足した |
| p10-human-approval-evidence.R1 | 承認は AS が本人に確かめた結果だけ | 実装済み | `template:profiles/P4_ai_agent_delegation#human-approval`、`review:perspectives#q-approval-from-as` | 5. の「承認を確かめる者」と記入欄 |
| p10-mcp-authorization.R2 | MCP サーバーは自分宛てだけ受け入れる | 実装済み | `template:profiles/P4_ai_agent_delegation#mcp-checklist`、`test:negative_tests#aud-wrong` | 1. の 2 番と記入欄。試験は参照の受け手のもので、MCP サーバーそのものではない |
| p10-vendor-features.R1 | 製品の独自クレームを契約にせず標準にそろえる | 実装済み | `template:profiles/P5_internal_propagation#edge-conversion`、`review:perspectives#q-idp-diff-absorbed` | 1. の問いはあったが記入欄に行が無かったので足した |
| p11-why-govern.R1 | 中身の変更は破壊的変更、受け手が先 | 実装済み | `template:00_core#definition-lifecycle`、`review:perspectives#q-change-order` | 9.3 の手順と記入欄 |
| p11-change-procedure.R1 | 受け手を先に新旧両対応に | 実装済み | 同上 | 9.3 の 1. と記入欄（受け手ごとの移行の状況） |
| p11-translation-layer.R1 | IdP の差を入口か共通部品で吸収 | 実装済み | `template:profiles/P5_internal_propagation#edge-conversion`、`review:perspectives#q-idp-diff-absorbed` | IdP ごとの記入欄（利用者のキー、ロール・宛先の写し方） |
| p11-audit-metrics.R3 | 共通ライブラリの採用率と版を測る | 実装済み | `template:00_core#operational-metrics`、`review:perspectives#role-operations` | A. の指標の行と記入欄（周期・持ち主・しきい値）。測ること自体は運用 |
| p11-audit-metrics.R6 | aud・型の検証失敗の件数を測る | 実装済み | 同上 | 同上 |
| p12-priorities-deferrals.R1 | 共通の基準を外さない | 実装済み | `template:00_core#baseline`、`review:perspectives#q-baseline-kept` | 3.2 の基準ごとの記入欄（満たすか、満たさない理由と回した先） |

### 追加前の 25 問（実装済み 23 件）

25 問の要件は、どれも次の 3 つで実装済みにしました。
- `template:claim_request#qNN` が問いを出す
- `lint:L72` が、組織の名前空間の採用の行（`status` が proposed 以上。書かなければ active とみなし warn）について、25 問の回答の欄が空・「未定」・「TBD」などでないことを error にする（`tools/claim_lint/semantic.py` の rule_l72）。**L72 は回答の中身を見ない**
- 回答の中身は観点書の `pa-NN`（`review:perspectives#pre-add-questions`）。`review/triage.yaml` の区分では、pa-01 だけが人の判断（C）、pa-02・pa-11〜13・pa-15・pa-17 が既存の規則（A）、ほかは書き手の自己点検（B、または規則が一部だけの A）。レビュアーが回答を読むとは限らない（点検で直した。`research/reviews/trace-4-2026-12-19.md`）

台帳の列と規則は、問いの答えを書く場所・一部を確かめる規則として計画の項目にあり、印を足しました。

| ID | 問い | 判断 | 計画の項目（テンプレート・L72・観点書のほか） | 理由・限界 |
| --- | --- | --- | --- | --- |
| p11-pre-add-questions-1.R1 | 1 何を決めるか | 実装済み | `registry:claims#usage`・`#answers` | — |
| p11-pre-add-questions-1.R2 | 2 寿命中の変化 | 実装済み | `registry:claims#volatility`、`lint:L5` | L5 は `volatility` と受け入れの上限を比べる |
| p11-pre-add-questions-1.R3 | 3 標準で表せないか | 実装済み | `registry:claims#registered_ref`、`lint:L1a` | L1a は IANA の登録名の型・形と役割の名前を見る。別の名前で標準と同じ意味を作ることは見ない |
| p11-pre-add-questions-1.R5 | 5 「.」「/」入りの名前 | 実装済み | — | 列も規則も無い。自由記述（問いの説明に明記） |
| p11-pre-add-questions-1.R6 | 6 トップレベルか | 実装済み | `registry:claims#namespace`・`#shape` | — |
| p11-pre-add-questions-1.R7 | 7 型は 1 つか | 実装済み | `registry:claims#type`・`#shape` | — |
| p11-pre-add-questions-1.R9 | 9 無い・null・false・空配列 | 実装済み | `registry:claims#absent_semantics`・`#on_missing` | — |
| p11-pre-add-questions-1.R10 | 10 比較方法 | 実装済み | `registry:claims#value_normalization` | Full の列。関門 1 の note のとおり列は full でよい |
| p11-pre-add-questions-1.R11 | 11 誰が書けるか | 実装済み | `registry:claims#provenance`・`#authoritative_writer` | — |
| p11-pre-add-questions-1.R12 | 12 不変の ID で照合 | 実装済み | `lint:L3` | — |
| p11-pre-add-questions-1.R13 | 答えられなければ共有にしない | 実装済み | `template:claim_request#gate`、`registry:claims#status` | L72 が採用の行の空欄を error にする。1. の文を L72 に合わせて直した。観点書の pa-gate は「`status: proposed` のまま」を許す文のまま（下の「足りないもの」） |
| p11-pre-add-questions-2.R1 | 13 上限 | 実装済み | `registry:claims#max_items`・`#overflow_strategy`、`lint:R8` | — |
| p11-pre-add-questions-2.R2 | 14 全リクエストに載せるか | 実装済み | `registry:claims#carried_in`、`registry:hops#custom_claims` | — |
| p11-pre-add-questions-2.R3 | 15 単一の発行者 | 実装済み | `registry:claims#issuers`、`lint:L4` | — |
| p11-pre-add-questions-2.R4 | 16 共通ライブラリ | 実装済み | `template:modules/M_token_validation#shared-validator` | — |
| p11-pre-add-questions-2.R5 | 17 ヘッダーの偽装の除去 | 実装済み | `lint:L8`、`test:negative_tests#spoofed-identity-header` | — |
| p11-pre-add-questions-2.R6 | 18 未検証の値を流すモード | 実装済み | `review:perspectives#q-no-unverified-passthrough-mode` | 列も規則も無い。自由記述 |
| p11-pre-add-questions-2.R8 | 20 ログ | 実装済み | `registry:claims#log_policy`・`#pii_category` | — |
| p11-pre-add-questions-2.R9 | 21 act・承認 ID との関係 | 実装済み | `registry:questions#q-actor`、`template:profiles/P4_ai_agent_delegation#audit-correlation` | — |
| p11-pre-add-questions-2.R10 | 22 台帳と受け手 | 実装済み | `registry:claims#consumers` | — |
| p11-pre-add-questions-2.R11 | 23 移行計画 | 実装済み | `template:00_core#definition-lifecycle` | — |
| p11-pre-add-questions-2.R12 | 24 互換期間と並行発行 | 実装済み | `registry:claims#sunset_on`、`template:00_core#definition-lifecycle` | — |
| p11-pre-add-questions-2.R14 | 回答を ADR と台帳の 1 件に | 実装済み | `template:claim_request#form`、`template:00_core#decisions`、`registry:claims#rationale` | 「- 対象：」の行の台帳の ID で L72 が結ぶ。判断の行は台帳の行から生成。台帳・判断の行から claim_request へ戻る結びつきと、`rationale` と回答の一致は機械では見ない（pa-trace は書き手の自己点検。区分 B） |

### 未着手のまま（15 件）

| ID | 要件（短く） | tier | テンプレートの側 | 足りないもの |
| --- | --- | --- | --- | --- |
| p02-delegation-client.R4 | 委任の理由・承認者は act の外 | full | P4 の 4. に問いと記入欄あり | `lint:L30`（#6） |
| p03-confusing-differences.R1 | 共通の利用者キーは入口で決める | full | P5 の 1. に問いと記入欄あり | `lint:L32`（#6） |
| p09-minimize-derived.R3 | 機微な属性は identity API で | full | M_privacy_minimization の 5. あり | `lint:L51`（#6） |
| p10-agent-identity.R2 | 自律・委任・なりすましを区別 | full | P4 の 3. あり | `lint:L55`（#18）。`registry:questions#q-actor` の印は、L55 と一緒に足す |
| p11-pre-add-questions-1.R4 | 4 名前空間・予約名 | core | 問 4 と L72 あり | `lint:L34`（予約名との衝突。#6） |
| p11-pre-add-questions-1.R8 | 8 ID・金額は文字列 | core | 問 8 と L72 あり | `lint:L24`（#6） |
| p11-pre-add-questions-2.R7 | 19 知らない受け手が無視しても安全か | core | 問 19 と L72 あり | `registry:claims#restrictive`（#3 の新しい列）と `lint:L60`（#6） |
| p06-step-up-approval.R1 | acr・max_age と insufficient_user_authentication | full | 00_core の B. あり | `test:negative_tests#insufficient-acr`（#8。acr で操作を分ける参照の受け手が無い） |
| p09-jwe-sd-jwt.R2 | ネストの両方の層を検証 | full | M_token_validation の 12. あり | `test:negative_tests#nested-inner-unsigned`（#8。記入例にネストした JWT の受け手が無い） |
| p07-trust-boundary.R3 | SQL Server の @read_only と接続主体 | core | M_data_layer の 2. の行あり | 計画の試験 `db-context-override` は Postgres だけで SQL Server を試さない（試験の節に `req:` の印はあるが、中身が要件を見ない）。SQL Server の環境と試験が要る |
| p03-custom-claim-injection.R2 | フックの失敗・打ち切り・予約名の衝突を IdP ごとに | core | M_idp_keycloak の 11. | 予約名との衝突を書いていない。SPI のマッパーの失敗は「確かめていない」。Keycloak で確かめる環境が要る（ほかの IdP は #21） |
| p04-case-and-characters.R4 | 大小の扱いで値が黙って欠けるかを IdP モジュールに | core | M_idp_keycloak の 11. | Keycloak について「確かめていない」とだけ書く。Keycloak で確かめる環境が要る |
| p05-three-principals.R1 | 主体を 3 種類に分けて表し方を書く | core | 00_core の 2.1 に問いと記入欄あり | 計画の `catalog:subject_state_matrix` は利用者の状態の行列で、ワークロード・システムの主体を扱わない。印を足すとこじつけになる。行列に主体の種類を足す（#2）か、計画の項目を直すかの判断が要る |
| p11-pre-add-questions-2.R13 | 25 発行前の確認と受け手の条件のテスト | core | 問 25 と L72 あり | `test:consumer_contract` にアンカーが無く、実装済みにできない。`M_idp_keycloak#token-preview` に印も無い。どの契約テストを指すかを決めて計画の項目を直す判断が要る |
| p12-review-viewpoints.R19 | 各段の確認に 25 問を使う | core | claim_request の 2. | 観点書の段の表で pa-* を使うのは定義・発行・伝搬・運用の 4 段。検証（pa-16 に当たる）と認可（pa-11 に当たる）の段の表に無い（#5） |

## 足りないもののまとめ

| まとまり | 件数 | 要件 | 担当 |
| --- | --- | --- | --- |
| 提案の lint の規則が無い | 7 | p02-delegation-client.R4（L30）、p03-confusing-differences.R1（L32）、p09-minimize-derived.R3（L51）、p10-agent-identity.R2（L55）、p11-pre-add-questions-1.R4（L34）、1.R8（L24）、2.R7（L60 と列 `restrictive`） | #6・#18（列は #3） |
| 試験が無い・要件を見ない | 3 | p06-step-up-approval.R1（insufficient-acr）、p09-jwe-sd-jwt.R2（nested-inner-unsigned）、p07-trust-boundary.R3（SQL Server） | #8 |
| Keycloak で確かめていない挙動 | 2 | p03-custom-claim-injection.R2、p04-case-and-characters.R4 | #4（環境が要る） |
| 計画の項目の食い違い | 3 | p05-three-principals.R1（行列が主体の種類を扱わない）、p11-pre-add-questions-2.R13（アンカーの無い試験）、p12-review-viewpoints.R19（観点書の 2 段） | 作成者の判断・#2・#5 |

core の 9 件のうち、テンプレートだけで片づくものはありません。core を 0 件にするには、L24・L34・L60（と列 `restrictive`）、SQL Server の試験、Keycloak での 2 つの確かめ、計画の項目の 3 つの判断が要ります。

後回し・扱わないは、担当の PR では決めません（README の「状態」）。Keycloak の 2 件と SQL Server の試験は、動かす環境が要るので、前回と同じく作成者の判断で後回し（#21）にする候補です。

## ほかに見つけたこと

- 観点書の `pa-gate`（`templates/review/perspectives.md`）は「答えられない問いが残るクレームは、共有クレームにせず、サービス内のローカルな属性か `status: proposed` のままにしているか」と問う。L72 は `proposed` の採用の行にも 25 問を求めるので、`proposed` のままにすると L72 の error になる。claim_request の 1. は直したが、観点書は問いのハッシュ（区分・短い一覧・レビューの記録）に関わるので直していない（#5）
- `test:negative_tests#db-context-override` に `req:p07-trust-boundary.R3` の印があるが、試験は Postgres だけを見る。印は残した（#8 の成果物）。要件の note に書いた

## 確かめたこと

- `python tools/trace_check.py`・`--tier core`：OK
- `python tools/template_check.py`・`review_check.py`・`review_triage.py --check`・`calibration_check.py check`・`catalog_check.py`・`check_slide_refs.py templates`・`build_claims_viewer.py --check`：OK
- pytest：`test_trace_check.py`・`test_template_check.py`・`test_new_design.py`・`test_review_check.py`・`test_catalog_check.py`・`test_registry_v1.py`・`test_build_claims_viewer.py`・`test_count_lite_fields.py`・`test_review_record.py`・`test_row_hash.py`・`test_claim_lint.py`・`test_claim_lint_semantic.py` の 469 件が通過。`tools/tests` の全体（ブラウザ・runtime・node を要するもの）は流していない
- claim_lint：記入例 A（error 0・warn 3）・B（error 0・warn 7）は前と同じ
