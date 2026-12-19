# #6 の core の要件のための規則（core-6）

作成方法：生成AI（Claude）を使って作成。採否は LLM による判断で、人による検証ではありません（#20）

## 目的と決め方

#6 の完了基準は「対応表（#22）でこの issue に割り当てられた core の要件が、すべて実装済み」です。`research/template-design/trace-6.md`（#6 の未着手の点検）の後、#6 の core の未着手は 34 件でした。この作業で、要件ごとに規則を作るか、未着手のまま残すかを決めました。

作成者の決定（2026-12-19）に従いました。
- core に要る規則を作る。新しい規則の採否は、作成者に聞かずに**誤検知を測って**決める
- 測る設計書：記入例 A・B（`templates/examples`）、パイロット B・C（`research/pilot`。凍結した記録で変えない）、較正の 8 つの設計書（`tools/calibration_check.py`。対照 A〜D は正しい設計、seeded-a〜d は誤りを埋めた設計）。正しい設計書に出れば誤検知で、直すか捨てる
- 新しい規則は warn から入る（#73 の前例。次の major 版で error にする。`tools/claim_lint/RULES.md` に書いた）。既存の規則の重大度は下げない・抑止しない
- 文（自由記述）を読まないと決まらない要件は、無理に実装済みにしない。未着手のまま、理由と、何があれば作れるかを書く

## 件数

| | 未着手 | 実装済み |
| --- | --- | --- |
| 全体（前→後） | 228 → 216 | 473 → 485 |
| core（前→後） | 117 → 105 | 372 → 384 |
| #6（前→後） | 104 → 92 | 44 → 56 |
| #6 の core（前→後） | 34 → 22 | 44 → 56 |

（独立の点検 `research/reviews/core-6-rules-2026-12-19.md` で p02-scope.R5 を未着手に戻した後の数。全体・core の「後」は、同じ日に main に入った full の段の後回し（PR #116）の前の数え方。後回しの後の数は `templates/trace/README.md`）

実装済みにしたのは 12 件（すべて core）。22 件は未着手のまま（p02-scope.R5 は独立の点検で未着手に戻した。下の表）。#6 の full の未着手 70 件は扱っていない。

## 1. 要件ごとの判断（34 件）

「部分」は下の 2. の足した部分。反例は trace-6.md と `research/template-design/calibration/*seeded_errors.yaml` の誤り。fixture は `tools/tests/test_claim_lint_core6.py`。

### 実装済みにした 12 件（と、点検で戻した 1 件）

| ID | 要件（短く） | 部分 | 反例と fixture | 限界（要件の `note` にも書いた） |
| --- | --- | --- | --- | --- |
| p00-incident-signature-valid.R2 | テナントを照合し、内部の代理トークンにも署名と期限 | L27 内部 | 内部のトークンに required_claims が無いと L27 が何も見ない（trace-6）。記入例 B の INT_AT から required_claims を消すと出る | 内部のトークンを access_token で書くと見ない。計画の項目に `lint:L27` を足した |
| ~~p02-scope.R5~~（点検で未着手に戻した） | authorization_details は受け手向けに絞る | L16 宛先ごと（一部だけ） | 受け手ごとに絞ったかを見ない（trace-6）。seeded-a の H12・H13（A09）、記入例 A の roles の consumers から saas-api を外すと出る | クレームの単位。authorization_details の要素（type・locations）ごとの絞り込み（要件の中心、RFC 9396 §9.1）は見ない。authorization_details の fail の fixture も無い。このため独立の点検で未着手に戻した |
| p04-carry-or-query.R4 | 一部の受け手しか要らないクレームは宛先ごとに絞るか交換で付ける | L16 宛先ごと | 同上 | consumers の宣言を信じる。Txn-Token は見ない |
| p04-claim-names.R1 | 意味の足りる登録名を使う | L1a 別名 | act・authorization_details の別名を見ない（trace-6）。actor・on_behalf_of・authz_details・rar で出る | 一覧の綴りだけ |
| p04-namespace-object-example.R3 | 名前空間には発行者が確かめた値だけ。氏名・メールを載せない | L6・L31 名前空間 | seeded-a の C-customer-contact（A15） | 文書ごとの権限は L69（名前・max_items）だけ |
| p04-single-issuer.R2 | サービスはクレームを足さず、トークンを再発行しない | L4 発行者 | サービスが作り直す書き方を止める規則が無い（trace-6）。記入例 B の H4 の exchanger を orders にすると出る | writer の自由記述は読まない |
| p06-flow-multitenant-saas.R6 | 社内は不変の ID、外部はアプリごとの値 | L3 外部 | 記入例 A の C-user-id に recipients_external を足すと出る（pairwise にすると出ない） | 測った 12 の設計書に機会が無い |
| p06-narrow-downstream.R1 | 下流は aud・scope・寿命・独自クレームで上流を超えない、を静的に検査 | L16 寿命の隠れ、L16 upstream の無いホップ | D15（seeded-d の H30）、B11（seeded-b の H10）、D12（seeded-d の H19） | 入口と発行者が自分で呼ぶホップは見ない |
| p06-flow-checklist.R5 | 下流は aud・scope・寿命で上流を超えない（項目 5） | 同上 | 同上 | 同上 |
| p10-delegation-chain-depth.R2 | 各ホップの権限が前のホップの部分集合 | L16 upstream の無いホップ | B11・D12 | 受けたことは token_type の種類で決める |
| p08-refresh-reevaluation.R2 | 再計算されない IdP では AT を短く、重要な判断は PDP | L5 リフレッシュ | trace-6 は「列が無い」としたが、台帳の `recompute_trigger` で書ける。記入例 A の roles を login だけにすると出る | 宣言を信じる。機会 1 |
| p08-decision-table.R2 | 公開クライアントの AT 1 時間、RT の保護、ログアウトで RT を失効 | L15 ログアウト（AT は L23、RT の保護は L15） | 記入例 A を公開クライアントにして RT の revocation を exp_only にすると出る | 測った 12 の設計書に機会が無い |
| p04-reject-missing-required.R1 | 誤拒否を避けるために必須の確認・宛先の確認を外さない | L10 必須の弱め（diff） | L10 は弱めを出さない（trace-6）。on_missing を拒否から既定値に、AT の required_claims から aud を外すと出る | 前の版と比べたときだけ。計画の項目に `lint:L10` を足した |

### 未着手のままの 21 件（ほかに、点検で戻した p02-scope.R5）

| ID | 判断の理由 | 何があれば作れるか |
| --- | --- | --- |
| p03-custom-claim-injection.R1、p04-absent-null-false-empty.R2、p04-forward-compatibility.R2、p06-issuance-hook.R1、p06-flow-checklist.R2、p07-data-layer-checklist.R10（6 件、L37 の残り） | 無いときに何を許すかは `absent_semantics.absent` の文にだけある。正しい設計にも on_missing: 既定値 で「ロールなし（何も許さない）」の行（記入例 A の roles、対照 B の org_roles）と、基本の権限を許す行（対照 A・C の authorization_details）がある。「認可のクレームは on_missing: 拒否」や「フックが書く認可のクレームは拒否」は、記入例 A・対照 B に出る（誤検知） | `claims.schema.json`（#3）に `effect`（許可・制限）と、無いときに許すもの（例：`absent_grants: none`）の列 |
| p03-entra-oid-tid.R4、p06-flow-browser-to-db.R5（T6-B） | 反例 B06（BYPASSRLS の役割、要求の引数の tenant_id）は hops の validates の文にだけある。seeded-b と対照 B の db_connection のホップは、列の上では同じ | `hops.schema.json`（#3）に、接続の役割が RLS をすり抜けるかと、絞り込みの値の出どころ（検証したクレーム・tctx・要求の引数）の列 |
| p04-immutable-identifiers.R1、p06-flow-multitenant-saas.R1（T6-C） | 反例 C08・D11・B08 は validates.checks・enforced_at.check・verification_method の文にだけある | 照合のキーを台帳の行の ID で書く列（例：enforced_at の `with` を照合のキーに必須にする） |
| p04-split-by-writer.R3、p07-data-layer-checklist.R4（T6-D） | 反例 A13 は本文と IdP の設定にだけある（台帳の書き手は hr-sync） | IdP の設定の書き出し（Keycloak のユーザープロファイルの edit に user）を読む drift の規則（DRIFT.md） |
| p04-single-issuer.R1、p06-flow-multitenant-saas.R4（T6-F の残り） | writer は自由記述で、組織の発行者かを決められない | writer を catalog_answers の idp の名前で書く列（例：`writer_ref`） |
| p06-transaction-tokens.R2、p06-return-results.R2（N25） | 反例 B03 は validates の文にだけある。L43 は種別ごとの transport を見る | `hops.schema.json` にホップの運び方 `transport`（N25 の本案）と、受け手が受ける種別の列 |
| p06-header-forwarding.R1、p06-flow-checklist.R8（T6-H） | 反例 B16 はカタログの回答とホップの note の文にだけある | 縮退時の経路もホップとして書かせる手段（文を読まずに決める手段が無い） |
| p02-check-before-creating.R6（L34） | IdP ごとの予約名と衝突時の挙動の一覧が要る。一次資料（URL・確認日）で集める必要があり、この作業で確かめていない | 各 IdP の文書から集めた一覧（`idp_reserved.yaml` の拡張） |
| p06-audit-trail.R5 | tracestate に写すことを表す値が無い | `integrity_until.place` に `trace`（#3） |
| p11-audit-metrics.R2（T6-K） | `test:consumer_contract` に受け手ごとの宣言のアンカーが無い | #8 の契約テストの宣言 |

## 2. 足した部分（11）

すべて warn。指摘は足した先の規則の ID で出る（`semantic.py` の末尾の「core-6」の節、`diff.py` の `compare_weakening`）。宣言の列だけを読む。

| 部分 | 見ること |
| --- | --- |
| L1a 別名 | 採用の行の名前が act の別名（actor・act_as・on_behalf_of・obo・delegator・impersonator など）か authorization_details の別名（authz_details・auth_details・rar・permission_details など） |
| L3 外部 | `usage: identifier` で `recipients_external` があるのに、`identifier_properties.pairwise` が true でなく `id_scheme` も pairwise でない |
| L4 発行者 | exchanger のある reissue・exchange のホップで、exchanger が catalog_answers の idp の名前でも、`kind: entry` のホップの行き先でもなく、ホップの種別を出す IdP も無い |
| L5 リフレッシュ | `recompute_trigger` に login があり refresh・exchange・reissue・never が無いクレームを、同じ `issuer` の RT がある AT に載せ、`volatility` が RT の `max_lifetime` より短く、失効の手段（L5 と同じ数え方）も `introspection_cache_ttl` も足りない |
| L6・L31 名前空間 | `namespace` のある行の名前が氏名・連絡先（email・name など）か `data_category` が user.contact・user.name（L6）。authz・identifier でない行の `provenance` が本人が編集できる値・呼び出し側の申告（L31） |
| L10 必須の弱め | `claim_lint diff` で、on_missing を拒否から外す、採用の種別の required_claims から名前を外す |
| L15 ログアウト | 公開クライアントの RT の revocation に rp_initiated_logout・back_channel_logout・front_channel_logout・revocation_endpoint・session_delete が無い |
| L16 宛先ごと | `kind: service` のホップで、運ぶ種別（Txn-Token を除く）の認可のクレーム（roles・groups・entitlements・authorization_details と組織の独自クレーム）の consumers に行き先が無い。後のホップが交換・作り直しか、同じ種別を consumers に届けるなら出さない |
| L16 寿命の隠れ | そのまま渡すホップの `max_lifetime` が運ぶ種別の `max_lifetime` より短い。または、後のホップが同じ種別をそのまま運び、より長い寿命を書く（N27。D15 は後者：H30 は 300 秒、同じ PAY_MSG_CTX を運ぶ H20 は 3600 秒） |
| L16 upstream の無いホップ | 利用者のトークン（access_token・internal_token・txn_token）を受けたサービスが、upstream を書かずに、別の種別かトークンなしで下流を呼ぶ。入口と idp の発行者のホップは除く（T6-G） |
| L27 内部 | 採用の JWT の internal_token・txn_token に required_claims が無い（T6-L） |

### 誤検知の測定（2026-12-19、直した後）

数は指摘の件数。「機会」は部分が調べた行・ホップの数（`checked`）。正しい設計書 8 つで指摘 0 件、誤りを埋めた設計書の指摘 10 件はすべて埋めた誤りに当たる。

| 部分 | 記入例 A | 記入例 B | パイロット B | パイロット C | 対照 A | 対照 B | 対照 C | 対照 D | seeded-a | seeded-b | seeded-c | seeded-d | 機会（正しい 8 つ） |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L1a 別名 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 155 |
| L3 外部 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L4 発行者 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 38 |
| L5 リフレッシュ | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| L6・L31 名前空間 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1（A15：正） | 0 | 0 | 0 | 25 |
| L15 ログアウト | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L16 宛先ごと | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3（H4＝A14、H12・H13＝A09：正） | 0 | 0 | 0 | 2 |
| L16 寿命の隠れ | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3（H3・H5・H21＝B14：正） | 0 | 1（H30＝D15：正） | 94 |
| L16 upstream の無いホップ | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1（H10＝B11：正） | 0 | 1（H19＝D12：正） | 5 |
| L27 内部 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 11 |

L10（diff）：記入例 A（32）・B（20）、パイロット B（5）・C（6）、対照 A・B（各 1）の、設計書を変えた各コミットとその親の比較 65 回で 0 件。

- B14 は「運送会社の AT（PARTNER_AT）が 24 時間」。seeded-b は目録の PARTNER_AT を 86400 秒にし、ホップには 600 秒と書いた。寿命の隠れはその食い違いに当たる
- seeded-a の H4（STAFF_AT を assist-agent へ）は、A14 で足した groups の行（consumers は agent-sts・refund-tool）を、読まない assist-agent に届ける。H12・H13 は A09 の代わりの経路（STAFF_AT でツールを直接呼ぶ）
- 機会が 0〜5 の部分（L3・L5・L15・L16 の宛先ごと・upstream の無いホップ）は、誤検知 0 件の証拠が弱い。fixture で出ることと出ないことを確かめた

### 最初の形で出た誤検知と、直し方

| 部分 | 出た設計書 | 直し方 |
| --- | --- | --- |
| L5 リフレッシュ | 記入例 B の C-act（AGENT_AT・TASK_AT）、対照 A・C の C-scope（交換で出すツールのトークン） | 交換・作り直しで計算する値（recompute_trigger に exchange・reissue）は、出すたびに新しいので見ない。login があり refresh の無い値だけにした。RT は同じ `issuer` のものだけと比べる（1 つしか無い RT と比べるのをやめた） |
| L16 寿命の隠れ | 既存のテスト `test_l16_narrowing_exchange_pass`（交換で AT を種別の上限 300 秒より短い 120 秒で出す）。正しい設計 | 作り直し・交換のホップは寿命を決めて出すので、種別の上限との比べから外し、後のホップとの比べだけにした |
| L16 宛先ごと | パイロット C の H1（AGENT_AT の authorization_details を、交換で読む STS に届ける）、対照 D の H8〜H11（Txn-Token の agency_code） | 後のホップが交換・作り直しなら、subject_token として発行者に渡すので出さない。Txn-Token は信頼ドメイン全体が宛先なので見ない |
| L16 upstream の無いホップ | 記入例 B の H9（入口が TTS を呼ぶ）、パイロット B の H9（入口が Graph を呼ぶ） | 入口（`kind: entry` の行き先）と idp の発行者から出るホップは見ない |

### 作らなかった案（測って捨てた）

- **T6-A の目録の aud で比べる形**：種別の `aud` と、クレームの `consumers` は、12 の設計書のうち 10 で書き方が違う（URL・信頼ドメインとサービスの名前）。比べられる記入例 B では、KC_AT（宛先 docs・ledger・orders・payroll）の roles・department に出た。記入例 B は正しい設計なので誤検知。ホップの行き先で比べる形（上の L16 宛先ごと）に替えた
- 文を読む案（T6-C・T6-H・N25 の代わりの案）：作成者の決定（文を読まないと決まらない要件は実装済みにしない）に従い、作っていない

## 3. 記録の扱い

- `tools/calibration_check.py`：seeded-a・b・d の warn の増分（10 件）を `LINT_LATER` に、design.md の生成部分（lint の結果を含む）の sha256 を `RENDER_DRIFT` に記録した（PR #96・#115 と同じ扱い）。対照 A〜D と seeded-c は変わらない
- 凍結した記録（パイロット B・C）：指摘が出ないので、`frozen_designs.yaml` の `rules_not_run` は変えていない
- 対応表：13 件の `req:` の印を、計画の項目（RULES.md の L1a・L3・L4・L5・L6・L7・L9・L10・L15・L16・L27・L31 の行、`registry:claims#registered_ref`・`#prior_art_search`・`#usage`・`#issuers`、`registry:hops#custom_claims`、`template:00_core#hop-table`、`template:modules/M_authz_pdp#carry-or-query`）に足した。観点書・試験の項目は前から印があった
- 未着手の 21 件にも、理由を要件の `note` に書いた

## 4. 確かめたこと

- `trace_check.py`（通常・`--tier core`）：OK
- `calibration_check.py check`：OK（seeded-a・b・d の増分を記録）
- `build_claims_viewer.py` と `--check`：OK
- template_check・review_check・`review_triage.py --check`・catalog_check・`check_slide_refs.py templates`：OK
- 記入例 A・B の claim_lint（件数は変わらない：A は warn 3、B は warn 7）と `render --check`、パイロット B・C の `render --check`：OK
- pytest（ファイルごと）：`test_claim_lint_core6.py` 30、`test_claim_lint_semantic.py` 103（寿命の隠れを直す前に 1 件落ち、直した後に L16 などの 58 件を流し直して通過）、`test_claim_lint_diff.py` 9、`test_claim_lint.py` 34、`test_claim_lint_multi_idp.py` 119、`test_claim_lint_issue59.py` 20、`test_claim_lint_purpose.py` 21、`test_claim_lint_coverage.py` 79、`test_claim_lint_render.py` 60、`test_claim_lint_drift.py` 49、`test_trace_check.py` 103、`test_registry_v1.py` 54、`test_template_check.py` 12、`test_review_triage.py` 29、`test_issue104.py` 9、`test_build_claims_viewer.py` 21、`test_calibration_check.py` 21。ブラウザのテストは流していない（メモリの都合）

## 残ること

- 機会の少ない部分の誤検知の証拠は弱い。公開クライアントの RT、外部の受け手、ログインのときだけ計算する値を書いた設計書が増えたら測り直す
- 宣言を信じる部分（consumers・recompute_trigger・recipients_external）は、宣言を偽ればすり抜ける。trace-6.md の L5 の限界（A04）と同じ
- 未着手の 21 件のうち 15 件は、台帳・ホップの列の追加（#3）で宣言にできる。列を足すかは #3・#68 で決める
- `templates/review/triage.yaml` の `proposed_rules` の N27 は、L16 の寿命の隠れとして作った。問い `q-hop-lifetime` を「既存の規則が答えを決める」に移すには、`review_triage_audit.py` の書き換えの確かめ（`AUDIT`・`MUTATIONS`）が要るので、この PR では移していない（#5・#68 で扱う）
- 人による点検は未実施（#20）
