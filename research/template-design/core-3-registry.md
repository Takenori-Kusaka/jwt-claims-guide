# core-3：台帳 v1 の core の未着手を、規則で確かめられる形にする（#3・#2・#16・#17）

作成日：2026-12-19。担当の issue：#3（台帳 v1）・#2（カタログ）・#17（網羅の規則）・#16（縦の一本）。関連：#22（対応表）・#68（優先の規則）。

**この記録の判断は LLM（Claude）によるもので、人の判断ではありません（#20）。** 誤検知の分類（正しい指摘か、誤検知か）も LLM が設計書と仕込んだ誤りの記録を読んで決めました。人が確かめたものではありません。

## 1. 目的と基準

`templates/trace/requirements.yaml` の core の未着手のうち、担当が #3（50 件）・#2（4 件）・#17（1 件）・#16（1 件）のものを点検しました。基準は `research/reviews/trace-3-2026-12-19.md` のとおりです。

- 任意の列があるだけでは、書き手は決めない
- スキーマの説明（description）は検査ではない。何かが確かめる必要がある：必須の列、規則、条件つきの必須

作成者の決定（2026-12-19）：core に要るものは作る。任意の列を規則で条件つきの必須にする、足りない列を足す、値を確かめる規則を足す。仕様の文は一次資料で確かめ、節を記録する。新しい検査は warn で入れる（#73 の前例：error は次のメジャー）。誤検知を、記入例 A・B、パイロット B・C（凍結した記録）、較正の 8 つの設計で**測って**採否を決める（正しい設計で出たら直すか落とす）。

## 2. 作ったもの

| もの | 場所 |
| --- | --- |
| 規則 R11〜R14（すべて warn） | `tools/claim_lint/registry_rules.py`（`semantic.py` と分けた。`core.py` は呼ぶだけ）、`tools/claim_lint/RULES.md` の「台帳 v1 の値の規則」 |
| 列 `value_vocabulary.levels`（値ごとの水準） | `templates/registry/claims.schema.json` |
| 列 `revocation[].correlate_by`（txn・none） | `templates/registry/token_types.schema.json` |
| E-fapi-no-rotation.2（FAPI 対象なら AT に送信者制約。L62 が読む） | `templates/registry/issuance_effects.yaml` |
| IdP が AT の typ を選べるか（`at_typ_selectable`） | `tools/claim_lint/idp_claims.yaml`（Entra・Cognito は false、Keycloak・Auth0 は true、Okta は書かない） |
| 試験（規則ごとに失敗の反例と通る例） | `tools/tests/test_registry_rules.py`（27 件） |
| 記入例 A・B の答えの列 | `templates/examples/scenario-a/claims.yaml`・`scenario-b/claims.yaml`（claim_request_*.md の 3・9・10・11 の答えを写した）、B の `accepted_warnings` |

## 3. 一次資料で確かめた文

| 規則 | 資料と節 | 確かめた文（要旨） |
| --- | --- | --- |
| R12 | RFC 9068 §2.1 | typ は media type を含む値（MUST）。値は `at+jwt` が SHOULD |
| R12 | RFC 9068 §2.2 | iss・exp・aud・sub・client_id・iat・jti は REQUIRED |
| R12 | RFC 9068 §4 | RS は at+jwt 以外の typ を拒否する（MUST） |
| R12 | draft-ietf-oauth-transaction-tokens-11 §9.1・§9.2 | typ は txntoken+jwt（MUST）。iat・aud・exp・txn・sub・scope・req_wl が REQUIRED、tctx・rctx は RECOMMENDED、iss は OPTIONAL |
| R12 | JARM（Final）§2.1 | 応答の JWT は iss・aud・exp を always contains。寿命は最大 10 分が RECOMMENDED |
| R12 | RFC 8417 §2.2 | SET の exp は NOT RECOMMENDED。txn は OPTIONAL で、関連する JWT を相関する |
| R11 | OpenID Connect Core 1.0 §10.1.1 | 知らない kid なら jwks_uri を取り直す。鍵は足してから使う。外した鍵も一定期間残すべき（SHOULD） |
| L62 | FAPI 2.0 Security Profile §5.3.2.1 の 4.・9. | AS は送信者制約つきの AT だけを出す（shall）。RT はローテーションしない（例外的な事情を除く）。RT の送信者制約は FAPI 2.0 の要件ではない |
| R14 | RFC 8707 §2 | AS は示された resource に AT の宛先を限るべき（SHOULD） |
| R14 | OpenID Connect Core 1.0 §5.1 | email_verified はメールアドレスを確かめたこと |
| （使わなかった） | RFC 9396 §9.1・§13 | 宛先ごとに authorization_details を絞るのは RECOMMENDED。ホップの `to` と受け手が結びつかないので規則にしなかった |
| （使わなかった） | Cognito の文書（pre token generation） | client credentials でフックが呼ばれるのは V3_0 だけ（`TokenGeneration_ClientCredentials`）。Lambda の失敗時の挙動は書かれていない |
| （使わなかった） | Auth0・Keycloak の文書 | フックの失敗時の発行の挙動は書かれていない |

## 4. 要件ごとの判断

### 4.1 実装済みにした 28 件

| 要件 | 担当 | 確かめるもの | 限界（requirements.yaml の note にも書いた） |
| --- | --- | --- | --- |
| p01-key-rotation-jwks.R4 | #3 | R11 | 行ごとに比べる。同じ鍵の別の種別は見ない |
| p01-id-token-vs-access-token.R3 | #3 | R12 | IdP が typ を選べないなら info |
| p02-registered-claims.R6 | #3 | R12（at+jwt の種別は L27） | 逸脱を却下の行に記録すれば info |
| p02-delegation-client.R6 | #3 | R12 | azp と区別しているか（not_meaning）は読まない |
| p02-keys-events-identity-assurance.R5 | #3 | R14 | 別名で写した email_verified は見ない |
| p02-keys-events-identity-assurance.R7 | #3 | R12 | 理由は accepted_warnings |
| p06-return-results.R3 | #3 | R12 | — |
| p02-name-categories.R3 | #3 | R14 | 同義の別名は観点書 |
| p02-user-identifier.R5 | #3 | R14 | sub を IdP をまたいで照合に使うかは読まない |
| p02-auth-strength-session.R1 | #3 | 列 levels と R13 | 水準の中身は見ない |
| p02-check-before-creating.R4 | #3 | R13 | 本当に探したかは観点書 |
| p03-entra-scp-roles-groups.R1 | #3 | R14 | overflow_strategy を書かない行は R1 |
| p04-design-checklist.R2・R4・R7・R8・R10 | #3 | R13（R10 は L31 も） | 答えの中身は観点書 |
| p04-design-checklist.R5 | #3 | R14（案 L24 の代わり） | — |
| p05-coarse-fine-layers.R4 | #3 | L1a と R13 | 語彙の中身は見ない |
| p05-role-explosion.R4 | #3 | R14（8 割・10 件は筆者の提案） | 測る機会が少ない（下の表で 0 件） |
| p05-multitenancy.R5 | #3 | R13 | 共有の鍵の代わりの対策は L9 |
| p06-header-forwarding.R6 | #3 | R13 | 受け手と揃っているかは実行テスト |
| p06-flow-partner-events.R7 | #3 | 列 correlate_by と R13 | — |
| p06-flow-browser-to-db.R3 | #3 | R14 | aud が 1 つなら求めない |
| p08-rotation.R2 | #3 | E-fapi-no-rotation.2（L62） | RT の送信者制約は FAPI 2.0 の要件でないので見ない |
| p06-issuance-hook.R7 | #2 | lifetime_impact と R13（recompute_trigger） | 値が実際の挙動と合うかは drift |
| p08-refresh-reevaluation.R1 | #2 | R13 と R3b | 確かめた方法は hook_checked の自由記述 |
| p03-keycloak-aud-lightweight.R5 | #2 | 実行テスト（行列の停止の節から指す） | 宣言からは見ない |

計画の項目は、印（`req:`）を置いた場所だけにしました。外した項目と理由は各要件の note にあります（例：テンプレートの節は規則が答えを求めるので外した、`q-auth-strength` は pending の問いで答えから参照できない）。

### 4.2 未着手のまま（理由）

| 要件 | 理由 |
| --- | --- |
| p01-key-rotation-jwks.R3 | 取り直しの失敗時（on_fetch_failure）の検査は、対照の設計で 19 件の誤検知が出たので落とした。間隔 0 だけ R11 が見る |
| p06-transaction-tokens.R4 | §9.2 の REQUIRED は R12 が見る。残り（tctx・rctx を必須にしない）は較正の対照の設計が tctx を必須にしていて誤検知になる |
| p03-cognito-pre-token-hook.R2 | Cognito のトリガーの版（V3_0）を書く列が無い。カタログの IdP でもない |
| p06-issuance-hook.R2 | フックの失敗時の挙動が一次資料に無く、「失敗する発行」の欄を埋められない |
| p02-keys-events-identity-assurance.R6 | cnf の中の鍵の数は宣言に表れない（発行されたトークンの検査で見るもの） |
| p02-keys-events-identity-assurance.R4、p03-keycloak-aud-lightweight.R3、p05-one-request-carries.R6・R7、p10-four-questions.R2、p11-ownership.R2 | 自由記述（verification_method・source_system・owner など）を読まないと決まらない |
| p02-delegation-client.R5、p05-one-request-carries.R1、p05-confused-deputy.R1、p10-four-questions.R1 | 問い（q-actor・q-sub など）が pending で、答えの列から参照できない。エージェント・委任の設計は #6 の L12 などと重なる |
| p05-coarse-fine-layers.R2、p10-four-questions.R3、p10-human-approval-evidence.R2 | 宛先ごとの authorization_details の絞り込み。ホップの `to` と受け手が結びつかない（案 N7） |
| p04-design-checklist.R3・R6 | 予約名の照合（L34）と連結した複数値（L36）は #6 の担当（別の作業で進行中） |
| p04-design-checklist.R13（#16） | R3・R6 が残るので、13 項目のすべてに答えたとは言えない |
| p03-custom-claim-injection.R3 | IdP ごとのクレームの上限の一覧が無い |
| p05-system-privileges.R6、p06-edge-exchange.R2、p06-access-context.R2、p11-reserved-names.R3 | 宣言の値で決まる形にできなかった（列の追加の設計が要る） |
| p08-rotation.R8 | 実行時の挙動（IdP の RT の設定） |
| p11-ownership.R3 | `deferred:codeowners`（後回しの成果物） |

## 5. 新しい検査ごとの誤検知（測った値）

測った対象：記入例 A・B（答えの列を書き足す前と後）、パイロット B・C（凍結を外して測った。記録は変えていない）、較正の 8 つの設計（`research/template-design/calibration/` の set 1・2。仕込みあり 4・対照 4）。件数は warn。「正」は正しい指摘、「誤」は正しい設計で出たもの、「新」は新しく求める列が無いだけのもの（#104 の R4 と同じ扱い。答えを書けば消える）。

| 検査 | 記入例 A・B（前） | 記入例 A・B（後） | パイロット B・C | 較正（仕込み／対照） | 誤 | 採否 |
| --- | --- | --- | --- | --- | --- | --- |
| R11 取り直しの間隔 0 | 0 | 0 | 0 | 0／0 | 0 | 採用（機会が少ない） |
| R11 取り直しの失敗時 reject | — | — | — | 19（対照を含む） | 19 | **落とした** |
| R11 外すまでの時間（行ごと） | 0 | 0 | 0 | 1（seeded-d の PAY_MSG_CTX）／0 | 0 | 採用。seeded-d の 1 件は仕込んだ誤り（set2 の記録は「claim_lint は見ない」としていた） |
| R11 外すまでの時間（jwks_uri でまとめる） | — | — | — | control-b で出た | あり | **落とした**（行ごとに変えた） |
| R11 0・0 | IdP の製品の種別で出た | 0 | 0 | 0 | 直す前はあり | IdP が切り替える種別を除いて採用 |
| R11 公開の時間 | 0 | 0 | 0 | 0／0 | 0 | 採用 |
| R12 AT の typ | B の EXT_AT 1 | B の EXT_AT 1（理由つき） | B 5（KC・Entra・Okta・Cognito・Graph） | 0／0 | 0 | 採用。Entra・Cognito は IdP が typ を固定するので info に下げた（パイロット B は IdP を Keycloak 1 つと宣言しているので、宣言どおり warn） |
| R12 AT の必須 | B の EXT_AT 1 | 同（理由つき） | B 8 | 0／0 | 0 | 採用。at+jwt の種別は L27 に任せ、記録した逸脱は info（記入例 A の client_id） |
| R12 Txn-Token の必須 | 0 | 0 | 0 | 0／0 | 0 | 採用 |
| R12 Txn-Token の tctx・rctx を必須にしない | — | — | — | 対照で出た | あり | **落とした** |
| R12 JARM・SET | 0 | 0 | 0 | 0／0 | 0 | 採用（採用の行が無く、**測る機会が 0**。試験の例だけ） |
| R13 スライド 61 の答え | A 16・B 27 | 0 | B 9 | 3〜15 件／設計 | 0 | 採用。すべて「新」。対照の設計でも出るのは、どの設計もこの列を書く義務が無かったから |
| R13 語彙 | 0 | 0 | B 1（C-groups） | seeded-a 1（C-groups）／0 | 0 | 採用。seeded-a の 1 件は仕込んだ誤り（グループの表示名で判断）の行 |
| R13 acr の水準 | B 1 | 0 | 0 | 各セットの C-acr（「新」） | 0 | 採用 |
| R13 signing_key_scope・encoding・recompute_trigger・correlate_by | 0 | 0 | 0 | 0／0 | 0 | 採用（encoding・correlate_by は**測る機会が 0**） |
| R14 名前空間の下の登録名 | A 1・B 1（C-roles） | 0（nearest に roles を書いた） | B 1（C-auth0-roles） | 0／0 | 0 | 採用 |
| R14 上限で消えうる | 0 | 0 | B 1（C-groups） | 0／0 | 0 | 採用 |
| R14 resource indicators | 0 | 0 | B 2（KC_AT・ENTRA_AT） | 0／0 | 0 | 採用 |
| R14 そのほか（件数・email_verified・数値の ID・複数の IdP の sub） | 0 | 0 | 0 | 0／0 | 0 | 採用（**測る機会が少ない**） |
| L62 E-fapi-no-rotation.2 | 0 | 0 | 0 | 0／0 | 0 | 採用（FAPI 対象の設計が無く、機会 0） |

R13 が較正の対照の設計で出ることについて：基準は「正しい設計で出たら直すか落とす」です。この件数は、仕込んだ誤りでも対照の誤りでもなく、core の要件（スライド 61 の答えを残す）が新しく求める列が無いことによります。#104 の R4（行列に足した状態）と同じく、較正の期待値は変えず、`tools/calibration_check.py` の LINT_LATER に 1 件ずつ記録しました（RENDER_DRIFT も更新）。warn のままにするので、測った記録は変わりません。

## 6. 凍結した記録と較正

- パイロット B・C は凍結した記録です（`tools/claim_lint/frozen_designs.yaml`）。パイロット B の `rules_not_run` に R11〜R14 を足し、規則が読む `claims.yaml` の sha256 も固定しました。パイロット C は R11〜R14 が何も出さないので足していません（独立点検で訂正。`research/reviews/core-3-registry-2026-12-19.md`）。上の表のパイロットの件数は、凍結を外して測った値です。
- パイロット B を複数の IdP に移した試験の素材（`tools/tests/fixtures/claim_lint/pilot-b-migrated`。凍結していない）では、R12 が KC_AT・OKTA_AT、R13 が C-auth0-roles・C-department・C-employee-id・C-groups、R14 が C-auth0-roles・C-cognito-groups・C-groups・KC_AT・ENTRA_AT に出る（`test_claim_lint_multi_idp.py` に記録）。IdP を宣言したので、ENTRA_AT の typ は info に下がる。どれもパイロットが書かなかった宣言か、ガイドに反する値で、誤検知は 0
- 較正の 8 つは `calibration_check.py check` が OK（LINT_LATER に 72＋1 件、RENDER_DRIFT の design.md の sha256 を更新）。LINT_LATER は 1 件ずつ並べ、`warn_rows` は行を 1 度だけ数えるようにした（R13 は 1 行に複数の指摘を出すため）。

## 7. 残ること

- warn から error に上げるかは次のメジャーで決める。R12 の JARM・SET、R13 の encoding・correlate_by、R14 のいくつかは測る機会が 0 なので、上げる前に機会のある設計で測る。
- R13 は答えがあることだけを見る。答えの中身は観点書（`review:perspectives#design-checklist`）と抜き取りの点検で見る。
- 観点書の dc-02・dc-04・dc-08 は区分 A の機械の問いに移り、`tools/review_triage_audit.py` に変異（C-tenant-id の列を消す）を足した（R13 が出ることを確かめた）。
