# core-3 の 2 回目：#3 の core の未着手 25 件を、確かめられる形にする（#3・#22）

作成日：2026-12-19。担当の issue：#3（台帳 v1）。関連：#22（対応表）・#6（並行して列と規則を足す作業）・#21（full の段）。

**この記録の判断は LLM（Claude）によるもので、人の判断ではありません（#20）。** 誤検知の分類（正しい指摘か、誤検知か、新しい列が無いだけか）も、LLM が設計書と仕込んだ誤りの記録（`research/template-design/calibration/seeded_errors.yaml`）を読んで決めました。人が確かめたものではありません。

## 1. 目的と基準

`templates/trace/requirements.yaml` の core で未着手、担当が #3 の 25 件（`python` で `owner_issue == "#3" and status == 未着手 and tier == core` を数えた）を点検しました。1 回目の記録は `research/template-design/core-3-registry.md`、その点検は `research/reviews/core-3-registry-2026-12-19.md` です。

作成者の決定（2026-12-19）：core の要件はすべて作る。問いの答えや自由記述に頼る要件は、確かめられる形にする（`catalog_answers` の構造化した答え、条件つきで求める規則、新しい列か列挙値と規則）。新しい列は任意で入れ、当てはまるところで warn の規則が求める（#73・#104・#118 の前例）。凍結した記録（`tools/claim_lint/frozen_designs.yaml`）は変えず、新しい検査を問わない。仕様の文は一次資料で確かめ、節を記録する。

採否は、記入例 A・B、パイロット B・C（凍結を外した写しで測った）、較正の 8 つの設計で、main とこの枝の差を測って決めました。正しい設計で出たら、直すか落とす。新しい検査は warn で入れる。

## 2. 作ったもの

| もの | 場所 |
| --- | --- |
| 規則 R15〜R17（すべて warn） | `tools/claim_lint/registry_rules.py`（1 回目の R11〜R14 と同じファイル。`semantic.py`・`core.py` は変えていない）、`tools/claim_lint/RULES.md` の「台帳 v1 の値の規則」の表と限界 |
| 任意の列 | `hops.on_behalf`、`claims.identity_verified`、`claims.value_vocabulary.used_by`、`token_types.unknown_kid.on_fetch_failure_reason`、`token_types.rt_rotation.client_handles_rotation`、`catalog_answers.questions.<問い>.key`（スキーマの `$comment` に `req:`。台帳の README の列の表） |
| IdP の独自クレームの上限 | `tools/claim_lint/idp_limits.yaml`（新規。Entra・Auth0。出典・節・確認日つき） |
| 試験 | `tools/tests/test_registry_rules_pass2.py`（20 件。規則ごとに反例と通る例） |
| 記入例 B | `catalog_answers.yaml` の `q-user.key`、`claims.yaml` の C-authorization-details の `used_by` |
| 凍結した記録 | `frozen_designs.yaml` のパイロット B・C の `rules_not_run` に R15〜R17 を足した（記録のファイルは変えていない） |
| 較正 | `tools/calibration_check.py` の `CORE3_PASS2`（LINT_LATER に 1 件ずつ）と `RENDER_DRIFT`（8 設計の design.md） |

## 3. 一次資料で確かめた文（2026-12-19 に読んだ）

| 規則 | 資料と節 | 確かめた文（要旨） |
| --- | --- | --- |
| R17 (1) | RFC 7800 §3.1 Confirmation Claim | cnf の値は 1 つの所持の鍵だけを表す（MUST）。複数の鍵が要るなら、cnf のほかのクレーム名を使うのが一つの方法 |
| R17 (2) | OpenID Connect for Identity Assurance 1.0（Final）§5.1・§4 | verified_claims の入れ物で、どのクレームが確認済みかを明示し、未確認のクレームを確認済みと読む危険を減らす。同じ応答に未確認のクレームを並べることは認めている（「同じ名前を混ぜてはならない」という MUST は無い） |
| R16 (3) | NIST IR 8587（Final、2026 年 9 月）§5.3.1.6 Workload Protections | ワークロードの ID は、範囲を絞った短命のトークンを使う（MUST）。送信者制約は SHOULD |
| R16 (5) | FAPI 2.0 Security Profile（Final）§5.3.3.1 | クライアントは RT とそのローテーションに対応する（shall）。§5.3.2.1 の AS の側は例外を除きローテーションしない |
| R16 (6) | RFC 9396 §9.1 | JWT の AT なら、AS は authorization details を宛先に絞って（filtered to the specific audience）入れることが RECOMMENDED |
| L12（R6 の要件） | RFC 8693 §4.1 | 受け手は最上位のクレームと、act が示す今の代理者だけを見る（MUST）。入れ子の act は情報で、アクセス制御の判断に使わない |
| R16 (2) | draft-ietf-oauth-transaction-tokens-11 §9.2・§9.2.2・§9.2.3 | tctx・rctx は RECOMMENDED（SHOULD）。OPTIONAL ではない |
| R16 (8) | Microsoft Learn「OnTokenIssuanceStart event reference」Claim size limitations・Supported data types | claims provider が返せるクレームは、全キーと値の合計で 3KB まで。型は文字列と文字列の配列 |
| R16 (8) | Auth0 Docs「Create Custom Claims」General restrictions | 独自クレームのペイロードは最大 100KB |
| （使わなかった） | Quotas in Amazon Cognito「Quotas on resource number and size」 | 発行前のトリガーでの変更の合計 5,000（1 回のトランザクションの AT・ID トークンの既存と追加のクレームとスコープの件数。引き上げ可）。件数でバイトでないので R16 に入れなかった |
| （使わなかった） | Okta Developer「Customize tokens ... dynamic allowlist」、Okta Support の KB | groups の関数の上限は 1〜100、多くの流れで groups は最大 100（KB。開発者文書ではない）。流れで変わるので入れなかった |

## 4. 要件ごとの判断

### 4.1 実装済みにした 24 件

| 要件 | 確かめるもの | 限界（requirements.yaml の note にも書いた） |
| --- | --- | --- |
| p01-key-rotation-jwks.R3 | R11（間隔 0）、R16 (1)（reject に `on_fetch_failure_reason`） | reject そのものは出さない（較正の対照 4 つが閉じる側に倒すと決めている）。理由の中身は見ない |
| p02-delegation-client.R5 | R15 (2)（交換で作る種別に act、`on_behalf`、q-actor） | 交換のホップだけ。作り直し（reissue）は見ない |
| p02-keys-events-identity-assurance.R4 | R17 (2)（`identity_verified` と verified_claims） | display の属性には求めない。答えが本当かは見ない |
| p02-keys-events-identity-assurance.R6 | R17 (1)（cnf の配列、cnf の下の 2 つの確認の方法） | cnf を 1 行で書いた設計の中身（鍵の数）は golden・実行テスト |
| p03-keycloak-aud-lightweight.R3 | R17 (3)（メールのドメインから付ける文） | 文を読む。言い換えはすり抜ける |
| p03-custom-claim-injection.R3 | R16 (8)（`idp_limits.yaml`） | Entra・Auth0 だけ。合計は R8 の JSON の計算より粗い |
| p04-design-checklist.R3 | L34（core-misc で作った）・L1b | 予約名の一覧は Cognito・Auth0 だけ |
| p04-design-checklist.R6 | R17 (6)（scope 以外の空白区切り、一覧のクレームの 1 つの文字列） | 連結・JSON の文字列化・文字列の真偽は案 L36（full の段） |
| p05-one-request-carries.R1 | L12（not_this）、R15 (1)(2) | エージェントの ID を sub に入れる形は、`on_behalf` を書いた交換でだけ見つかる |
| p05-one-request-carries.R6 | L12（入れ子の act の行と照合の文。案 N24 は core-misc で作った） | 文の言い換えはすり抜ける |
| p05-one-request-carries.R7 | R15 (1)（q-req-wl と、channel つきの q-peer） | 実際の照合は実行テスト |
| p05-coarse-fine-layers.R2 | R16 (6)（`value_vocabulary.used_by` とホップの `to`） | 受け手の照合は文字列の包含。type の中身の絞り込みは見ない |
| p05-system-privileges.R6 | R16 (3)（I05 の種別の寿命と scope） | scope の広さ（案 L57）は見ない |
| p05-confused-deputy.R1 | R15 (3)（`max_delegation_depth`） | 実際に前の act を入れ子に残すかは実行テスト |
| p06-edge-exchange.R2 | R16 (4)（内部トークンの主体 ID・aud、acr を運ぶ内部トークン） | 正規化の中身、サービスが内部の形だけを読むか（L41 が転送を見る）は見ない |
| p06-transaction-tokens.R4 | R12（§9.2 の REQUIRED）、R16 (2)（tctx・rctx の宣言） | tctx・rctx を必須にする設計は出さない（下の 5.） |
| p06-access-context.R2 | R17 (4)（アクセス元の値の名前と not_meaning） | 測った設計に該当の行が無く、機会 0 |
| p08-rotation.R8 | R16 (5)（`client_handles_rotation`） | 宣言だけ |
| p10-four-questions.R1 | R15 (4)（`questions.q-user.key`） | 発行者が 1 つの設計には求めない |
| p10-four-questions.R2 | L12、問いの一覧の q-actor・q-agent、L13 | 文の言い換えはすり抜ける |
| p10-four-questions.R3 | R16 (6) | p05-coarse-fine-layers.R2 と同じ |
| p10-human-approval-evidence.R2 | R16 (6) | 同じ |
| p11-reserved-names.R3 | R16 (7)（required_claims の名前空間の名前が台帳にあるか）、L61（drift の D1） | ほかの IdP のフックが出す名前は見ない |
| p11-ownership.R2 | R17 (5)（組織のクレームに owner と source_system） | 2 つの自由記述の関係は観点書 |

1 回目の note が「規則が無い」としていた 3 件（p04-design-checklist.R3 の L34、p05-one-request-carries.R6 と p10-four-questions.R2 の入れ子の act の文）は、core-misc（`research/template-design/core-misc.md`）で規則ができていました。この 3 件は計画の項目を付け替え、`req:` を置いただけです。

計画の項目は、印（`req:`）を置いた場所だけにしました。外したのは主に `review:contrasts/act-txn-workload#misuse`（対比表は較正の組 2 の束の材料で、`@` で固定しているため印を足さなかった）と、規則に置き換えた案（`lint:L36`・`lint:L15`・`deferred:codeowners` など）です。そのため `review:` の成果物を持つ core の要件は 167 件から 160 件に減りました。

### 4.2 未着手のまま（1 件）

| 要件 | 理由と要るもの |
| --- | --- |
| p11-ownership.R3（発行の設定を変えられるのは発行者の運用者だけ） | 発行の設定を変えられる者は、IdP の管理の権限（ロールの割り当て）とリポジトリの CODEOWNERS で決まり、設計書の宣言に表れない。`authoritative_writer.configurable_by` は値を決める設定の書き手で、クライアントが作る JWT・本人が編集する値と区別できない。client・end_user・caller を出す規則にすると、対照の設計（control-d の C-sub・C-email・C-tctx、control-b の C-email）で誤検知になる。要るもの：IdP の管理の権限を書く欄（例：`idp[].config_writers`）と、発行の設定を変える PR の CODEOWNERS（`deferred:codeowners` を ci か具体の成果物に付け替える） |

## 5. 新しい検査ごとの誤検知（測った値）

測った対象：記入例 A・B（答えの列を足す前と後）、パイロット B・C（凍結を外した写し。記録は変えていない）、較正の 8 つの設計（組 1・2、仕込みあり 4・対照 4）。件数は warn。「正」は正しい指摘、「誤」は正しい設計で出たもの、「新」は新しい任意の列が無いだけのもの（答えを書けば消える。1 回目の R13、#104 の R4 と同じ扱いで、誤検知に数えない）。

| 検査 | 記入例 A・B（前） | 記入例 A・B（後） | パイロット B・C | 較正（仕込み／対照） | 誤 | 採否 |
| --- | --- | --- | --- | --- | --- | --- |
| R15 (1) Txn-Token の q-req-wl・q-peer | 0 | 0 | 0 | 0／0 | 0 | 採用（Txn-Token の設計 B・seeded-b・d、control-b・d はすべて答えている） |
| R15 (2) 交換の act・on_behalf | 0 | 0 | 0 | 2／2（seeded-c・control-c の H12、seeded-d・control-d の H30。「新」） | 0 | 採用。H12（APPROVAL_AT、利用者自身のコンソールの交換）は act が無いのが正しく、最初の案（交換なら act を求める）は誤検知になるので、`on_behalf` を足して答えで分けた |
| R15 (3) 委任の連鎖の深さ | 0 | 0 | 0 | 0／0 | 0 | 採用（act を載せる種別はどれも `max_delegation_depth` を書いている） |
| R15 (4) q-user.key | B 1 | 0（B に key を書いた） | B 1（凍結を外した写し） | 4／4（「新」） | 0 | 採用 |
| R16 (1) on_fetch_failure の理由 | 0 | 0 | B 1 | 3／3（seeded-b・c・d、control-b・c・d。「新」） | 0 | 採用。1 回目に落とした「reject を出す」とは別の検査（理由を求める）にし、設計ごとに 1 件にまとめた（最初の版は行ごとで、対照だけで 22 件） |
| R16 (2) tctx・rctx の宣言 | 0 | 0 | 0 | 0／0 | 0 | 採用。最初の版は tctx を required_claims に入れる種別を info で出したが、較正の info の件数が変わり、対照の設計の判断なので落とした |
| R16 (3) 非人間の種別の寿命・scope | 0 | 0 | B 1（GRAPH_AT 3600 秒） | 1／0（seeded-b の PARTNER_AT 86400 秒） | 0 | 採用。seeded-b は仕込んだ誤り B14、パイロット B は Graph の AT を利用者の AT（最長 600 秒）より長く使う宣言で、ガイドに反する（正） |
| R16 (4) 内部トークンの中身 | B 3（最初の版） | 0 | B 1（最初の版） | 0／0 | B 3 → 0 | 直して採用。最初の版は内部トークンごとに acr を求め、記入例 B の INT_AT・INT_AT_DOCS・INT_AT_PAYROLL（acr を読まない受け手。宛先ごとに絞った正しい設計）で出た。設計に acr があれば、どれかの内部トークンが運ぶことを求める形に変えた |
| R16 (5) RT のローテーションへの対応 | 0 | 0 | 0 | 1／0（seeded-a の AGENT_RT） | 0 | 採用。seeded-a は仕込んだ誤り A05 |
| R16 (6) authorization_details の used_by・宛先 | B 1 | 0（B に used_by を書いた） | C 1（「新」） | 2／2（seeded-a・c、control-a・c。「新」） | 0 | 採用（宛先の照合は B の H14・H15 で通る。反例は試験） |
| R16 (7) 名前空間の名前の登録 | 0 | 0 | 0 | 0／0 | 0 | 採用 |
| R16 (8) IdP の独自クレームの上限 | 0 | 0 | 0 | 0／0 | 0 | 採用（**測る機会が 0**。Entra・Auth0 を IdP に宣言した設計は seeded-b・control-b の Auth0 だけで、上限に遠い） |
| R17 (1) cnf | 0 | 0 | 0 | 0／0 | 0 | 採用（cnf はどれも 1 行の single） |
| R17 (2) verified_claims | 0 | 0 | 0 | 0／0 | 0 | 採用（**測る機会が 0**：人の属性を authz・identifier に使う行が無い） |
| R17 (3) メールのドメイン | 0 | 0 | 0 | 0／0（最初の版は 3／4） | 最初の版 4 | 直して採用。最初の版は「メールのドメインでは作らない」「からは決めない」を否定と読めず、対照の C-sub（control-a・c）、C-tenant-id・C-entra（control-b）で出た。同じ文に「ない」があれば出さない形にした。**独立の点検（#121、`research/reviews/core-3-pass2-2026-12-19.md`）で直した**：「メールドメイン」（「の」なし）を読めず、文のどこかの「ない」（「人事のシステムがないため」）でも黙っていたので、ドメインの語の後の同じ節に否定があるときだけ出さない形にした。測り直して、記入例・パイロット・較正の件数は変わらない |
| R17 (4) アクセス元の値 | 0 | 0 | 0 | 0／0 | 0 | 採用（**測る機会が 0**） |
| R17 (5) owner・source_system | 0 | 0 | 0 | 0／0 | 0 | 採用（組織のクレームはどれも両方を書いている） |
| R17 (6) 形 | 0 | 0 | 0 | 0／0 | 0 | 採用（IdP が定める名前は除く：Entra の scp は空白区切り） |

正しい設計（記入例 A・B と対照 4 つ）での誤検知は、直した後 0 件です。較正の対照で出るのは「新」だけ（R15 の q-user.key・on_behalf、R16 の used_by・on_fetch_failure_reason）で、1 回目の R13 と同じく、較正の期待値は変えず `calibration_check.py` の `CORE3_PASS2` に 1 件ずつ記録しました。仕込みありの設計で出た「正」は A05（AGENT_RT）と B14（PARTNER_AT）です。

## 6. 凍結した記録と較正

- パイロット B・C は凍結した記録で、ファイルは変えていません。`frozen_designs.yaml` の `rules_not_run` に R15〜R17 を足しました（新しい検査を凍結した設計に問わない）。両方の `render --check` は OK です。FROZEN の info の文（省いた規則の名前）だけが変わり、生成した節には入りません。上の表のパイロットの件数は、凍結を外した写しで測った値です。
- 較正の 8 つは `calibration_check.py check` が OK（LINT_LATER に 24 件、RENDER_DRIFT の design.md の sha256 を 8 つ更新）。
- 試験の素材 `tools/tests/fixtures/claim_lint/pilot-b-migrated`（凍結していない）では、R15 (4)・R16 (1)・R16 (3) が出ます（パイロット B の写しと同じ 3 件）。

## 7. 並行の作業との分担

#6 の列と規則を足す作業が並行しています。重なりを減らすため、スキーマには任意の列を足すだけにし、規則のコードは `registry_rules.py`、試験は新しいファイル、IdP の上限は新しいファイル（`idp_limits.yaml`）に置きました。`frozen_designs.yaml` の `rules_not_run` と、`calibration_check.py` の `RENDER_DRIFT` の sha256 は、両方の作業が触るので、後にマージする側で測り直します。

## 8. 残ること

- warn から error に上げるかは次のメジャーで決める。R16 (8)・R17 (2)(4) は測る機会が 0、R15 (3)・R16 (7)・R17 (1)(5)(6) は指摘が 0 なので、上げる前に機会のある設計で測る。
- 「新」の答え（`on_behalf`・`q-user.key`・`used_by`・`on_fetch_failure_reason`）の中身は観点書と抜き取りの点検で見る。
- 案 L36 の残り（連結・JSON の文字列化・文字列の真偽）は full の段（#21）。
- p11-ownership.R3 は 4.2 のとおり。

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理と判断で、人による検証ではありません（#20）
